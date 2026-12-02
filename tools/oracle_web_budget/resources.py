"""Owned Windows jobs and observed RSS/commit traces. Never limits the app/host."""
import ctypes
from ctypes import wintypes as W
import os
import threading
import time
from tools.oracle_perf.memory import K, P, Counters, sample_tree


class BasicLimit(ctypes.Structure):
    _fields_=[("per_process_user",ctypes.c_int64),("per_job_user",ctypes.c_int64),
              ("flags",W.DWORD),("min_ws",ctypes.c_size_t),("max_ws",ctypes.c_size_t),
              ("active_process",W.DWORD),("affinity",ctypes.c_size_t),
              ("priority",W.DWORD),("scheduling",W.DWORD)]


class IO(ctypes.Structure):
    _fields_=[(n,ctypes.c_uint64) for n in ("read_ops","write_ops","other_ops","read_bytes","write_bytes","other_bytes")]


class ExtendedLimit(ctypes.Structure):
    _fields_=[("basic",BasicLimit),("io",IO),("process_memory",ctypes.c_size_t),
              ("job_memory",ctypes.c_size_t),("peak_process",ctypes.c_size_t),
              ("peak_job",ctypes.c_size_t)]


class Accounting(ctypes.Structure):
    _fields_=[("user",ctypes.c_int64),("kernel",ctypes.c_int64),
              ("period_user",ctypes.c_int64),("period_kernel",ctypes.c_int64),
              ("faults",W.DWORD),("total_processes",W.DWORD),
              ("active_processes",W.DWORD),("terminated_processes",W.DWORD)]


K.CreateJobObjectW.argtypes=[ctypes.c_void_p,W.LPCWSTR];K.CreateJobObjectW.restype=W.HANDLE
K.SetInformationJobObject.argtypes=[W.HANDLE,ctypes.c_int,ctypes.c_void_p,W.DWORD]
K.QueryInformationJobObject.argtypes=[W.HANDLE,ctypes.c_int,ctypes.c_void_p,W.DWORD,ctypes.c_void_p]
K.AssignProcessToJobObject.argtypes=[W.HANDLE,W.HANDLE]
K.TerminateJobObject.argtypes=[W.HANDLE,W.DWORD]
K.GetProcessAffinityMask.argtypes=[W.HANDLE,ctypes.POINTER(ctypes.c_size_t),ctypes.POINTER(ctypes.c_size_t)]
K.SetProcessAffinityMask.argtypes=[W.HANDLE,ctypes.c_size_t]
K.GetCurrentProcess.restype=W.HANDLE
K.GetProcessTimes.argtypes=[W.HANDLE,*([ctypes.POINTER(W.FILETIME)]*4)]


class MemoryStatus(ctypes.Structure):
    _fields_=[("length",W.DWORD),("load",W.DWORD),("total_physical",ctypes.c_uint64),
              ("available_physical",ctypes.c_uint64),("total_pagefile",ctypes.c_uint64),
              ("available_pagefile",ctypes.c_uint64),("total_virtual",ctypes.c_uint64),
              ("available_virtual",ctypes.c_uint64),("available_extended",ctypes.c_uint64)]


def host_memory():
    status=MemoryStatus();status.length=ctypes.sizeof(status)
    if not K.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise ctypes.WinError(ctypes.get_last_error())
    return dict(total_physical_bytes=status.total_physical,available_physical_bytes=status.available_physical,
                memory_load_percent=status.load)


def affinity_bits():
    process=ctypes.c_size_t();system=ctypes.c_size_t()
    if not K.GetProcessAffinityMask(K.GetCurrentProcess(),ctypes.byref(process),ctypes.byref(system)):
        raise ctypes.WinError(ctypes.get_last_error())
    return [1<<i for i in range(64) if process.value&(1<<i)]


