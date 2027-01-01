"""Check a flat GLB and compute its precise scene bounds in millimeters."""

import json
import math
import os
import struct
import sys
from pathlib import Path

import numpy as np


BLOCK = 65536
IDENTITY = np.eye(3)
RIGID_TOL = 1e-5
NORMAL_TOL = 1e-3
COUNTS = (
    "vertices", "indices", "triangles", "unused_vertices", "bad_indices",
    "nonfinite_positions", "nonfinite_normals", "non_unit_normals",
    "invalid_triangles", "degenerate_triangles", "repeated_index_triangles",
)


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def uint(value, label):
    require(type(value) is int and value >= 0, f"invalid {label}")
    return value


def at(items, index, label):
    require(type(index) is int and 0 <= index < len(items), f"bad {label} index {index!r}")
    item = items[index]
    require(isinstance(item, dict), f"{label} {index} must be an object")
    return item


def numbers(values, n, label):
    require(isinstance(values, list) and len(values) == n and
            all(type(x) in (float, int) and math.isfinite(x) for x in values),
            f"{label} must contain {n} finite numbers")
    return np.asarray(values, dtype=np.float64)


def read_glb(f, size):
    magic, version, length = struct.unpack("<4sII", f.read(12))
    require(magic == b"glTF" and version == 2, "expected GLB 2 header")
    require(length == size, f"header length {length} differs from file size {size}")
    length, kind = struct.unpack("<I4s", f.read(8))
    require(kind == b"JSON" and length % 4 == 0 and 20 + length + 8 <= size,
            "invalid JSON chunk header")
    doc = json.loads(f.read(length).decode("utf-8"))
    length, kind = struct.unpack("<I4s", f.read(8))
    start = f.tell()
    require(kind == b"BIN\0" and length % 4 == 0 and start + length == size,
            "expected one aligned BIN chunk ending at EOF")
    require(isinstance(doc, dict) and isinstance(doc.get("asset"), dict), "missing asset")
    version = doc["asset"].get("version")
    require(isinstance(version, str) and version.startswith("2.") and version[2:].isdigit(),
            "expected glTF asset version 2.x")
    require(not doc.get("extensionsRequired"), "required extensions unsupported by plain GLB audit")
    for key in ("buffers", "bufferViews", "accessors", "materials", "meshes", "nodes", "scenes"):
        require(isinstance(doc.get(key), list), f"missing or invalid {key}")
    require(len(doc["buffers"]) == 1, "expected one embedded buffer")
    buf = at(doc["buffers"], 0, "buffer")
    used = uint(buf.get("byteLength"), "buffer length")
    require("uri" not in buf and used > 0 and 0 <= length - used <= 3,
            "embedded buffer length or URI is invalid")
    f.seek(start + used)
    require(f.read(3) == bytes(length - used), "nonzero BIN padding")
    return doc, start


