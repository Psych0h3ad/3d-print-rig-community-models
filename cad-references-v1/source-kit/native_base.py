"""Single-worker OCCT bindings used for STEP transfer and meshing."""
import hashlib
import json
import os
import sys
from importlib.metadata import version
from pathlib import Path

if sys.flags.optimize or os.environ.get("CAD_BUILD_WORKER") != "1":
    raise RuntimeError("Use build.py")
if version("cadquery-ocp-novtk") != "8.0.1.2.0":
    raise RuntimeError("Install the pinned OCCT binding")

from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopoDS import TopoDS
from OCP.TopLoc import TopLoc_Location
from OCP.BRep import BRep_Tool
from OCP.BRepMesh import BRepMesh_IncrementalMesh


def need(ok, message):
    if not ok:
        raise ValueError(message)


def note(*args):
    if os.environ.get("CAD_VERBOSE") == "1":
        print(*args, flush=True)
