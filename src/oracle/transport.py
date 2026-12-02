"""Exact production transport and bounded pipe integration; validated against the frozen renderer."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time
import numpy as np
from src.oracle import core

WORKER=Path(__file__).with_name("worker.cjs")


def read_exact(stream,size):
    result=bytearray(size);view=memoryview(result);offset=0
    while offset<size:
        n=stream.readinto(view[offset:])
        if not n: raise EOFError("Incomplete renderer frame")
        offset+=n
    return result


def integrate_fast(image,scale,width,height,phase,padding=1,native_rows=64):
    """Same RGB integration; horizontal u8 integers summed by vector additions.

All source values are unsigned bytes. Horizontal sums are exact integers
smaller than 255*scale and are represented exactly in float64. This replaces
only the iterator implementation of the original horizontal sum. Corrections,
vertical sum, divisions and operation order after that sum are unchanged.
"""
    if image.dtype!=np.uint8: raise ValueError("Renderer RGB8 required")
    if scale<1 or int(scale)!=scale or min(phase)<0 or max(phase)>=1 or native_rows<1:
        raise ValueError("Invalid exact integration grid")
    if image.shape!=(height*scale+2*padding,width*scale+2*padding,3): raise ValueError("Grid mismatch")
    fx,fy=phase;xstop=padding+width*scale
    output=np.empty((height,width,3),dtype=np.float64)
    for y0 in range(0,height,native_rows):
        count=min(native_rows,height-y0);top=padding+y0*scale
        rows=image[top:top+count*scale+int(fy!=0)]
        columns=np.zeros((len(rows),width,3),dtype=np.float64)
        for offset in range(scale):
            columns+=rows[:,padding+offset:xstop+offset:scale]
        if fx:
            columns+=fx*(rows[:,padding+scale:xstop+scale:scale].astype(np.float64)-rows[:,padding:xstop:scale].astype(np.float64))
        columns/=scale
        integrated=columns[:count*scale].reshape(count,scale,width,3).sum(axis=1,dtype=np.float64)
        if fy:integrated+=fy*(columns[scale:count*scale+1:scale]-columns[:count*scale:scale])
        output[y0:y0+count]=integrated/scale
    return output


def integrate_pipe(stream,shape,scale,size,phase,padding,fast=False):
    """Consume full raw canvas, keeping only a native band and fractional halo.

