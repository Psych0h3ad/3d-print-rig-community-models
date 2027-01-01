"""Tessellate the finite sub-tolerance cone ends in Legacy and Tridex.

Inputs are the cone_boundaries.py record, the corresponding whole body's
local raw mesh (already wound by face), and the missing span's reverse bit.
The caller checks body and span identity. The target is a right-handed
positive-slope cone, one doubled generator, one complete small circle and
six arcs in a common outer circle frame. The small end has no neighbouring
mesh. The outer neighbours supply one uniformly sampled open boundary.
The two circle axes may have either sign relative to the cone axis. The
recorded tolerances are 1e-7 mm. Frames and the small edge's full turn
are checked independently at 1e-12 (dimensionless and radians respectively).

The seam vertex is only a topological join within face tolerance. At these
scales (~2.16e-12 or ~3.18e-12 mm), neither that vertex nor subtraction of
the large cone parameters resolves the small radius. Its analytic edge
centre, radius, frame and full parameter interval define the inner ring.
Both rings must survive local float32 storage. The inner loop stays open.
"""

import math
from collections import Counter

import numpy as np


def _need(ok, reason):
    if not ok:
        raise ValueError(reason)


def _vec(values):
    p = np.asarray(values, dtype=np.float64)
    _need(p.shape == (3,) and np.isfinite(p).all(), "invalid vector")
    return p


def _frame(x, y, z):
    basis = np.stack((x, y, z))
    _need(np.linalg.norm(basis @ basis.T - np.eye(3)) < 1e-12 and
          np.linalg.norm(np.cross(x, y) - z) < 1e-12, "invalid frame")


def _check_arc(e, section, axis, winding, tol):
    centre, nominal = section
    origin, z, x = map(_vec, (e["origin"], e["axis"], e["x"]))
    y = np.cross(z, x)
    _frame(x, y, z)
    r = e["radius"]
    _need(r > 0 and abs(r - nominal) <= tol and
          np.linalg.norm(origin - centre) <= tol, "circle geometry")
    tilt = np.linalg.norm(np.cross(z, axis))
    _need(tilt < 1e-12 and tilt * max(r, nominal) <= tol, "circle axis")
    direction = 1 if e["direction"] == "FORWARD" else -1
    _need(direction * np.sign(z @ axis) == winding, "trim winding")
    for u, (p, _) in zip(e["u"], e["ends"]):
        point = origin + r * (math.cos(u) * x + math.sin(u) * y)
        distance = np.linalg.norm(_vec(p) - centre)
        _need(np.linalg.norm(point - p) <= tol and abs(distance - nominal) <= tol
              and abs(distance - r) <= tol, "arc endpoint")


def _trims(c, rev, origin, axis, slope, tol):
    _need(c["reverse"] == rev and len(c["wires"]) == 1, "wire or orientation")
    edges = c["wires"][0]
    lines = [e for e in edges if e["edgeType"] == "Line"]
    arcs = [e for e in edges if e["edgeType"] == "Circle"]
    _need(len(edges) == 9 and len(lines) == 2 and len(arcs) == 7, "trim type")
    for e in edges:
        u, v = e["u"]
        _need(math.isfinite(u) and math.isfinite(v) and u < v and
              e["direction"] in ("FORWARD", "REVERSED"), "edge parameters")
        _need(0 < e["tol"] <= tol and len(e["ends"]) == 2, "edge evidence")
        for p, t in e["ends"]:
            _vec(p)
            _need(0 < t <= tol, "vertex tolerance")

    a, b = lines
    _need(a["ends"] == b["ends"] and a["u"] == b["u"] and
          a["direction"] != b["direction"], "unpaired seam")
    low, high = (_vec(p) for p, _ in a["ends"])
    lo, hi = (low - origin) @ axis, (high - origin) @ axis
    _need(hi - lo > tol and
          abs(a["u"][1] - a["u"][0] - np.linalg.norm(high - low)) <= tol,
          "seam extent")

    # At the small end the nominal value may even be slightly negative due
    # to cancellation. Use it only to check consistency within tolerance.
    small, *outer = sorted(arcs, key=lambda e: e["radius"])
    r, R = small["radius"], outer[0]["radius"]
    bottom = origin + lo * axis, c["radius"] + lo * slope
    top = origin + hi * axis, c["radius"] + hi * slope
    _need(0 < r <= tol < min(R, top[1]) and math.isfinite(R), "unsupported radii")
    sign = -1 if rev else 1
    for group, section, winding in (([small], bottom, sign), (outer, top, -sign)):
        for e in group:
            _check_arc(e, section, axis, winding, tol)
            height = (_vec(e["origin"]) - origin) @ axis
            _need(abs(c["radius"] + height * slope - e["radius"]) <= tol,
                  "circle off cone")

    # A linear tolerance alone cannot distinguish a partial tiny arc from 2*pi.
    _need(abs(small["u"][1] - small["u"][0] - math.tau) < 1e-12 and
          small["ends"][0] == small["ends"][1] == a["ends"][0], "inner closure")
    outer.sort(key=lambda e: e["u"][0])
    base = outer[0]
    _need(all(e[k] == base[k] for e in outer for k in ("origin", "axis", "x", "radius")),
          "outer circle frames")
    span = math.fsum(e["u"][1] - e["u"][0] for e in outer)
    _need(abs(span - math.tau) * max(R, top[1]) <= tol, "outer coverage")
    joins = np.stack([_vec(e["ends"][0][0]) for e in outer])
    _need(np.min(np.linalg.norm(joins - high, axis=1)) <= tol, "seam disconnect")
    for i, e in enumerate(outer):
        nxt = outer[(i + 1) % len(outer)]
        end = nxt["u"][0] + (math.tau if i + 1 == len(outer) else 0)
        _need(abs(e["u"][1] - end) * R <= tol and
              e["ends"][1] == nxt["ends"][0], "arc join")
        _need(np.count_nonzero(np.linalg.norm(joins - joins[i], axis=1) <= tol) == 1,
              "ambiguous arc join")
    return small, base, top, joins