class Accessor:
    """Validate offsets against both the view and unpadded buffer before mapping."""

    def __init__(self, f, doc, start, index, role):
        self.f = f
        self.meta = a = at(doc["accessors"], index, "accessor")
        view = at(doc["bufferViews"], a.get("bufferView"), "bufferView")
        require(uint(view.get("buffer"), "buffer") == 0, "invalid buffer reference")
        require("sparse" not in a and a.get("normalized", False) is False,
                "sparse or normalized accessor")
        component = uint(a.get("componentType"), "componentType")
        scalar = role == "indices"
        if scalar:
            require(a.get("type") == "SCALAR" and component in (5123, 5125),
                    "indices must be uint16 or uint32 SCALAR")
            self.dtype = np.dtype("<u2" if component == 5123 else "<u4")
        else:
            require(a.get("type") == "VEC3" and component == 5126, "expected float32 VEC3")
            self.dtype = np.dtype("<f4")
        self.width = 1 if scalar else 3
        self.stride = self.width * self.dtype.itemsize
        self.count = uint(a.get("count"), "count")
        offset = uint(view.get("byteOffset", 0), "view offset")
        length = uint(view.get("byteLength"), "view length")
        local = uint(a.get("byteOffset", 0), "accessor offset")
        require(self.count > 0 and offset + length <= doc["buffers"][0]["byteLength"] and
                local + self.count * self.stride <= length, "empty or out-of-bounds accessor")
        require((offset | local) % self.dtype.itemsize == 0, "misaligned accessor")
        require(view.get("target", 34963 if scalar else 34962) == (34963 if scalar else 34962),
                "wrong bufferView target")
        require("byteStride" not in view or
                (not scalar and view["byteStride"] == self.stride), "unexpected byteStride")
        self.start = start + offset + local

    def window(self, first, count):
        shape = (count,) if self.width == 1 else (count, self.width)
        return np.memmap(self.f, mode="r", dtype=self.dtype, shape=shape,
                         offset=self.start + first * self.stride)

    def blocks(self, step=BLOCK):
        for first in range(0, self.count, step):
            yield first, self.window(first, min(step, self.count - first))

    def check_bounds(self, role, low, high, errors):
        for key, actual in (("min", low), ("max", high)):
            if key not in self.meta and role != "POSITION":
                continue
            try:
                value = numbers(self.meta.get(key), self.width, f"{role}.{key}")
                if actual is not None:
                    ok = (np.array_equal(value, actual) if self.width == 1 else
                          np.allclose(value, actual, atol=1e-6, rtol=1e-7))
                    require(ok, f"{role}.{key} metadata {value.tolist()} actual {actual.tolist()}")
            except Invalid as exc:
                errors.append(str(exc))


def materials(doc, report):
    for i in range(len(doc["materials"])):
        try:
            m = at(doc["materials"], i, "material")
            pbr = m.get("pbrMetallicRoughness")
            require(isinstance(pbr, dict), "missing pbrMetallicRoughness")
            color = numbers(pbr.get("baseColorFactor", [1] * 4), 4, "baseColorFactor")
            factors = numbers([pbr.get("metallicFactor", 1), pbr.get("roughnessFactor", 1)],
                              2, "metallicFactor and roughnessFactor")
            emissive = numbers(m.get("emissiveFactor", [0] * 3), 3, "emissiveFactor")
            for key, v in (("baseColorFactor", color), ("metallic/roughness", factors),
                           ("emissiveFactor", emissive)):
                require(v.min() >= 0 and v.max() <= 1, f"{key} outside [0, 1]")
            require(m.get("alphaMode", "OPAQUE") in ("OPAQUE", "MASK", "BLEND"),
                    "invalid alphaMode")
            require(numbers([m.get("alphaCutoff", 0.5)], 1, "alphaCutoff")[0] >= 0,
                    "negative alphaCutoff")
            require(type(m.get("doubleSided", False)) is bool, "invalid doubleSided")
            require(not any(k.endswith("Texture") for d in (pbr, m) for k in d),
                    "textured material outside plain export profile")
        except Invalid as exc:
            report["errors"].append(f"material {i}: {exc}")