Unused top/bottom padding is consumed but not stored. Synthetic padding in the
band adapter is never sampled by the unchanged integration function.
"""
    width,height=size;high_h,high_w,channels=shape
    if shape!=(height*scale+2*padding,width*scale+2*padding,3):raise ValueError("Grid mismatch")
    row_bytes=high_w*3
    read_exact(stream,padding*row_bytes)
    output=np.empty((height,width,3),dtype=np.float64)
    halo=None; extra=int(phase[1]!=0)
    integrate=integrate_fast if fast else core.integrate_bands
    for y0 in range(0,height,64):
        count=min(64,height-y0);needed=count*scale+extra
        prior=1 if halo is not None else 0
        raw=read_exact(stream,(needed-prior)*row_bytes)
        band=np.zeros((count*scale+2*padding,high_w,3),dtype=np.uint8)
        if halo is not None:band[padding]=halo
        band[padding+prior:padding+needed]=np.frombuffer(raw,dtype=np.uint8).reshape(needed-prior,high_w,3)
        output[y0:y0+count]=integrate(band,scale,width,count,phase,padding)
        halo=band[padding+count*scale].copy() if extra else None
        del band,raw
    read_exact(stream,(padding-extra)*row_bytes)
    return output


class Session:
    def __init__(self,runtime,directory,*,mode="band-file",worker=WORKER,batch=True,cache=False,fast=False,hash_pixels=False,
                 strip_native_rows=64,renderer_cache=None):
        self.runtime=runtime;self.directory=Path(directory).resolve()
        self.mode=mode;self.batch=batch;self.cache=cache;self.fast=fast;self.hash_pixels=hash_pixels
        if strip_native_rows < 1: raise ValueError("Invalid stripe height")
        self.strip_native_rows=strip_native_rows;self.renderer_cache=renderer_cache
        self.directory.mkdir(parents=True,exist_ok=True)
        self.error_file=tempfile.TemporaryFile()
        start=time.perf_counter()
        self.proc=subprocess.Popen([runtime.node,str(worker)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                   stderr=self.error_file,env=runtime.environment(),bufsize=0)
        self.ready=self.message();self.startup_seconds=time.perf_counter()-start
        if self.ready.get("type")!="ready":self.close();raise RuntimeError(self.ready)
        expected=json.loads((Path(__file__).resolve().parents[2]/"src/oracle/provenance.json").read_text())["renderer_versions"]
        if self.ready["versions"]!=expected:self.close();raise RuntimeError("Frozen renderer version mismatch")
        self.records=[];self.batches=0;self.peak=0;self.jobs=[];self.position=0

    def message(self):
        data=self.proc.stdout.readline()
        if not data:
            self.error_file.seek(0)
            raise RuntimeError("Renderer stopped: "+self.error_file.read().decode("utf-8",errors="replace"))
        value=json.loads(data)
        if value.get("type")=="error":raise RuntimeError(value["message"])
        return value

    def submit(self,jobs):
        self.jobs=jobs;self.position=0
        if self.batch:self.send(jobs)

    def send(self,jobs):
        bodies={};request_jobs=[]
        for job in jobs:
            width,height=job["size"];s=job["scale"];phase=job["phase"];pad=job["padding"]
            svg=core.sampling_svg(job["source"],s,phase,pad)
            head,_,body=svg.partition(">")
            key=hashlib.sha256(body.encode()).hexdigest();bodies[key]=body
            request_jobs.append(dict(id=job["id"],head=head+">",body=key,scale=s,stripRows=self.strip_native_rows*s,
                                     output=str(self.directory/f"frame-{job['id']}.rgb")))
        request=dict(jobs=request_jobs,bodies=bodies,mode=self.mode,cache=self.cache,hashPixels=self.hash_pixels)
        if self.renderer_cache is not None:request["rendererCache"]=self.renderer_cache
        encoded=(json.dumps(request)+"\n").encode()
        view=memoryview(encoded);offset=0
        while offset<len(view):
            count=self.proc.stdin.write(view[offset:])
            if not count:raise EOFError("Renderer input closed")
            offset+=count
        self.proc.stdin.flush();self.batches+=1

    def next(self):
        job=self.jobs[self.position];self.position+=1
        if not self.batch:self.send([job])
        s=job["scale"];phase=job["phase"];pad=job["padding"];width,height=job["size"]
        shape=(height*s+2*pad,width*s+2*pad,3)
        if self.mode in ("full-pipe","band-pipe"):
            header=self.message()
            if header.get("type")!="frame" or header["id"]!=job["id"]:raise ValueError("Frame order mismatch")
            if (header["height"],header["width"],3)!=shape or header["bytes"]!=int(np.prod(shape)):
                raise ValueError("Renderer returned a different sampling grid")
            started=time.perf_counter()
            native=integrate_pipe(self.proc.stdout,shape,s,job["size"],phase,pad,self.fast)
            integration_seconds=time.perf_counter()-started
            result=self.message()
        else:
            result=self.message();raw=self.directory/f"frame-{job['id']}.rgb"
            pixels=np.memmap(raw,mode="r",dtype=np.uint8,shape=shape)
            try:
                started=time.perf_counter()
                native=(integrate_fast if self.fast else core.integrate_bands)(pixels,s,width,height,phase,pad)
                integration_seconds=time.perf_counter()-started
            finally:del pixels
            raw.unlink()
        if result.get("type")!="done" or result["id"]!=job["id"]:raise ValueError("Unexpected frame completion")
        result["integration_seconds"]=integration_seconds
        self.records.append(result);self.peak=max(self.peak,result["peakRSSObservedBytes"])
        if not self.batch or self.position==len(self.jobs):
            done=self.message()
            if done.get("type")!="batch-done":raise ValueError("Unexpected batch completion")
        return native,self.peak

    def close(self):
        if getattr(self,"proc",None):
            self.proc.stdin.close()
            if self.proc.stdout:self.proc.stdout.close()
            start=time.perf_counter()
            code=self.proc.wait()
            self.shutdown_seconds=time.perf_counter()-start
            self.error_file.close();self.proc=None
            if code:raise RuntimeError(f"Renderer exited with code {code}")

    def __enter__(self):return self
    def __exit__(self,kind,*args):
        if kind is not None and self.proc is not None:
            # Owned failed child only, never retry a partial comparison.
            self.proc.terminate()
            try:self.close()
            except RuntimeError:pass
        else:self.close()
