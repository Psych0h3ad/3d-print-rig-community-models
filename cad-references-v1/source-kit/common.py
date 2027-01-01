"""File identities shared by all five conversion recipes."""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if sys.flags.optimize or sys.byteorder != "little":
    raise RuntimeError("Use a little-endian Python without -O")


def load_json(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(path, pin):
    if path.stat().st_size != pin["bytes"] or digest(path) != pin["sha256"]:
        raise ValueError(f"Different bytes for {path.name}")


def source(slug):
    return load_json(HERE / "sources.json")[slug]


def patch_list(slug):
    source(slug)
    rows = load_json(HERE / "patches.json")
    return {name: sha for name, sha in rows.items() if name.startswith(slug + "-")}


def expected(slug):
    return load_json(HERE / "outputs.json")[slug]
