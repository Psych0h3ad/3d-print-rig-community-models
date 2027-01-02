# SPDX-License-Identifier: GPL-2.0-only
import sys,os,faulthandler,ctypes,json,time,hashlib,math
from pathlib import Path
if not __debug__ or sys.flags.optimize or os.getenv('RIG_NATIVE_JOBS')!='1':raise RuntimeError("bounded unoptimized only")
if os.name=='nt':ctypes.WinDLL('kernel32').SetErrorMode(0x8003)
faulthandler.enable(all_threads=True)
def note(*a): print(round(time.monotonic(),3),*a,flush=True)
def need(k,m):
 if not k:raise ValueError(m)
note("import")
import OCP
note('kernel',OCP.__version__)
from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE,TopAbs_REVERSED
from OCP.TopoDS import TopoDS
from OCP.TopLoc import TopLoc_Location
from OCP.BRep import BRep_Tool
from OCP.BRepMesh import BRepMesh_IncrementalMesh
note("ready")
