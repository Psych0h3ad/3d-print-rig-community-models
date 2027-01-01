"""Run one CPython worker under a Windows job, with all limits set before resume."""
import ctypes
from ctypes import wintypes as W
import os
import subprocess
import sys
import sysconfig
import time

from common import HERE

CAP = 512 * 1024 ** 2
WALL = 120
k = ctypes.WinDLL('kernel32', use_last_error=True)
for name, args, result in [
    ('CreateJobObjectW', [ctypes.c_void_p, W.LPCWSTR], W.HANDLE),
    ('CreateMutexW', [ctypes.c_void_p, W.BOOL, W.LPCWSTR], W.HANDLE),
    ('GetCurrentProcess', [], W.HANDLE),
    ('GetProcessAffinityMask', [W.HANDLE, ctypes.POINTER(ctypes.c_size_t),
                                ctypes.POINTER(ctypes.c_size_t)], W.BOOL),
    ('SetProcessAffinityMask', [W.HANDLE, ctypes.c_size_t], W.BOOL),
    ('SetInformationJobObject', [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD], W.BOOL),
    ('AssignProcessToJobObject', [W.HANDLE, W.HANDLE], W.BOOL),
    ('SetErrorMode', [W.UINT], W.UINT),
    ('CloseHandle', [W.HANDLE], W.BOOL),
]:
    fn = getattr(k, name)
    fn.argtypes = args
    fn.restype = result

class Basic(ctypes.Structure):
    _fields_ = [('process_time', ctypes.c_int64), ('job_time', ctypes.c_int64), ('flags', W.DWORD), ('min_working', ctypes.c_size_t), ('max_working', ctypes.c_size_t), ('active', W.DWORD), ('affinity', ctypes.c_size_t), ('priority', W.DWORD), ('scheduling', W.DWORD)]

class IO(ctypes.Structure):
    _fields_ = [(name, ctypes.c_uint64) for name in ('read_ops', 'write_ops', 'other_ops', 'read_bytes', 'write_bytes', 'other_bytes')]

class Extended(ctypes.Structure):
    _fields_ = [('basic', Basic), ('io', IO), ('process_memory', ctypes.c_size_t), ('job_memory', ctypes.c_size_t), ('peak_process', ctypes.c_size_t), ('peak_job', ctypes.c_size_t)]
class ProcessMemory(ctypes.Structure):
    _fields_=[('cb',W.DWORD),('page_faults',W.DWORD)]+[(name,ctypes.c_size_t)for name in ['peak_working_set','working_set','quota_peak_paged','quota_paged','quota_peak_nonpaged','quota_nonpaged','pagefile','peak_pagefile','committed']]
k.K32GetProcessMemoryInfo.argtypes=[W.HANDLE,ctypes.c_void_p,W.DWORD];k.K32GetProcessMemoryInfo.restype=W.BOOL

def checked(ok):
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())


def single_build():
    # The kernel closes this process-owned handle on exit.
    ctypes.set_last_error(0)
    mutex = k.CreateMutexW(None, False, r"Local\StaticCadSourceBuild")
    error = ctypes.get_last_error()
    if not mutex:
        raise ctypes.WinError(error)
    if error == 183:  # ERROR_ALREADY_EXISTS
        k.CloseHandle(mutex)
        raise RuntimeError("Another build is already running in this session")
    return mutex


def run(directory, script, *args):
    allowed, system = ctypes.c_size_t(), ctypes.c_size_t()
    checked(k.GetProcessAffinityMask(k.GetCurrentProcess(), ctypes.byref(allowed),
                                     ctypes.byref(system)))
    affinity = allowed.value & -allowed.value
    if not affinity:
        raise RuntimeError("No available CPU")
    resident_limit = int(os.environ.get("CAD_RESIDENT_BYTES", CAP))
    if not 16 * 1024**2 <= resident_limit <= CAP:
        raise ValueError("Resident limit outside 16 to 512 MiB")
    # The Windows venv redirector starts a second process. Invoke the same
    # interpreter directly with the active environment's installed packages.
    command = [sys._base_executable, "-s", "-B", "-u", "-X", "utf8",
               str(HERE / script), *map(str, args)]
    packages = os.pathsep.join(dict.fromkeys(sysconfig.get_path(t) for t in
                                            ("purelib", "platlib")))
    env = dict(os.environ, PYTHONPATH=packages, PYTHONNOUSERSITE="1",
               CAD_BUILD_WORKER="1", UV_THREADPOOL_SIZE="1", OPENBLAS_NUM_THREADS="1",
               OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", NUMEXPR_NUM_THREADS="1")
    job = k.CreateJobObjectW(None, None)
    checked(job)
    child = None
    try:
        limits = Extended()
        # Process memory, kill on close, active process count, CPU affinity.
        limits.basic.flags = 256 | 8192 | 8 | 16
        limits.basic.active = 1
        limits.basic.affinity = affinity
        limits.process_memory = CAP
        checked(k.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)))
        start = time.monotonic()
        previous = k.SetErrorMode(1 | 2 | 32768)
        try:
            child = subprocess.Popen(command, cwd=directory, env=env, creationflags=4)
        finally:
            k.SetErrorMode(previous)
        handle = W.HANDLE(int(child._handle))
        checked(k.AssignProcessToJobObject(job, handle))
        checked(k.SetProcessAffinityMask(handle, affinity))
        chosen = ctypes.c_size_t()
        checked(k.GetProcessAffinityMask(handle, ctypes.byref(chosen), ctypes.byref(system)))
        if chosen.value != affinity:
            raise RuntimeError("Worker affinity mismatch")
        nt = ctypes.WinDLL("ntdll")
        nt.NtResumeProcess.argtypes = [W.HANDLE]
        if nt.NtResumeProcess(handle) != 0:
            raise RuntimeError("Cannot resume worker")
        while True:
            status = child.poll()
            counters = ProcessMemory()
            counters.cb = ctypes.sizeof(counters)
            if k.K32GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
                if counters.peak_working_set > resident_limit:
                    raise MemoryError(script)
            elif status is None:
                raise RuntimeError("Cannot read worker memory")
            if time.monotonic() - start >= WALL:
                raise TimeoutError(script)
            if status is not None:
                if status:
                    raise RuntimeError(f"{script} exited with status {status}")
                break
            time.sleep(0.02)
    finally:
        try:
            if child is not None and child.poll() is None:
                # Also covers failure before the suspended worker joined the job.
                child.kill()
                child.wait(timeout=5)
        finally:
            k.CloseHandle(job)