def scene(doc, report):
    nodes = doc["nodes"]
    require(len(doc["scenes"]) == 1 and uint(doc.get("scene", 0), "scene") == 0,
            "expected one scene at index 0")
    roots = at(doc["scenes"], 0, "scene").get("nodes")
    require(isinstance(roots, list) and roots, "empty or missing scene roots")
    transforms = report["transforms"] = {
        "valid": 0, "reflections": 0, "determinant_min": None, "determinant_max": None,
        "max_orthogonality_error": 0.0,
    }
    seen = set()
    counts = [0] * len(doc["meshes"])
    groups = {}
    for node_id in roots:
        try:
            node = at(nodes, node_id, "node")
            require(node_id not in seen, "duplicate scene root")
            seen.add(node_id)
            mesh = node.get("mesh")
            at(doc["meshes"], mesh, "mesh")
            counts[mesh] += 1
            require(node.get("children", []) == [], "child hierarchy unsupported")
            require(not any(k in node for k in ("rotation", "translation", "scale", "skin", "weights")),
                    "expected an explicit matrix only")
            matrix = numbers(node.get("matrix"), 16, "matrix").reshape(4, 4, order="F")
            require(np.max(np.abs(matrix[3] - [0, 0, 0, 1])) <= 1e-7,
                    "non-affine matrix bottom row")
            r, t = matrix[:3, :3], matrix[:3, 3]
            require(np.abs(r).max() < 1e6, "excessive matrix scale")
            det = float(np.linalg.det(r))
            err = float(np.max(np.abs(r.T @ r - IDENTITY)))
            for key, op in (("determinant_min", min), ("determinant_max", max)):
                old = transforms[key]
                transforms[key] = det if old is None else op(old, det)
            transforms["max_orthogonality_error"] = max(transforms["max_orthogonality_error"], err)
            transforms["reflections"] += int(det < 0)
            require(det > 0, f"reflection or singular matrix, determinant {det:.9g}")
            require(err <= RIGID_TOL and abs(det - 1) <= RIGID_TOL,
                    f"non-rigid matrix, determinant {det:.9g}, orthogonality error {err:.9g}")
            transforms["valid"] += 1
            orientations = groups.setdefault(mesh, {})
            key = tuple(r.flat)
            if key in orientations:
                _, lo, hi = orientations[key]
                np.minimum(lo, t, out=lo)
                np.maximum(hi, t, out=hi)
            else:
                orientations[key] = (r.copy(), t.copy(), t.copy())
        except Invalid as exc:
            report["errors"].append(f"node {node_id}: {exc}")
    if len(seen) < len(nodes):
        report["errors"].append(f"{len(nodes) - len(seen)} nodes absent from the flat scene")
    report["instances"] = sum(counts)
    return counts, groups


def box(lo, hi):
    if not np.isfinite(lo).all():
        return None
    return {"min": lo.tolist(), "max": hi.tolist(), "size": (hi - lo).tolist()}


def scan_normals(normals, stats, errors):
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    shortest, longest = math.inf, 0.0
    for _, block in normals.blocks():
        finite = np.isfinite(block).all(axis=1)
        if not finite.all():
            stats["nonfinite_normals"] += len(block) - int(finite.sum())
            block = block[finite]
        if not len(block):
            continue
        lo = np.minimum(lo, block.min(axis=0))
        hi = np.maximum(hi, block.max(axis=0))
        lengths = np.sqrt(np.einsum("ij,ij->i", block, block, dtype=np.float64))
        shortest = min(shortest, float(lengths.min()))
        longest = max(longest, float(lengths.max()))
        stats["non_unit_normals"] += int(np.count_nonzero(np.abs(lengths - 1) > NORMAL_TOL))
    if shortest != math.inf:
        stats["normal_length"] = [shortest, longest]
    normals.check_bounds("NORMAL", lo if shortest != math.inf else None,
                         hi if shortest != math.inf else None, errors)


def gather(pos, mapped, ids):
    if mapped is not None:
        return mapped[ids]
    # Huge single meshes can otherwise keep hundreds of MiB of file pages resident.
    out = np.empty((*ids.shape, 3), dtype=pos.dtype)
    span = 4 * 1024 * 1024
    pages = ids.astype(np.uint32, copy=False) // span
    for page in np.unique(pages):
        mask = pages == page
        start = int(page) * span
        source = pos.window(start, min(span, pos.count - start))
        out[mask] = source[ids[mask] - start]
        del source
    return out


