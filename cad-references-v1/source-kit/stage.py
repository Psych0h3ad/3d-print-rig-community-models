"""Insert only the selected face-local arrays into empty native spans."""
import json
import os
import shutil
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from common import digest, load_json, patch_list
from loops import read


def need(ok, message):
    if not ok:
        raise ValueError(message)


def patches(slug, folder):
    pins = patch_list(slug)
    src = folder if folder is not None else Path("patch-work")
    names = {f.name for f in src.glob(slug + "-*.npz")}
    need(names == pins.keys(), "Missing or unexpected patch names")
    changes = defaultdict(dict)
    for name, sha in pins.items():
        file = src / name
        if folder is not None:
            need(digest(file) == sha, "Unexpected patch bytes: " + name)
        _, key, index = file.stem.split("-")
        with np.load(file, allow_pickle=False) as data:
            need(sorted(data.files) == ["t", "v"], "Patch fields")
            v, t = data["v"], data["t"]
        need(v.ndim == t.ndim == 2 and v.shape[1] == t.shape[1] == 3
             and len(v) and len(t) and v.dtype == np.dtype("<f8")
             and t.dtype.kind in "iu" and t.min() >= 0 and t.max() < len(v),
             "Patch shape or local indices")
        need(np.isfinite(v).all(), "Non-finite patch")
        for prec in ("<f8", "<f4"):
            q = v.astype(prec).astype(float)[t]
            area = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
            need(np.isfinite(q).all() and np.all(np.linalg.norm(area, axis=1) > 0),
                 "Collapsed patch")
        changes[key][int(index)] = v.astype("<f8"), t.astype("int64")
    return changes


def stage(slug, folder):
    src = Path("refined/parts") / slug
    dest = Path("final/parts") / slug
    raw = dest / "raw"
    raw.mkdir(parents=True)
    shutil.copyfile(src / "assembly.json", dest / "assembly.json")
    changes = patches(slug, folder)
    filled = {}
    for key in load_json(src / "assembly.json")["members"]:
        old, new = src / "raw" / key, raw / key
        if key not in changes:
            for ext in (".json", ".bin"):
                os.link(old.with_suffix(ext), new.with_suffix(ext))
            continue
        x, v, t = read(slug, key)
        need(digest(old.with_suffix(".bin")) == x["sha"], "Body digest")
        need(x["body"] == int(key) and set(changes[key]) <= set(x["holes"]),
             "Body or span mismatch")
        vs, ts, spans = [], [], []
        va = ta = off = 0
        applied = []
        for i, (nv, nt, rev) in enumerate(x["spans"]):
            if i in changes[key]:
                need(not nt and i in x["holes"], "Occupied span")
                vv, tt = changes[key][i]
                applied.append(i)
            else:
                vv, tt = v[va:va+nv], t[ta:ta+nt].astype("int64") - va
            need(not len(tt) or tt.min() >= 0 and tt.max() < len(vv), "Span locality")
            spans.append([len(vv), len(tt), rev])
            vs.append(vv)
            ts.append(tt + off)
            off += len(vv)
            va += nv
            ta += nt
        need(va == len(v) and ta == len(t) and applied == sorted(changes[key]), "Counts")
        vertices = np.vstack(vs)
        triangles = np.vstack(ts).astype("<u4")
        binary = new.with_suffix(".bin")
        with binary.open("xb") as f:
            vertices.tofile(f)
            triangles.tofile(f)
        x.update(spans=spans, vertices=len(vertices), triangles=len(triangles),
                 holes=sorted(set(x["holes"]) - set(applied)), sha=digest(binary))
        new.with_suffix(".json").write_text(json.dumps(x, allow_nan=False), encoding="utf-8")
        filled[key] = applied
    need(filled.keys() == changes.keys(), "Unknown patch body")
    (dest / "filled.json").write_text(json.dumps(filled), encoding="utf-8")


if __name__ == "__main__":
    stage(sys.argv[1], Path(sys.argv[2]) if len(sys.argv) == 3 else None)
