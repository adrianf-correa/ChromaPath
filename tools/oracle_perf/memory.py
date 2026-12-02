"""Observed simultaneous Windows process-tree working sets, not sum of peaks."""
import ctypes
from ctypes import wintypes as W
import os
import threading
import time


class Entry(ctypes.Structure):
    _fields_ = [("dwSize",W.DWORD),("cntUsage",W.DWORD),("pid",W.DWORD),
                ("heap",ctypes.c_size_t),("module",W.DWORD),("threads",W.DWORD),
                ("ppid",W.DWORD),("priority",W.LONG),("flags",W.DWORD),
                ("name",W.WCHAR*260)]


class Counters(ctypes.Structure):
    _fields_ = [("cb",W.DWORD),("faults",W.DWORD),("peak",ctypes.c_size_t),
                ("rss",ctypes.c_size_t),("qpp",ctypes.c_size_t),("qp",ctypes.c_size_t),
                ("qnp",ctypes.c_size_t),("qn",ctypes.c_size_t),("commit",ctypes.c_size_t),
                ("peak_commit",ctypes.c_size_t)]


K = ctypes.WinDLL("kernel32", use_last_error=True)
P = ctypes.WinDLL("psapi", use_last_error=True)
K.CreateToolhelp32Snapshot.argtypes = [W.DWORD,W.DWORD]
K.CreateToolhelp32Snapshot.restype = W.HANDLE
K.Process32FirstW.argtypes = [W.HANDLE,ctypes.POINTER(Entry)]
K.Process32NextW.argtypes = [W.HANDLE,ctypes.POINTER(Entry)]
K.OpenProcess.argtypes = [W.DWORD,W.BOOL,W.DWORD]
K.OpenProcess.restype = W.HANDLE
K.CloseHandle.argtypes = [W.HANDLE]
P.GetProcessMemoryInfo.argtypes = [W.HANDLE,ctypes.POINTER(Counters),W.DWORD]


def sample_tree():
    snap = K.CreateToolhelp32Snapshot(2,0)
    if snap == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    entry = Entry(); entry.dwSize = ctypes.sizeof(entry)
    processes = {}
    try:
        ok = K.Process32FirstW(snap,ctypes.byref(entry))
        while ok:
            processes[entry.pid] = (entry.ppid,entry.name)
            ok = K.Process32NextW(snap,ctypes.byref(entry))
    finally:
        K.CloseHandle(snap)
    descendants = {os.getpid()}
    while True:
        found = {pid for pid,(parent,_) in processes.items() if parent in descendants}
        prior = len(descendants); descendants.update(found)
        if prior == len(descendants): break
    rows = []
    for pid in descendants:
        handle = K.OpenProcess(0x1000|0x10,False,pid)
        if not handle: continue  # Child may exit between snapshot and memory query.
        try:
            counters = Counters(); counters.cb = ctypes.sizeof(counters)
            if P.GetProcessMemoryInfo(handle,ctypes.byref(counters),counters.cb):
                rows.append(dict(pid=pid,name=processes.get(pid,(0,"parent"))[1],
                                 rss=int(counters.rss),process_lifetime_peak=int(counters.peak)))
        finally: K.CloseHandle(handle)
    return rows


class Monitor:
    def __init__(self):
        self.stop = threading.Event()
        self.peak = 0; self.at_peak = []; self.parent_peak = 0; self.node_peak = 0
        self.samples = 0

    def collect(self):
        while not self.stop.is_set():
            rows = sample_tree(); self.samples += 1
            total = sum(r["rss"] for r in rows)
            if total > self.peak: self.peak, self.at_peak = total, rows
            self.parent_peak = max(self.parent_peak, sum(r["rss"] for r in rows if r["pid"]==os.getpid()))
            self.node_peak = max(self.node_peak,sum(r["rss"] for r in rows if r["name"].lower()=="node.exe"))
            self.stop.wait(.02)

    def __enter__(self):
        self.started = time.perf_counter()
        self.thread = threading.Thread(target=self.collect,daemon=True)
        self.thread.start()
        return self

    def __exit__(self,*args):
        self.stop.set(); self.thread.join()

    def report(self):
        return dict(simultaneous_tree_peak_observed_bytes=self.peak,components_at_tree_peak=self.at_peak,
                    python_rss_peak_observed_bytes=self.parent_peak,node_rss_peak_observed_bytes=self.node_peak,
                    samples=self.samples,sampling_interval_seconds=.02,
                    note="Observed sum of working sets at the same sampling instant, not sum of independent peaks. Shared OS pages can be counted by both processes.")
