"""Build one exact static reference. No network operations."""
import argparse
import os
from pathlib import Path
import sys

from common import load_json, patch_list, verify


def groups(batches):
    """Keep entity and body counts bounded, with a new worker for each group."""
    group = []
    entities = bodies = 0
    for number, batch in enumerate(batches):
        if group and (entities + batch["entities"] > 210000 or
                      bodies + len(batch["bodies"]) > 210):
            yield group
            group = []
            entities = bodies = 0
        group.append(number)
        entities += batch["entities"]
        bodies += len(batch["bodies"])
    if group:
        yield group


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug", choices=["tridex", "legacy", "velta", "salad180", "tri120"])
    parser.add_argument("--inputs", type=Path, required=True, help="Parent of the upstream CAD folders")
    parser.add_argument("--out", type=Path, required=True, help="A new output directory")
    parser.add_argument("--patches", type=Path, help="Folder containing the exact final NPZ files")
    args = parser.parse_args()
    if os.name != "nt" or sys.version_info[:2] != (3, 13) or sys.maxsize <= 2**32:
        parser.error("Use 64-bit CPython 3.13 on Windows")
    import bounded

    bounded.single_build()
    slug = args.slug
    inputs = args.inputs.resolve(strict=True)
    supplied = []
    if args.patches is not None:
        directory = args.patches.resolve(strict=True)
        for name, sha in patch_list(slug).items():
            path = directory / name
            if not path.is_file() or path.stat().st_size > 65536:
                parser.error("Missing or oversized patch: " + name)
            verify(path, {"bytes": path.stat().st_size, "sha256": sha})
        supplied.append(directory)

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    work = out / "work"
    work.mkdir()

    def run(script, *extra, cwd=work):
        print(slug, script, flush=True)
        bounded.run(cwd, script, slug, *extra)

    def assemble(directory):
        run("pack.py", cwd=directory)
        run("check_glb.py", cwd=directory)
        run("linkage.py", cwd=directory)

    run("inputs.py", inputs)
    run("split.py", work / "input")
    data = load_json(work / "parts" / slug / "assembly.json")
    for batch_ids in groups(data["batches"]):
        run("export_native.py", *batch_ids)
    del data
    # The first pack determines missing or isolated spans and the baseline
    # number of degenerate triangles used to accept alternate tessellations.
    run("pack.py")
    run("feature.py")
    run("delabella.py")
    run("cone_boundaries.py")
    run("rebuild.py")
    run("verify_bridge.py")
    assemble(work / "refined")

    if not supplied:
        (work / "patch-work").mkdir()
        if slug in ("velta", "salad180", "tri120"):
            run("boundaries.py")
            run("loops.py")
            run("trim_mesh.py")
        else:
            run("make_apex.py")
    run("stage.py", *supplied)
    assemble(work / "final")
    run("frame.py")
    run("prepare_rig.py")
    run("compress.py")
    print("All three outputs match the stored and decoded hashes.", flush=True)


if __name__ == "__main__":
    main()
