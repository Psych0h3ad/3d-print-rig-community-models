"""Check local upstream files and stage one byte-identical STEP under the build root."""
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile

from common import source, verify


def prepare(slug, root):
    pin = source(slug)
    folder = root / slug
    cad = folder / Path(pin["cad"]["path"]).name
    license_file = folder / pin["license"]["path"]
    if license_file.exists():
        verify(license_file, pin["license"])

    target = Path("input") / slug / pin["step"]
    target.parent.mkdir(parents=True)
    direct = folder / pin["step"]
    step_pin = {"bytes": pin["size"], "sha256": pin["sha256"]}
    if cad.exists() and cad.suffix.lower() == ".zip":
        verify(cad, pin["cad"])
        with ZipFile(cad) as archive:
            if archive.namelist() != pin["cad"]["names"] or len(archive.infolist()) != 1:
                raise ValueError("Unexpected archive member list")
            member = archive.getinfo(pin["step"])
            if member.is_dir() or member.file_size != pin["size"]:
                raise ValueError("Unexpected STEP member")
            with archive.open(member) as src, target.open("xb") as out:
                shutil.copyfileobj(src, out, 524288)
        if direct.exists():
            verify(direct, step_pin)
    else:
        if not direct.is_file():
            raise FileNotFoundError(f"Supply {cad.name} or {direct.name} for {slug}")
        verify(direct, step_pin)
        with direct.open("rb") as src, target.open("xb") as out:
            shutil.copyfileobj(src, out, 524288)
    verify(target, step_pin)


if __name__ == "__main__":
    prepare(sys.argv[1], Path(sys.argv[2]))
