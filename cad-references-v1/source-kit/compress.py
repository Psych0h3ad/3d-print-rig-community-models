"""Write reproducible gzip files and compare stored and decoded identities."""
import gzip
import hashlib
import json
import shutil
import sys
from pathlib import Path

from common import expected, verify


def pack(slug):
    pins = expected(slug)
    source = Path("community") / slug
    # Rename only after all three files match both representations.
    staging = Path("encoded")
    staging.mkdir()
    files = {}
    for name, decoded in pins["files"].items():
        src = source / name
        verify(src, decoded)
        dest = staging / (name + ".gz")
        with dest.open("xb") as out, src.open("rb") as inp:
            with gzip.GzipFile(filename="", fileobj=out, mode="wb", mtime=0,
                               compresslevel=6) as stream:
                shutil.copyfileobj(inp, stream, 524288)
        encoded = pins["gzip"][dest.name]
        verify(dest, encoded)
        digest = hashlib.sha256()
        size = 0
        with gzip.open(dest, "rb") as inp:
            while chunk := inp.read(524288):
                digest.update(chunk)
                size += len(chunk)
        if size != decoded["bytes"] or digest.hexdigest() != decoded["sha256"]:
            raise ValueError("Gzip round trip failed for " + name)
        files[name] = dict(path=slug + "/" + dest.name, encoding="gzip",
                           bytes=encoded["bytes"], sha256=encoded["sha256"],
                           decoded_bytes=size, decoded_sha256=digest.hexdigest())
    with Path("files.json").open("x", encoding="utf-8") as out:
        json.dump(files, out, indent=2)
    staging.rename(Path.cwd().parent / slug)


if __name__ == "__main__":
    pack(sys.argv[1])