def _rim(v, tr, section, joins, basis, rev, tol):
    """Use original positions. Distinct f64 points may never share an f32 key."""
    x, y, z = basis
    centre, radius = section
    delta = v - centre
    on = ((np.abs(delta @ z) <= tol) &
          (np.abs(np.linalg.norm(delta, axis=1) - radius) <= tol))
    points = {}
    directed = Counter()
    for row in tr[on[tr].sum(axis=1) >= 2]:
        for i, j in zip(row, (row[1], row[2], row[0])):
            if not (on[i] and on[j]):
                continue
            a, b = tuple(v[i]), tuple(v[j])
            _need(a != b, "collapsed neighbour edge")
            points[a], points[b] = v[i], v[j]
            directed[a, b] += 1
    _need(len({tuple(p.astype(np.float32)) for p in points.values()}) == len(points),
          "ambiguous display positions")
    _need(all(count == 1 for count in directed.values()), "duplicate neighbour edge")
    boundary = {(a, b) for a, b in directed if (b, a) not in directed}
    keys = {a for a, b in boundary}
    _need(len(keys) == len(boundary) > 5 and keys == {b for a, b in boundary},
          "open neighbour")

    def azimuth(p):
        d = points[p] - centre
        return math.atan2(d @ y, d @ x)

    order = sorted(keys, key=azimuth)
    angles = [azimuth(p) for p in order]
    gaps = np.diff(angles + [angles[0] + math.tau])
    _need(np.all((gaps > 0) & (gaps < math.pi / 2)), "outer sector")
    # High-end neighbours must run opposite to the new face's high trim.
    expected = {(b, a) if rev else (a, b)
                for a, b in zip(order, order[1:] + order[:1])}
    _need(boundary == expected, "neighbour adjacency or winding")
    rim = np.stack([points[k] for k in order])
    for join in joins:
        _need(np.count_nonzero(np.linalg.norm(rim - join, axis=1) <= tol) == 1,
              "unmatched arc junction")
    return rim


def _strip(small, outer, rim, axis, rev, tol):
    n = len(rim)
    z, x = _vec(small["axis"]), _vec(small["x"])
    u = np.linspace(*small["u"], num=n, endpoint=False)[:, None]
    rays = np.cos(u) * x + np.sin(u) * np.cross(z, x)
    if z @ axis < 0:
        rays = rays[::-1]
    # The full-circle parameter origin need not be the generator's azimuth.
    # Rotate the indices only. Require a radial match at every outer station.
    offsets = rim - _vec(outer["origin"])
    rays = np.roll(rays, -int(np.argmax(rays @ offsets[0])), axis=0)
    _need(np.all(np.linalg.norm(outer["radius"] * rays - offsets, axis=1) <= tol),
          "incompatible angular sampling")
    inner = _vec(small["origin"]) + small["radius"] * rays
    vertices = np.vstack((inner, rim))

    # Start each thin triangle at its short edge to avoid cancellation of
    # two nearly identical long vectors in the packer's cross product.
    i = np.arange(n, dtype=np.int64)
    j = (i + 1) % n
    faces = np.empty((2 * n, 3), dtype=np.int64)
    faces[::2] = np.column_stack((i, j, n + i))
    faces[1::2] = np.column_stack((j, n + j, n + i))
    if rev:
        faces[:, [1, 2]] = faces[:, [2, 1]]
    return vertices, faces, rays