def scan_triangles(pos, indices, stats, errors):
    used = np.zeros(pos.count, dtype=bool)
    mapped = pos.window(0, pos.count) if pos.count * pos.stride <= 160 * 1024**2 else None
    # The largest unsigned value is reserved for primitive restart in glTF.
    limit = min(pos.count, int(np.iinfo(indices.dtype).max))
    low, high = 2**32, -1
    for _, raw in indices.blocks(3 * BLOCK):
        low, high = min(low, int(raw.min())), max(high, int(raw.max()))
        bad = raw >= limit
        stats["bad_indices"] += int(np.count_nonzero(bad))
        length = (len(raw) // 3) * 3
        ids = raw[:length].reshape(-1, 3)
        if bad.any():
            ids = ids[~bad[:length].reshape(-1, 3).any(axis=1)]
        if not len(ids):
            stats["invalid_triangles"] += length // 3
            continue
        used[ids] = True
        points = gather(pos, mapped, ids)
        finite = np.isfinite(points).all(axis=(1, 2))
        if not finite.all():
            ids = ids[finite]
            points = points[finite]
        stats["invalid_triangles"] += length // 3 - len(ids)
        a, b, c = ids.T
        stats["repeated_index_triangles"] += int(np.count_nonzero((a == b) | (b == c) | (a == c)))
        # Promote before subtracting. A tiny positive area still counts as geometry.
        ab = np.subtract(points[:, 1], points[:, 0], dtype=np.float64)
        ac = np.subtract(points[:, 2], points[:, 0], dtype=np.float64)
        cross = np.cross(ab, ac)
        stats["degenerate_triangles"] += int(np.count_nonzero(~cross.any(axis=1)))
    stats["index_range"] = [low, high]
    indices.check_bounds("indices", np.array([low]), np.array([high]), errors)
    stats["unused_vertices"] = pos.count - int(np.count_nonzero(used))
    return used


def scan_positions(pos, used, orientations, stats, errors, world_lo, world_hi):
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    for first, block in pos.blocks():
        referenced = used[first:first + len(block)]
        finite = np.isfinite(block).all(axis=1)
        if not finite.all():
            stats["nonfinite_positions"] += len(block) - int(finite.sum())
            referenced = referenced[finite]
            block = block[finite]
        if not len(block):
            continue
        # Accessor extrema include unreferenced vertices. Draw bounds exclude them.
        bmin, bmax = block.min(axis=0), block.max(axis=0)
        lo, hi = np.minimum(lo, bmin), np.maximum(hi, bmax)
        if not referenced.any():
            continue
        if not referenced.all():
            block = block[referenced]
            bmin, bmax = block.min(axis=0), block.max(axis=0)
        for r, tmin, tmax in orientations.values():
            if np.array_equal(r, IDENTITY):
                rmin, rmax = bmin, bmax
            else:
                # Project actual vertices, including those on degenerate faces.
                xyz = np.einsum("ij,kj->ki", block, r, dtype=np.float64)
                rmin, rmax = xyz.min(axis=1), xyz.max(axis=1)
            np.minimum(world_lo, rmin + tmin, out=world_lo)
            np.maximum(world_hi, rmax + tmax, out=world_hi)
    stats["bounds_mm"] = box(lo, hi)
    pos.check_bounds("POSITION", lo if stats["bounds_mm"] else None,
                     hi if stats["bounds_mm"] else None, errors)


def audit_mesh(f, doc, start, mesh_id, orientations, stats, errors, world_lo, world_hi):
    mesh = at(doc["meshes"], mesh_id, "mesh")
    if isinstance(mesh.get("name"), str):
        stats["name"] = mesh["name"]
    primitives = mesh.get("primitives")
    require(isinstance(primitives, list) and len(primitives) == 1, "expected one primitive")
    prim = at(primitives, 0, "primitive")
    require(uint(prim.get("mode", 4), "mode") == 4, "expected TRIANGLES")
    require(not prim.get("targets"), "morph targets outside flat export profile")
    try:
        at(doc["materials"], prim.get("material"), "material")
        stats["material"] = prim["material"]
    except Invalid as exc:
        errors.append(str(exc))
    attrs = prim.get("attributes")
    require(isinstance(attrs, dict), "missing attributes")
    arrays = {}
    for role in ("POSITION", "NORMAL", "indices"):
        try:
            ref = prim.get(role) if role == "indices" else attrs.get(role)
            arrays[role] = Accessor(f, doc, start, ref, role)
        except Invalid as exc:
            errors.append(f"{role}: {exc}")
    pos, normals, indices = (arrays.get(k) for k in ("POSITION", "NORMAL", "indices"))
    if pos:
        stats["vertices"] = pos.count
    if indices:
        stats["indices"] = indices.count
        stats["triangles"] = indices.count // 3
        stats["index_bits"] = indices.dtype.itemsize * 8
        if indices.count % 3:
            errors.append(f"index count {indices.count} is not divisible by three")
    if normals:
        if pos and normals.count != pos.count:
            errors.append(f"NORMAL count {normals.count} differs from POSITION count {pos.count}")
        scan_normals(normals, stats, errors)
    if pos:
        used = (scan_triangles(pos, indices, stats, errors) if indices else
                np.zeros(pos.count, dtype=bool))
        scan_positions(pos, used, orientations, stats, errors, world_lo, world_hi)
    for key in ("nonfinite_positions", "nonfinite_normals", "non_unit_normals",
                "bad_indices", "invalid_triangles"):
        if stats[key]:
            errors.append(f"{key} = {stats[key]}")


def audit(f, report):
    report["bytes"] = os.fstat(f.fileno()).st_size
    doc, start = read_glb(f, report["bytes"])
    report.update(asset_version=doc["asset"]["version"], meshes=len(doc["meshes"]),
                  nodes=len(doc["nodes"]), materials=len(doc["materials"]))
    materials(doc, report)
    counts, groups = scene(doc, report)
    world_lo, world_hi = np.full(3, np.inf), np.full(3, -np.inf)
    used_materials = set()
    for i, count in enumerate(counts):
        stats = dict.fromkeys(COUNTS, 0)
        stats.update(mesh=i, instances=count)
        local_errors = []
        try:
            audit_mesh(f, doc, start, i, groups.get(i, {}), stats,
                       local_errors, world_lo, world_hi)
        except Invalid as exc:
            local_errors.append(str(exc))
        if "material" in stats:
            used_materials.add(stats["material"])
        report["errors"].extend(f"mesh {i}: {msg}" for msg in local_errors)
        report["mesh_stats"].append(stats)
        for key in COUNTS:
            report["source"][key] += stats[key]
            report["instanced"][key] += count * stats[key]
        if "normal_length" in stats:
            lo, hi = stats["normal_length"]
            old_lo, old_hi = report.get("normal_length", [lo, hi])
            report["normal_length"] = [min(lo, old_lo), max(hi, old_hi)]
    report["materials_used"] = len(used_materials)
    report["meshes_used"] = sum(c > 0 for c in counts)
    report["scene_bounds_mm"] = box(world_lo, world_hi)
    if not report["scene_bounds_mm"]:
        report["errors"].append("scene has no finite indexed geometry with valid placements")
    if report["meshes_used"] != report["meshes"]:
        report["warnings"].append(f"{counts.count(0)} meshes have no scene placement")
    for key in ("degenerate_triangles", "unused_vertices"):
        if report["source"][key]:
            report["warnings"].append(
                f"{key}: {report['source'][key]} source, {report['instanced'][key]} instanced")
    if report["instanced"]["triangles"] == 0:
        report["errors"].append("scene has no complete triangles")


def check(slug):
    source = Path("models") / (slug + ".glb")
    stats = {
        "errors": [], "warnings": [], "mesh_stats": [],
        "source": dict.fromkeys(COUNTS, 0), "instanced": dict.fromkeys(COUNTS, 0),
    }
    with source.open("rb") as stream, np.errstate(over="raise", invalid="raise"):
        audit(stream, stats)
    if stats["errors"]:
        raise Invalid(stats["errors"][0])
    for warning in stats["warnings"]:
        print(warning)
    bounds = Path("parts") / slug / "bounds.json"
    bounds.write_text(json.dumps(stats["scene_bounds_mm"], allow_nan=False), encoding="utf-8")


if __name__ == "__main__":
    check(sys.argv[1])