def physical_core_masks():
    """Read topology; two adjacent logical processors may be SMT siblings."""
    class Entry(ctypes.Structure):
        _fields_=[("mask",ctypes.c_size_t),("relationship",W.DWORD),("union",ctypes.c_uint64*2)]
    K.GetLogicalProcessorInformation.argtypes=[ctypes.c_void_p,ctypes.POINTER(W.DWORD)]
    length=W.DWORD();K.GetLogicalProcessorInformation(None,ctypes.byref(length))
    buffer=ctypes.create_string_buffer(length.value)
    if not K.GetLogicalProcessorInformation(buffer,ctypes.byref(length)):
        raise ctypes.WinError(ctypes.get_last_error())
    entries=(Entry*(length.value//ctypes.sizeof(Entry))).from_buffer(buffer)
    return [int(e.mask) for e in entries if e.relationship==0]


class Job:
    def __init__(self,memory_mib=None,cpu_count=None,affinity_mask=None):
        self.handle=K.CreateJobObjectW(None,None)
        if not self.handle:raise ctypes.WinError(ctypes.get_last_error())
        limit=ExtendedLimit();limit.basic.flags=0x2000  # kill owned descendants when closed
        if memory_mib is not None:
            limit.basic.flags|=0x200;limit.job_memory=memory_mib*1024**2
        self.affinity_mask=affinity_mask
        if cpu_count is not None or affinity_mask is not None:
            bits=affinity_bits()
            if affinity_mask is None:
                if not 1<=cpu_count<=len(bits):raise ValueError("Unavailable CPU affinity")
                self.affinity_mask=sum(bits[:cpu_count])
            if self.affinity_mask<=0 or self.affinity_mask&~sum(bits):raise ValueError("Unavailable CPU mask")
            limit.basic.flags|=0x10;limit.basic.affinity=self.affinity_mask
        if not K.SetInformationJobObject(self.handle,9,ctypes.byref(limit),ctypes.sizeof(limit)):
            K.CloseHandle(self.handle);raise ctypes.WinError(ctypes.get_last_error())
        self.memory_mib=memory_mib;self.cpu_count=cpu_count

    def assign(self,process):
        if not K.AssignProcessToJobObject(self.handle,int(process._handle)):
            raise ctypes.WinError(ctypes.get_last_error())
        if self.affinity_mask is not None:
            if not K.SetProcessAffinityMask(int(process._handle),self.affinity_mask):
                raise ctypes.WinError(ctypes.get_last_error())

    def report(self):
        limit=ExtendedLimit();account=Accounting()
        if not K.QueryInformationJobObject(self.handle,9,ctypes.byref(limit),ctypes.sizeof(limit),None):
            raise ctypes.WinError(ctypes.get_last_error())
        if not K.QueryInformationJobObject(self.handle,1,ctypes.byref(account),ctypes.sizeof(account),None):
            raise ctypes.WinError(ctypes.get_last_error())
        return dict(memory_limit_mib=self.memory_mib,cpu_affinity_logical_processors=self.cpu_count,
                    cpu_affinity_mask=self.affinity_mask,
                    queried_job_limit_flags=int(limit.basic.flags),
                    queried_job_memory_limit_bytes=int(limit.job_memory) if limit.basic.flags&0x200 else None,
                    queried_job_affinity_mask=int(limit.basic.affinity) if limit.basic.flags&0x10 else None,
                    peak_job_commit_bytes=int(limit.peak_job),peak_process_commit_bytes=int(limit.peak_process),
                    cpu_user_seconds=account.user/1e7,cpu_kernel_seconds=account.kernel/1e7,
                    cpu_total_seconds=(account.user+account.kernel)/1e7,
                    total_processes=account.total_processes,active_processes=account.active_processes,
                    note="Actual Windows Job Object committed-memory cap; not RSS nor a Linux cgroup. CPU affinity is not a cloud vCPU quota.")

    def close(self):
        if self.handle:K.CloseHandle(self.handle);self.handle=None

    def terminate(self):
        if not K.TerminateJobObject(self.handle,124):
            raise ctypes.WinError(ctypes.get_last_error())


class Trace:
    def __init__(self,root=None):
        self.root=root;self.rows=[];self.stop=threading.Event();self.cpu={};self.maxima={}

    def collect(self):
        start=time.perf_counter()
        while not self.stop.is_set():
            rows=sample_tree()
            # sample_tree includes this coordinator. A worker trace uses its own PID.
            rss=sum(r["rss"] for r in rows);commit=0
            for r in rows:
                handle=K.OpenProcess(0x1000|0x10,False,r["pid"])
                if not handle:continue
                try:
                    counter=Counters();counter.cb=ctypes.sizeof(counter)
                    if P.GetProcessMemoryInfo(handle,ctypes.byref(counter),counter.cb):
                        r["commit"]=int(counter.commit);commit+=r["commit"]
                    times=[W.FILETIME() for _ in range(4)]
                    if K.GetProcessTimes(handle,*[ctypes.byref(x) for x in times]):
                        seconds=sum((x.dwHighDateTime<<32)+x.dwLowDateTime for x in times[2:])/1e7
                        self.cpu[r["pid"]]=(r["name"],seconds)
                finally:K.CloseHandle(handle)
                self.maxima[r["pid"]]=max(self.maxima.get(r["pid"],0),r["rss"])
            self.rows.append(dict(seconds=time.perf_counter()-start,rss=rss,commit=commit,
                                 processes=rows))
            self.stop.wait(.025)

    def __enter__(self):
        self.thread=threading.Thread(target=self.collect,daemon=True);self.thread.start();return self

    def __exit__(self,*args):self.stop.set();self.thread.join()

    def report(self):
        at_peak=max(self.rows,key=lambda x:x["rss"],default=dict(rss=0,processes=[]))
        return dict(simultaneous_tree_peak_observed_bytes=at_peak["rss"],
                    components_at_peak=at_peak["processes"],
                    simultaneous_commit_peak_observed_bytes=max((x["commit"] for x in self.rows),default=0),
                    python_rss_peak_observed_bytes=max((sum(p["rss"] for p in x["processes"] if p["pid"]==os.getpid()) for x in self.rows),default=0),
                    node_rss_peak_observed_bytes=max((sum(p["rss"] for p in x["processes"] if p["name"].lower()=="node.exe") for x in self.rows),default=0),
                    sampled_cpu_by_process=[dict(pid=p,name=n,seconds=t) for p,(n,t) in self.cpu.items()],
                    sampled_python_cpu_seconds=sum(t for p,(n,t) in self.cpu.items() if p==os.getpid()),
                    sampled_node_cpu_seconds=sum(t for p,(n,t) in self.cpu.items() if n.lower()=="node.exe"),
                    samples=len(self.rows),sampling_interval_seconds=.025,
                    note="Simultaneous working sets; shared pages may be counted twice. Sampled CPU can miss short-lived children; Job accounting is authoritative total CPU.")


def simulated_budget(rows,budget_mib):
    peak=max((r["rss"] for r in rows),default=0);budget=budget_mib*1024**2
    first=next((r["seconds"] for r in rows if r["rss"]>budget),None)
    commit=max((r.get("commit",0) for r in rows),default=0)
    return dict(budget_mib=budget_mib,observed_peak_bytes=peak,headroom_bytes=budget-peak,
                exceeds_observed_rss=peak>budget,first_excess_seconds=first,
                observed_commit_peak_bytes=commit,commit_headroom_bytes=budget-commit,
                exceeds_sampled_private_commit=commit>budget,
                kind="Reproducible RSS trace replay; not an actual OOM experiment. Excludes web/OS overhead.")
