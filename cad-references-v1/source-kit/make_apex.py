"""Make the eight finite cone patches from the source edges and adjacent mesh."""
import json
import sys
from pathlib import Path
import numpy as np
from apex import make
from common import patch_list, load_json
from loops import read

slug = sys.argv[1]
if slug not in ("tridex", "legacy"):
    raise ValueError(slug)
wanted = set(patch_list(slug))
held = load_json(Path("refined/parts") / slug / "display.json")["held"]
with (Path("parts") / slug / "cones.jsonl").open(encoding="utf-8") as stream:
    for line in stream:
        curve = json.loads(line)
        key, index = str(curve["key"]), curve["index"]
        name = f"{slug}-{key}-{index}.npz"
        if name not in wanted:
            continue
        if held.get(key, {}).get(str(index)) != "apex":
            raise ValueError("Unexpected cone type")
        body, vertices, triangles = read(slug, key)
        if index not in body["holes"]:
            raise ValueError("Unexpected cone span")
        v, t = make(curve, vertices, triangles, body["spans"][index][2])
        with (Path("patch-work") / name).open("xb") as f:
            np.savez(f, v=v, t=t)
        wanted.remove(name)
if wanted:
    raise ValueError("Missing cone spans")
