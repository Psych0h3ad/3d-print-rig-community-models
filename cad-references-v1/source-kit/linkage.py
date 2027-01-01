"""Match every occurrence and primitive against its original face arrays."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import sys
import time

for variable in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[variable] = "1"

import numpy as np


MIB = 1024 * 1024
BLOCK = 65536
NORMAL_TOL = 1e-6


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_object(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def parse(data):
    return json.loads(data, object_pairs_hook=unique_object, parse_constant=reject_constant)


def reject_constant(value):
    raise ValueError("invalid JSON number " + value)


def integer(value, minimum=0):
    return type(value) is int and value >= minimum


def element(table, index):
    require(integer(index) and index < len(table), f"bad reference {index}")
    return table[index]


class Audit:
    """Read each file once. Digests cover the very bytes that are decoded."""
    def __init__(self):
        self.deadline = time.monotonic() + 115
        self.inputs = {}

    def budget(self):
        if time.monotonic() > self.deadline:
            raise TimeoutError("linkage time budget exceeded")

    def size(self, stream):
        self.budget()
        stat = os.fstat(stream.fileno())
        self.inputs[Path(stream.name)] = stat
        return stat.st_size

    def metadata(self, path, limit=16 * MIB):
        with path.open("rb") as stream:
            length = self.size(stream)
            require(0 < length <= limit, f"{path} metadata size")
            data = stream.read(length)
            require(len(data) == length, f"{path} truncated")
        return parse(data), hashlib.sha256(data).hexdigest()

    def finish(self):
        for path, before in self.inputs.items():
            self.budget()
            after = path.stat()
            require(os.path.samestat(before, after) and before.st_size == after.st_size
                    and before.st_mtime_ns == after.st_mtime_ns, f"input changed: {path}")


class Glb:
    """Accept the flat, tightly packed profile emitted by this export."""
    def __init__(self, stream, size):
        self.stream = stream
        self.size = size
        self.sha = hashlib.sha256()
        magic, version, total, length, tag = struct.unpack("<4sIII4s", self.take(20))
        require((magic, version, total, tag) == (b"glTF", 2, size, b"JSON"), "GLB header")
        require(0 < length <= 16 * MIB and length % 4 == 0, "GLB JSON length")
        self.doc = parse(self.take(length))
        binary, tag = struct.unpack("<I4s", self.take(8))
        self.start = stream.tell()
        require(tag == b"BIN\0" and binary % 4 == 0 and self.start + binary == size,
                "GLB BIN length or trailing chunks")
        require(self.doc["buffers"] == [{"byteLength": binary}], "embedded buffer")

    def take(self, size):
        data = self.stream.read(size)
        require(len(data) == size, "truncated GLB")
        self.sha.update(data)
        return data

    def array(self, ref, semantic, count, component=5126):
        # Follow the primitive's references. The cursor proves disjoint coverage
        # of the BIN chunk, including every alignment byte.
        a = element(self.doc["accessors"], ref)
        view = element(self.doc["bufferViews"], a["bufferView"])
        vector = semantic != "indices"
        dtype = np.dtype({5126: "<f4", 5123: "<u2", 5125: "<u4"}[component])
        length = count * (3 if vector else 1) * dtype.itemsize
        require(a["componentType"] == component and a["type"] == ("VEC3" if vector else "SCALAR")
                and a["count"] == count and a.get("byteOffset", 0) == 0
                and not a.get("normalized") and not {"sparse", "extensions"}.intersection(a),
                f"{semantic} accessor")
        require(view["buffer"] == 0 and view["byteLength"] == length
                and view.get("byteOffset", 0) == self.stream.tell() - self.start
                and view["target"] == (34962 if vector else 34963)
                and not {"byteStride", "extensions"}.intersection(view), f"{semantic} view")
        data = np.frombuffer(self.take(length), dtype=dtype).reshape(-1, 3)
        padding = -length % 4
        require(self.take(padding) == bytes(padding), f"{semantic} padding")
        if vector:
            require(np.isfinite(data).all(), f"non-finite {semantic}")
            require(data.min(0).tolist() == a["min"] and data.max(0).tolist() == a["max"],
                    f"{semantic} bounds")
        return data


def check_materials(doc, colors):
    materials = doc["materials"]
    require(len(materials) == len(colors), "palette size")
    slots = {}
    for index, (key, source) in enumerate(colors.items()):
        name, rgb = source["name"], source["rgb"]
        require(len(rgb) == 3 and all(0 <= x <= 1 for x in rgb), f"source RGB {key}")
        linear = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in rgb]
        clear = re.search(r"transparent|glass.*(?:clear|tinted)|acrylic.*clear|clear.*acrylic",
                          name, re.I)
        metal = re.search(r"steel|brass|aluminum|copper|nickel|chrome|iron|titanium|metal",
                          name, re.I)
        expected = {
            "name": name, "doubleSided": True,
            "pbrMetallicRoughness": {
                "baseColorFactor": linear + [0.3 if clear else 1.0],
                "metallicFactor": 0.61 if metal else 0.04,
                "roughnessFactor": 0.35 if metal else 0.47,
            },
        }
        if clear:
            expected["alphaMode"] = "BLEND"
        actual = materials[index]
        require(actual == expected and actual["doubleSided"] is True
                and all(type(x) in (int, float) for x in actual["pbrMetallicRoughness"]["baseColorFactor"]),
                f"material {index} source color {key}")
        slots[int(key)] = index
    return slots


def check_nodes(doc, assembly, bodies, coverage):
    rows = assembly["instances"]
    nodes = doc["nodes"]
    require(rows and len(rows) == len(nodes), "source instance count")
    roots = doc["scenes"][0]["nodes"]
    require(doc["scene"] == 0 and len(doc["scenes"]) == 1 and len(roots) == len(rows)
            and all(integer(n) and n == i for i, n in enumerate(roots)), "scene root coverage")
    for ordinal, (row, node) in enumerate(zip(rows, nodes), 1):
        key = str(row["solid"])
        body = bodies[key]
        label = row["label"]
        suffix = assembly["members"][key]["label"]
        expected = f"{label.split(' > ')[-1]} · {suffix} · #{key}@{ordinal}"
        where = f"ordinal {ordinal} body {key}"
        require(set(node) == {"name", "mesh", "matrix", "extras"} and node["name"] == expected,
                f"{where} name, ordinal or node layout")
        require(integer(node["mesh"]) and node["mesh"] == body["mesh"], f"{where} mesh")
        extra = node["extras"]
        require(integer(extra["stepId"], 1) and extra["stepId"] == row["solid"]
                and extra["sourceLabel"] == label
                and extra["occurrence"] == row["path"]
                and all(integer(n, 1) for n in extra["occurrence"]), f"{where} source path")
        src, dst = row["matrix"], node["matrix"]
        require(len(src) == len(dst) == 16
                and all(type(x) in (int, float) and math.isfinite(x) for x in src + dst)
                and struct.pack("<16d", *src) == struct.pack("<16d", *dst), f"{where} matrix")
        body["ordinals"].append(ordinal)
        coverage["linkedOrdinals"] += 1
    require(all(b["ordinals"] for b in bodies.values()), "uninstanced body")


def check_spans(key, member, record, body, geometry):
    spans, holes = record["spans"], record["holes"]
    require(record["sourceFaceCount"] == len(member["faces"]), "record source face count")
    require(all(integer(v) and integer(t) and type(rev) is bool for v, t, rev in spans),
            "invalid native span")
    require(all(integer(i) and i < len(spans) for i in holes) and len(set(holes)) == len(holes),
            "invalid hole indices")
    empty = [i for i, (_, t, _) in enumerate(spans) if not t]
    body.update(sourceFaces=len(member["faces"]), nativeSpans=len(spans),
                spansWithTriangles=len(spans) - len(empty))
    if holes or empty or len(spans) != body["sourceFaces"]:
        geometry["faceCoverageGaps"][key] = {
            "sourceFaces": body["sourceFaces"], "nativeSpans": len(spans),
            "reportedHoles": holes, "zeroTriangleSpans": empty,
            "spansWithTriangles": body["spansWithTriangles"],
        }
    if not record["done"] or record["flags"]:
        geometry["meshingIssues"][key] = {"done": record["done"], "flags": record["flags"]}
    if member["overrides"]:
        geometry["faceColorOverridesNotRepresented"][key] = member["overrides"]
    require(sum(v for v, _, _ in spans) == body["vertices"]
            and sum(t for _, t, _ in spans) == body["triangles"], "native span totals")
    return np.array([s[:2] for s in spans], dtype=np.int64)


def compare_arrays(glb, primitive, native, indices, body, audit):
    nv, nt = native.shape[0], indices.shape[0]
    attrs = primitive["attributes"]
    require(set(attrs) == {"POSITION", "NORMAL"}, "vertex attributes")
    positions = glb.array(attrs["POSITION"], "POSITION", nv)
    for start in range(0, nv, BLOCK):
        audit.budget()
        rows = slice(start, start + BLOCK)
        # Compare bit patterns, including signed zeros.
        different = native[rows].astype("<f4").view("<u4") != positions[rows].view("<u4")
        if different.any():
            raise ValueError(f"POSITION at vertex {start + int(different.argmax()) // 3}")
    normals = glb.array(attrs["NORMAL"], "NORMAL", nv)
    worst = 0.0
    for start in range(0, nv, BLOCK):
        n = normals[start:start + BLOCK].astype("f8")
        errors = np.abs(np.sqrt(np.einsum("ij,ij->i", n, n)) - 1)
        worst = max(worst, float(errors.max()))
        require(worst <= NORMAL_TOL, f"non-unit NORMAL at vertex {start + int(errors.argmax())}")
    body["maxNormalLengthError"] = worst
    actual = glb.array(primitive["indices"], "indices", 3 * nt, 5123 if nv <= 65535 else 5125)
    # export_native already swapped b,c on reversed faces. No sorting or second swap.
    if not np.array_equal(actual, indices):
        index = int((actual != indices).argmax())
        raise ValueError(f"index or winding at triangle {index // 3} corner {index % 3}")
    return positions


def geometry_findings(key, spans, native, positions, indices, geometry, audit):
    # No join between the explorer spans and the sorted ADVANCED_FACE ids.
    ends = spans.cumsum(axis=0)
    first = ends - spans
    active = np.flatnonzero(spans[:, 1])
    starts = first[active, 1]
    flat = indices.ravel()
    require((np.minimum.reduceat(flat, starts * 3) >= first[active, 0]).all()
            and (np.maximum.reduceat(flat, starts * 3) < ends[active, 0]).all(),
            "triangle outside its native vertex span")

    # Work in f64 both times, once with native coordinates and once with
    # decoded f32 values. Retain native area vectors for checking fallback normals.
    area = np.empty((len(indices), 3), dtype="f8")
    glb_zero = np.empty(len(indices), dtype=bool)
    for start in range(0, len(indices), BLOCK):
        audit.budget()
        rows = slice(start, start + BLOCK)
        for points in (native, positions):
            p = points[indices[rows]].astype("f8", copy=False)
            cross = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            require(np.isfinite(cross).all(), "non-finite triangle area vector")
            if points is native:
                area[rows] = cross
            else:
                glb_zero[rows] = ~cross.any(axis=1)
    native_zero = ~area.any(axis=1)
    if native_zero.any() or glb_zero.any():
        counts = np.add.reduceat(native_zero, starts, dtype=np.int64)
        packed = np.add.reduceat(glb_zero, starts, dtype=np.int64)
        added = np.add.reduceat(glb_zero & ~native_zero, starts, dtype=np.int64)
        affected = np.flatnonzero(counts | packed)
        geometry["degenerateTriangles"][key] = {
            "native": int(counts.sum()), "glb": int(packed.sum()), "newInGlb": int(added.sum()),
            "byNativeSpan": {
                str(active[i]): {"native": int(counts[i]), "glb": int(packed[i]),
                                 "newInGlb": int(added[i])} for i in affected
            },
        }
        unusable = active[packed == spans[active, 1]]
        if len(unusable):
            geometry["faceCoverageGaps"].setdefault(key, {})["onlyDegenerateGlbSpans"] = unusable.tolist()

    # A unit vector may have been substituted at a vertex with no area sum.
    sums = np.zeros_like(native)
    for column in indices.T:
        audit.budget()
        np.add.at(sums, column, area)
    no_area = ~sums.any(axis=1)
    if no_area.any():
        nonempty = np.flatnonzero(spans[:, 0])
        bad = np.add.reduceat(no_area, first[nonempty, 0], dtype=np.int64)
        geometry["zeroAreaNormalSums"][key] = {
            "vertices": int(bad.sum()),
            "byNativeSpan": {str(nonempty[i]): int(bad[i]) for i in np.flatnonzero(bad)},
        }


def check_body(path, key, member, batch, slot, primitive, body, glb, geometry, audit):
    meta = path / "raw" / (key + ".json")
    record, body["recordSha256"] = audit.metadata(meta, 4 * MIB)
    require(record["body"] == int(key) and record["source"] == batch, "cache body or batch")
    nv, nt = record["vertices"], record["triangles"]
    require(integer(nv, 1) and integer(nt, 1), "empty native mesh")
    body.update(batchSha256=batch, vertices=nv, triangles=nt, sourceColor=member["style"][0],
                material=slot)
    spans = check_spans(key, member, record, body, geometry)
    require(set(primitive) == {"attributes", "indices", "mode", "material"}
            and primitive["mode"] == 4, "triangle primitive")
    require(integer(primitive["material"]) and primitive["material"] == slot, "part color binding")

    # One body at a time. Include positions, normals, area sums, connectivity
    # and masks in the working set. Point gathers and cross products are tiled.
    require(nv * 72 + nt * 52 <= 160 * MIB, "body exceeds linkage memory budget")
    size = 24 * nv + 12 * nt
    with meta.with_suffix(".bin").open("rb") as stream:
        require(audit.size(stream) == size, "native binary length")
        data = stream.read(size)
    body["rawSha256"] = hashlib.sha256(data).hexdigest()
    require(len(data) == size and body["rawSha256"] == record["sha"], "native binary SHA-256")
    native = np.frombuffer(data, "<f8", 3 * nv).reshape(nv, 3)
    indices = np.frombuffer(data, "<u4", 3 * nt, 24 * nv).reshape(nt, 3)
    require(np.isfinite(native).all(), "non-finite native position")
    positions = compare_arrays(glb, primitive, native, indices, body, audit)
    geometry_findings(key, spans, native, positions, indices, geometry, audit)


def inspect(slug, result):
    audit = Audit()
    require(re.fullmatch(r"[a-z0-9][a-z0-9_-]*", slug), "invalid slug")
    path = Path("parts") / slug
    assembly, result["assemblySha256"] = audit.metadata(path / "assembly.json")
    require(assembly["slug"] == slug, "assembly slug")
    source = assembly["source"]
    result.update(declaredStepSha256=source["sha256"], revision=source["commit"])
    members = assembly["members"]
    batches = {}
    for batch in assembly["batches"]:
        require(re.fullmatch("[0-9a-f]{64}", batch["sha"]), "batch digest")
        for number in batch["bodies"]:
            require(integer(number, 1) and str(number) not in batches, "duplicate or invalid body")
            batches[str(number)] = batch["sha"]
    require(members and batches.keys() == members.keys(), "batch member coverage")
    coverage, bodies, geometry = result["coverage"], result["bodies"], result["geometry"]
    coverage.update(sourceBodies=len(members), linkedBodies=0, sourceFaces=assembly["sourceFaces"],
                    sourceOrdinals=len(assembly["instances"]), linkedOrdinals=0)
    geometry["unboundSourceFaces"] = assembly["unboundFaces"]
    faces = {face for spec in members.values() for face in spec["faces"]}
    require(faces.isdisjoint(assembly["unboundFaces"])
            and len(faces) + len(set(assembly["unboundFaces"])) == assembly["sourceFaces"],
            "assembly face accounting")
    del faces

    model = Path("models") / (slug + ".glb")
    with model.open("rb") as stream:
        size = audit.size(stream)
        result["glb"] = {"file": model.as_posix(), "bytes": size}
        glb = Glb(stream, size)
        doc = glb.doc
        require(doc["asset"]["version"] == "2.0" and not {
            "animations", "skins", "extensions", "extensionsUsed", "extensionsRequired"
        }.intersection(doc), "unsupported GLB profile")
        info = doc["asset"]["extras"]
        require(info["revision"] == source["commit"] and info["source"] == source["cad"]["url"]
                and info["source_sha256"] == source["sha256"] and info["units"] == "millimeter"
                and info["up"] == "Z", "GLB provenance or coordinates")
        require(len(doc["meshes"]) == len(members) and
                len(doc["accessors"]) == len(doc["bufferViews"]) == len(members) * 3,
                "mesh, accessor or view coverage")
        slots = check_materials(doc, assembly["colors"])
        for index, mesh in enumerate(doc["meshes"]):
            audit.budget()
            key = str(mesh["extras"]["stepId"])
            result["checkingBody"] = key
            require(integer(mesh["extras"]["stepId"], 1) and key in members and key not in bodies,
                    "unknown or repeated mesh body")
            spec = members[key]
            require(mesh["extras"]["body"] == spec["kind"]
                    and mesh["extras"]["sourceFaces"] == len(spec["faces"])
                    and mesh["name"] == f"STEP {key} {spec['label']}", "mesh source identity")
            require(len(spec["style"]) == 1 and len(mesh["primitives"]) == 1, "part style count")
            body = bodies[key] = {"mesh": index, "ordinals": []}
            check_body(path, key, spec, batches[key], slots[spec["style"][0]],
                       mesh["primitives"][0], body, glb, geometry, audit)
            coverage["linkedBodies"] += 1
        del result["checkingBody"]
        require(stream.tell() == size and not stream.read(1), "unclaimed GLB bytes")
        result["glb"]["sha256"] = glb.sha.hexdigest()
    # Commit to the exact inputs even when distinct native f64 values round
    # to identical GLB bytes. Fixed-width hashes in assembly member order.
    inputs = hashlib.sha256(bytes.fromhex(result["assemblySha256"]))
    for key in members:
        inputs.update(bytes.fromhex(bodies[key]["recordSha256"]))
        inputs.update(bytes.fromhex(bodies[key]["rawSha256"]))
    result["expectedInputsSha256"] = inputs.hexdigest()
    check_nodes(doc, assembly, bodies, coverage)
    for field in ("vertices", "triangles", "nativeSpans", "spansWithTriangles"):
        coverage[field] = sum(b[field] for b in bodies.values())
    coverage["instanceTriangles"] = sum(b["triangles"] * len(b["ordinals"]) for b in bodies.values())
    coverage["maxNormalLengthError"] = max(b["maxNormalLengthError"] for b in bodies.values())
    audit.finish()


def check(slug):
    result = {
        "coverage": {}, "bodies": {},
        "geometry": {"faceCoverageGaps": {}, "degenerateTriangles": {},
                     "zeroAreaNormalSums": {}, "meshingIssues": {},
                     "faceColorOverridesNotRepresented": {}},
    }
    inspect(slug, result)
    coverage = result["coverage"]
    path = Path("parts") / slug
    row = parse((path / "packed.json").read_bytes())["row"]
    require(row["sha256"] == result["glb"]["sha256"] and
            row["parts"] == coverage["linkedOrdinals"] and
            row["triangles"] == coverage["instanceTriangles"], "Packed assembly identity")
    with (path / "matched.sha256").open("x", encoding="ascii") as out:
        out.write(row["sha256"])


if __name__ == "__main__":
    check(sys.argv[1])