def _check_mesh(vertices, faces, rays, small, origin, axis, slope, rev):
    for dtype in (np.float64, np.float32):
        # As in pack.py, evaluate the stored positions in double precision.
        p = vertices.astype(dtype).astype(np.float64)
        _need(np.isfinite(p).all() and len(set(map(tuple, p))) == len(p),
              "collapsed display vertices")
        centre = np.asarray(small["origin"], dtype=dtype).astype(np.float64)
        _need(np.linalg.norm(np.cross(centre - origin, axis)) < small["radius"],
              "inner circle misses cone axis")
        # Bound rounding relative to the tiny radius, independently of the
        # linear face tolerance. These records retain both transverse axes.
        actual = (p[:len(rays)] - centre) / small["radius"]
        _need(np.all(np.linalg.norm(actual - rays, axis=1) <= 16 * np.finfo(dtype).eps),
              "unresolved inner circle")

        tri = p[faces]
        normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        summed = np.zeros_like(p)
        for col in faces.T:
            np.add.at(summed, col, normals)
        # Require the usual signed cone normal for every triangle and the
        # packer's area-weighted vertex sums. No fallback may be necessary.
        for sample, normal in ((tri.mean(axis=1), normals), (p, summed)):
            d = sample - origin
            radial = d - np.outer(d @ axis, axis)
            length = np.linalg.norm(radial, axis=1)
            _need(np.all(length > 0) and np.all(np.linalg.norm(normal, axis=1) > 0),
                  "zero radius or area")
            expected = radial / length[:, None] - slope * axis
            signed = np.sum(normal * expected, axis=1) * (-1 if rev else 1)
            _need(np.isfinite(signed).all() and np.all(signed > 0), "normal winding")


def make(c, v, tr, rev):
    """Return local float64 positions and zero-based int64 faces or raise ValueError.

    For n outer edges, rows 0..n-1 are the analytic small circle, followed
    by n exact neighbour positions. Each sector contributes two triangles.
    The low trim runs in increasing cone azimuth for a forward face and
    decreasing azimuth for a reversed face. The high trim runs oppositely.
    """
    try:
        with np.errstate(over="raise", divide="raise", invalid="raise"):
            v, tr = np.asarray(v), np.asarray(tr)
            _need(v.ndim == tr.ndim == 2 and v.shape[1] == tr.shape[1] == 3 and
                  v.dtype == np.float64 and np.isfinite(v).all() and
                  tr.dtype.kind in "iu" and len(tr) and tr.min() >= 0 and tr.max() < len(v),
                  "invalid local mesh")
            _need(isinstance(rev, (bool, np.bool_)) and isinstance(c["reverse"], bool),
                  "invalid reverse bit")
            origin = _vec(c["origin"])
            basis = tuple(_vec(c[k]) for k in ("x", "y", "z"))
            _frame(*basis)
            axis = basis[2]
            tol = c["tol"]
            _need(0 < tol <= 1e-7 and 0 < c["angle"] < math.pi / 2 and
                  math.isfinite(c["radius"]) and c["radius"] > 0, "cone parameters")
            slope = math.tan(c["angle"])
            small, outer, top, joins = _trims(c, rev, origin, axis, slope, tol)
            _need(np.all(np.linalg.norm(v - _vec(small["origin"]), axis=1) > tol),
                  "existing inner geometry")
            rim = _rim(v, tr, top, joins, basis, rev, tol)
            p, f, rays = _strip(small, outer, rim, axis, rev, tol)
            _check_mesh(p, f, rays, small, origin, axis, slope, rev)
            return p, f
    except (LookupError, TypeError, ArithmeticError, AttributeError) as exc:
        raise ValueError("invalid apex evidence or mesh") from exc
