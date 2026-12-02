"""Web budget and exact stripe experiment, separate from frozen science artifacts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys
import time
from unittest.mock import patch
import numpy as np
from PIL import Image
from src.oracle import pipeline as live, core, transport
from src.vectorize import preprocess_image
from tools.oracle_integration_audit import cases,contract,OUT as INTEGRATION
from tools.oracle_perf import audit as previous
from .resources import Trace,Job,affinity_bits,simulated_budget,host_memory,physical_core_masks

ROOT=live.PACKAGE.parents[1]
OUT=Path(os.environ.get("CHROMAPATH_BUDGET_OUTPUT",ROOT/"outputs/backend-investigation/oracle-web-budget"))
OLD=previous.OUT
SELECTED=(*previous.SELECTED,("gate","Mickey_Mouse"))
ORIGINAL_SESSION=transport.Session


def save(path,value):previous.save(path,value)
def read(path):return json.loads(Path(path).read_text(encoding="utf-8"))
def row_for(family,name):return next(r for f,r in cases() if (f,r["id"])==(family,name))


def session_class(mode="full",rows=64):
    class Selected(ORIGINAL_SESSION):
        def __init__(self,*args,**kwargs):
            if mode.startswith("stripe"):
                kwargs.update(mode="band-pipe",strip_native_rows=rows,renderer_cache=False)
            elif mode=="full-no-cache":kwargs.update(renderer_cache=False)
            super().__init__(*args,**kwargs)
    return Selected


def snapshot():
    file=OUT/"before.json"
    if file.exists():return read(file)
    source_files=[*sorted((ROOT/"src/oracle").glob("*.*")),ROOT/"api/app.py"]
    prior=read(OLD/"decision.json")
    allowed={"src\\oracle\\transport.py","src\\oracle\\worker.cjs"}
    for name,sha in prior["sources"].items():
        if name not in allowed:assert live.digest(ROOT/name)==sha,name
    result=dict(previous_decision_sha256=live.digest(OLD/"decision.json"),
        previous_source_hashes=prior["sources"],
        sources_at_start={str(p.relative_to(ROOT)):live.digest(p) for p in source_files if p.is_file()},
        preservation=contract(),cpu_logical_count=os.cpu_count(),available_affinity=affinity_bits(),
        original_five=[list(x) for x in previous.SELECTED],extra_complex_case=["gate","Mickey_Mouse"],
        no_quality_changes=True,no_api_activation=True)
    save(file,result);return result


def pilot():
    snapshot();results=[]
    # Predetermined implementation stripes, not score/fixture thresholds.
    modes=[("full",64),("full-no-cache",64),("stripe",64),("stripe",128),("stripe",256),("stripe",512)]
    for mode,rows in modes:
        row=row_for("gate","Cubo mágico");d=OUT/"pilot"/f"{mode}-{rows}"
        target=d/"measurement.json"
        if target.exists():results.append(read(target));continue
        olddir=INTEGRATION/"parity/gate/Cubo mágico"
        source=(olddir/"normal.svg").read_text()
        size=tuple(row["size"]) if "size" in row else Image.open(Path(row["directory"])/"prepared.png").size
        jobs=[dict(id=i,name="normal",source=source,size=size,scale=s,phase=(.5,.5),padding=1)
              for i,s in enumerate((2,4,8))]
        with Trace() as memory,session_class(mode,rows)(live.Runtime.configured(),d,mode="full-pipe",
                                    batch=True,fast=True,hash_pixels=True) as renderer:
            began=time.perf_counter();renderer.submit(jobs);verified=[]
            for job in jobs:
                actual,_=renderer.next()
                expected=previous.reference_pixels(row,"normal",source,size,job["scale"],job["phase"],1)
                assert np.array_equal(actual,expected)
                assert hashlib.sha256(memoryview(actual)).digest()==hashlib.sha256(memoryview(expected)).digest()
                tag=f"normal-grid-{job['scale']}-0.5-0.5-1-render.json"
                expected_hash=read(Path(row["directory"])/tag)["raw_rgb_sha256"]
                assert renderer.records[-1]["raw_sha256"]==expected_hash
                verified.append(dict(scale=job["scale"],raw_and_native_bits_exact=True))
                del actual,expected
            elapsed=time.perf_counter()-began
        result=dict(mode=mode,native_stripe_rows=rows,seconds=elapsed,memory=memory.report(),
                    observations=verified,records=renderer.records,
                    note="Three existing Cube observations including 8x; validation overhead included, not conversion benchmark.")
        save(target,result);results.append(result)
        print("PILOT",mode,rows,round(elapsed,3),round(result["memory"]["simultaneous_tree_peak_observed_bytes"]/1024**2,1),"MiB",flush=True)
    save(OUT/"pilot.json",dict(rows=results,all_exact=True))


def worker(family,name,mode,rows,label):
    row=row_for(family,name);d=OUT/"runs"/label
    d.mkdir(parents=True,exist_ok=True)
    print("READY",flush=True)
    if os.environ.get("CHROMAPATH_BUDGET_BARRIER")=="1":sys.stdin.readline()
    with Trace() as memory,patch.object(transport,"Session",session_class(mode,rows)):
        began=time.perf_counter()
        image=preprocess_image(Path(row["directory"])/"prepared.png")
        text,report=live.convert(image,row["preprocessing"]["filter_speckle"],directory=d)
        elapsed=time.perf_counter()-began
    expected=read(INTEGRATION/"parity"/family/name/"production-report.json")
    for key in ("winner","fallback","status","fit","registered","realizations","comparisons"):
        assert report[key]==expected[key],(name,key)
    assert text==(INTEGRATION/"parity"/family/name/"selected.svg").read_text()
    (d/"selected.svg").write_text(text,encoding="utf-8")
    width,height=image.size;execution=report["execution"]
    result=dict(id=name,family=family,mode=mode,native_stripe_rows=rows,
                size=[width,height],native_pixels=width*height,high_pixels_8x=(width*8+6)*(height*8+6),
                paths=len(re.findall(r"<path\b",text)),candidates=len(report["fit"]["candidates"]),
                eligible_regions=report["registered"]["eligible_count"],renders=execution["logical_renders"],
                seconds=elapsed,renderer_wall_seconds=execution["raster_seconds"],
                python_cpu_sampled_seconds=memory.report()["sampled_python_cpu_seconds"],
                node_cpu_sampled_seconds=memory.report()["sampled_node_cpu_seconds"],
                memory=memory.report(),execution=execution,quality_exact=True,
                largest_raw_rgb_bytes=(width*8+6)*(height*8+6)*3,
                theoretical_rgba_canvas_bytes=(width*8+6)*(height*8+6)*4,
                maximum_returned_raw_buffer_bytes=(width*8+6)*min(height*8+6,rows*8)*3 if mode.startswith("stripe") else (width*8+6)*(height*8+6)*3,
                retained_native_float64_bytes=width*height*3*8,
                renderer_internal_framebuffer_avoided=False,
                note="No full output RGB buffer with stripe transport; Cairo may still materialize the full source canvas. Renderer/read/write wall times overlap.")
    save(d/"trace.json",memory.rows);save(d/"measurement.json",result)
    print("DONE",label,round(elapsed,3),flush=True)


def launch(family,name,mode,rows,label,memory_mib=None,cpu_count=None,affinity_mask=None):
    d=OUT/"runs"/label;d.mkdir(parents=True,exist_ok=True)
    log=open(d/"process.log","w",encoding="utf-8")
    env=dict(os.environ,CHROMAPATH_BUDGET_BARRIER="1")
    proc=subprocess.Popen([sys.executable,"-B","-u","-m","tools.oracle_web_budget.audit","worker",
        "--family",family,"--case",name,"--mode",mode,"--rows",str(rows),"--label",label],
        cwd=ROOT,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log,text=True)
    ready=proc.stdout.readline();log.write(ready);log.flush()
    if ready.strip()!="READY":
        proc.wait();log.close();raise RuntimeError(f"Worker failed before resource attachment: {label}")
    job=Job(memory_mib,cpu_count,affinity_mask)
    try:job.assign(proc)
    except Exception:
        proc.terminate();proc.wait();job.close();log.close();raise
    proc.stdin.write("go\n");proc.stdin.flush();proc.stdin.close();proc.stdin=None
    return dict(process=proc,job=job,log=log,directory=d,start=time.perf_counter(),
                id=name,label=label,mode=mode)


def finish_run(running):
    p=running["process"]
    sample=OUT/f"benchmark-{running['mode']}-128.json"
    measured=next((r["measurement"]["seconds"] for r in read(sample)["rows"] if r["id"]==running["id"]),None) if sample.exists() else None
    # Diagnostic safety only: fail the entire hung experiment, never select a
    # result from truncated observations. No deadline is added to the product.
    deadline=max(60,4*measured+30) if measured is not None else 600
    timed_out=False
    try:output,_=p.communicate(timeout=deadline)
    except subprocess.TimeoutExpired:
        timed_out=True;running["job"].terminate();output,_=p.communicate()
    end=time.perf_counter();running["log"].write(output);running["log"].close()
    accounting=running["job"].report();running["job"].close()
    result=dict(id=running["id"],label=running["label"],mode=running["mode"],
                exit_code=p.returncode,job=accounting,wall_seconds=end-running["start"],
                success=p.returncode==0 and not timed_out,start=running["start"],end=end,
                experimental_watchdog_seconds=deadline,experimental_watchdog_fired=timed_out,
                watchdog_is_not_a_product_limit=True)
    if result["success"]:result["measurement"]=read(running["directory"]/"measurement.json")
    else:
        result["error_tail"]=(running["directory"]/"process.log").read_text()[-4000:]
        result["no_selected_svg_on_failure"]=not (running["directory"]/"selected.svg").exists()
    save(running["directory"]/"job-result.json",result)
    print("RESOURCE RUN",running["label"],p.returncode,round(result.get("measurement",{}).get("seconds",result["wall_seconds"]),3),flush=True)
    return result


def benchmark(mode,rows):
    result=[]
    for family,name in SELECTED:
        label=f"benchmark-{mode}-{rows}-{name}";file=OUT/"runs"/label/"job-result.json"
        r=read(file) if file.exists() else finish_run(launch(family,name,mode,rows,label))
        assert r["success"];result.append(r)
    save(OUT/f"benchmark-{mode}-{rows}.json",dict(rows=result,conversion_only_timer=True,
        sequential_cold_workers=True,api_not_included=True))


def validate(mode,rows):
    # Reuse the exact fresh-raster verifier; new outputs, no replay to decision.
    directory=OUT/f"validation-{mode}-{rows}"
    signature=dict(mode=mode,stripe_native_rows=rows,
        sources={str(p.relative_to(ROOT)):live.digest(p) for p in (ROOT/"src/oracle").glob("*.*") if p.is_file()})
    if (directory/"implementation.json").exists():
        assert read(directory/"implementation.json")==signature,"Stale validation checkpoint"
    else:save(directory/"implementation.json",signature)
    with patch.object(previous,"OUT",directory),patch.object(transport,"Session",session_class(mode,rows)):
        previous.validate()


def budget(mode,rows):
    benchmarks=read(OUT/f"benchmark-{mode}-{rows}.json")["rows"]
    simulations=[]
    for r in benchmarks:
        trace=read(OUT/"runs"/r["label"]/"trace.json")
        simulations.append(dict(id=r["id"],profiles=[simulated_budget(trace,m) for m in (512,1024,2048,4096)]))
    actual=[]
    for memory_mib in (512,1024,2048,4096):
        for name in ("openmoji-parrot","Cubo mágico"):
            family="development" if name=="openmoji-parrot" else "gate"
            label=f"limit-{mode}-{rows}-{memory_mib}-{name}";target=OUT/"runs"/label/"job-result.json"
            r=read(target) if target.exists() else finish_run(launch(family,name,mode,rows,label,memory_mib))
            actual.append(r)
    cpu=[]
    for cpus in (1,2):
        for name in ("seam-384-phase0","Cubo mágico"):
            label=f"cpu-{mode}-{rows}-{cpus}-{name}"
            target=OUT/"runs"/label/"job-result.json"
            r=read(target) if target.exists() else finish_run(launch("gate",name,mode,rows,label,None,cpus))
            cpu.append(r)
    save(OUT/f"budget-{mode}-{rows}.json",dict(trace_simulations=simulations,actual_job_memory_limits=actual,
          actual_cpu_affinity=cpu,no_swap_configuration_changed=True,not_cloud_server_validation=True))


def concurrency(mode,rows):
    physical_cpu(mode,rows)
    reports=[]
    # All requests submitted at time zero, FIFO. Cube plus two ordinary jobs.
    requests=[("gate","Cubo mágico"),("gate","seam-384-phase0"),("development","openmoji-parrot")]
    for workers in (1,2,3):
        target=OUT/f"queue-{mode}-{rows}-{workers}.json"
        if target.exists():reports.append(read(target));continue
        prior=read(OUT/f"benchmark-{mode}-{rows}.json")["rows"]
        estimate=sum(sorted((r["measurement"]["memory"]["simultaneous_tree_peak_observed_bytes"] for r in prior),reverse=True)[:workers])
        # Experimental host safety only, never a product eligibility/score threshold.
        available=host_memory()
        if workers==3 and (estimate>4*1024**3 or estimate>available["available_physical_bytes"]):
            reports.append(dict(workers=3,skipped=True,reason="No measured headroom in 4 GiB scenario"));continue
        active=[];done=[];pending=list(enumerate(requests));begin=time.perf_counter()
        with Trace() as memory:
            while pending or active:
                while pending and len(active)<workers:
                    index,(family,name)=pending.pop(0)
                    r=launch(family,name,mode,rows,f"queue-{mode}-{rows}-{workers}-{index}-{name}")
                    r["queue_wait_seconds"]=r["start"]-begin;r["index"]=index;active.append(r)
                ready=next((r for r in active if r["process"].poll() is not None),None)
                if ready is None:time.sleep(.025);continue
                result=finish_run(ready);result["queue_wait_seconds"]=ready["queue_wait_seconds"]
                result["index"]=ready["index"];done.append(result);active.remove(ready)
        elapsed=time.perf_counter()-begin
        report=dict(workers=workers,requests=done,total_seconds=elapsed,
            throughput_per_minute=60*len(done)/elapsed,
            memory=memory.report(),failure_count=sum(not r["success"] for r in done),
            host_before=available,conservative_sum_of_request_peaks_bytes=estimate,
            fifo_all_arrive_at_zero=True,no_api_or_product_queue=True,
            note="Cold Python process per request, max concurrent workers enforced. Coordinator RSS included. Not a warm pool or a cloud vCPU quota.")
        save(target,report);reports.append(report)
        print("QUEUE",workers,round(elapsed,3),round(report["memory"]["simultaneous_tree_peak_observed_bytes"]/1024**2,1),"MiB",flush=True)
    save(OUT/f"concurrency-{mode}-{rows}.json",reports)


def physical_cpu(mode,rows):
    target=OUT/f"cpu-distinct-cores-{mode}-{rows}.json"
    if target.exists():return read(target)
    masks=physical_core_masks();available=sum(affinity_bits())
    representatives=[(mask&available)&-(mask&available) for mask in masks if mask&available]
    if len(representatives)<2:raise RuntimeError("Two distinct physical cores unavailable")
    mask=sum(representatives[:2]);results=[]
    for name in ("seam-384-phase0","Cubo mágico"):
        label=f"cpu-two-physical-{mode}-{rows}-{name}"
        file=OUT/"runs"/label/"job-result.json"
        result=read(file) if file.exists() else finish_run(launch("gate",name,mode,rows,label,2048,2,mask))
        assert result["success"];results.append(result)
    result=dict(physical_core_masks=masks,test_mask=mask,logical_processors=2,
        distinct_physical_cores=2,memory_cap_mib=2048,rows=results,
        earlier_affinity_two_adjacent_mask=sum(affinity_bits()[:2]),
        note="Earlier 1/2-adjacent-logical tests remain valid but two adjacent slots share one physical core here. This additional test uses one logical slot on each of two cores. Still not a cloud vCPU quota.")
    save(target,result);return result


def stress(mode,rows):
    """Two simultaneous worst-known inputs, not just one expensive plus small."""
    budget_all(mode,rows)
    target=OUT/f"stress-{mode}-{rows}.json"
    if target.exists():return read(target)
    begin=time.perf_counter()
    with Trace() as memory:
        running=[launch("gate","Cubo mágico",mode,rows,f"stress-{mode}-{rows}-{i}-cube") for i in range(2)]
        results=[]
        while running:
            ready=next((r for r in running if r["process"].poll() is not None),None)
            if ready is None:time.sleep(.025);continue
            results.append(finish_run(ready));running.remove(ready)
    result=dict(concurrency=2,requests=results,total_seconds=time.perf_counter()-begin,
                memory=memory.report(),failure_count=sum(not r["success"] for r in results),
                two_worst_known_requests=True,no_api_activation=True)
    result["throughput_per_minute"]=120/result["total_seconds"]
    save(target,result)
    print("STRESS TWO CUBES",round(result["total_seconds"],3),
          round(result["memory"]["simultaneous_tree_peak_observed_bytes"]/1024**2,1),"MiB",flush=True)


def budget_all(mode,rows):
    """Complete the 4 RAM profiles on all six representatives, reuse prior eight."""
    target=OUT/f"budget-all-sample-{mode}-{rows}.json"
    if target.exists():return read(target)
    earlier=read(OUT/f"budget-{mode}-{rows}.json")["actual_job_memory_limits"]
    indexed={(r["job"]["memory_limit_mib"],r["id"]):r for r in earlier};results=[]
    for memory_mib in (512,1024,2048,4096):
        for family,name in SELECTED:
            key=(memory_mib,name)
            if key in indexed:result=indexed[key]
            else:
                label=f"limit-{mode}-{rows}-{memory_mib}-{name}"
                file=OUT/"runs"/label/"job-result.json"
                result=read(file) if file.exists() else finish_run(launch(family,name,mode,rows,label,memory_mib))
            results.append(result)
    assert len(results)==24
    result=dict(profiles_mib=[512,1024,2048,4096],sample_inputs=6,actual_limited_runs=results,
                reused_valid_prior_runs=len(earlier),no_swap_configuration_change=True,
                limit_applied_after_imports_before_conversion=True,not_linux_cgroup_validation=True)
    save(target,result);return result


def preservation():
    status=contract()
    import tools.oracle_integration_audit as original
    target=OUT/"final-tests";target.mkdir(parents=True,exist_ok=True)
    with patch.object(original,"OUT",target):original.suites()
    with patch.multiple(original,OUT=OUT/"legacy-regeneration",contract=lambda:status):original.baseline()
    save(OUT/"preservation.json",dict(preservation=status,api_sha256=live.digest(ROOT/"api/app.py"),
          default_legacy_36_regenerated_exact=True,scientific_candidate_unchanged=True))


def summary(mode,rows):
    full=read(OUT/"benchmark-full-64.json")["rows"]
    after=read(OUT/f"benchmark-{mode}-{rows}.json")["rows"]
    results={}
    for label,values in (("full_current",full),("memory_reduced",after)):
        five=[r for r in values if (r["measurement"]["family"],r["id"]) in previous.SELECTED]
        ts=[r["measurement"]["seconds"] for r in five]
        results[label]=dict(mean_seconds=statistics.mean(ts),median_seconds=statistics.median(ts),
            max_seconds=max(ts),min_seconds=min(ts),
            cube_seconds=next(r["measurement"]["seconds"] for r in five if r["id"]=="Cubo mágico"),
            simultaneous_peak_bytes=max(r["measurement"]["memory"]["simultaneous_tree_peak_observed_bytes"] for r in five),
            python_peak_bytes=max(r["measurement"]["memory"]["python_rss_peak_observed_bytes"] for r in five),
            node_peak_bytes=max(r["measurement"]["memory"]["node_rss_peak_observed_bytes"] for r in five),
            logical_renders=sum(r["measurement"]["renders"] for r in five),
            rasterizer_calls=sum(r["measurement"]["execution"]["rasterizer_calls"] for r in five),
            node_initializations=len(five)*2)
    samples=[r["measurement"] for r in after]
    correlations={}
    for variable in ("native_pixels","high_pixels_8x","paths","candidates","eligible_regions","renders"):
        xs=np.array([r[variable] for r in samples],float)
        correlations[variable]={}
        for label,ys in (("seconds",[r["seconds"] for r in samples]),
                         ("rss",[r["memory"]["simultaneous_tree_peak_observed_bytes"] for r in samples])):
            correlations[variable][label]=float(np.corrcoef(xs,ys)[0,1]) if np.std(xs)>0 else None
    workload=np.array([r["native_pixels"]*r["renders"] for r in samples],float)
    correlations["native_pixels_times_renders"]=dict(
        seconds=float(np.corrcoef(workload,[r["seconds"] for r in samples])[0,1]),
        rss=float(np.corrcoef(workload,[r["memory"]["simultaneous_tree_peak_observed_bytes"] for r in samples])[0,1]))
    validation=read(OUT/f"validation-{mode}-{rows}/validation.json")
    tests=read(OUT/"final-tests/test-results.json")
    assert validation["zero_difference"] and validation["fresh_renders"]==5373
    assert all(r["exit_code"]==0 for r in tests.values())
    result=dict(decision="B - exact quality, bounded output memory, queue or stronger server required",
        mode=mode,stripe_native_rows=rows,summary=results,descriptive_correlations_six_images=correlations,
        small_sample_confounded_not_causal_prediction=True,
        historical_perf=read(OLD/"benchmark.json")["summary"],
        speed_ratio_current_full_over_reduced=results["full_current"]["mean_seconds"]/results["memory_reduced"]["mean_seconds"],
        actual_budget=read(OUT/f"budget-{mode}-{rows}.json"),
        actual_all_six_resource_profiles=read(OUT/f"budget-all-sample-{mode}-{rows}.json"),
        error_only_success_path_certificate=read(OUT/"error-only-certificate.json"),
        manual_resource_probe_interventions=read(OUT/"manual-interventions.json"),
        actual_two_distinct_core_budget=read(OUT/f"cpu-distinct-cores-{mode}-{rows}.json"),
        concurrency=read(OUT/f"concurrency-{mode}-{rows}.json"),
        two_worst_case_stress=read(OUT/f"stress-{mode}-{rows}.json"),
        fresh_equivalent_inputs=86,fresh_equivalent_frames=5373,tests=tests,
        preservation=read(OUT/"preservation.json"),production_active_transport="full-pipe",
        reduction_remains_experimental=True,api_activation=False,product_limits_added=False,
        no_candidate_metric_protocol_threshold_or_early_exit_change=True,
        sources={str(p.relative_to(ROOT)):live.digest(p) for p in (ROOT/"src/oracle").glob("*.*") if p.is_file()},
        experiment_sources={str(p.relative_to(ROOT)):live.digest(p) for p in Path(__file__).parent.glob("*.py")},
        ram_reduction_fraction=1-results["memory_reduced"]["simultaneous_peak_bytes"]/results["full_current"]["simultaneous_peak_bytes"],
        no_guarantee_of_renderer_internal_constant_memory=True,
        cpu_affinity_is_not_cloud_vcpu_quota=True,no_linux_deployment_validated=True,
        commit_or_push=False)
    save(OUT/"decision.json",result)
    print("SUMMARY",json.dumps(results),flush=True)


def failure_child(label,worker_path):
    """Invalid extraction fails after the header; no fit, score or corpus used."""
    print("READY",flush=True);sys.stdin.readline()
    d=OUT/"failure-protocol"/label
    source='<svg xmlns="http://www.w3.org/2000/svg" width="50" height="70"><path d="M1,1L49,69L1,69Z"/></svg>'
    job=dict(id=0,name="normal",source=source,size=(50,70),scale=8,phase=(0,0),padding=1)
    try:
        with ORIGINAL_SESSION(live.Runtime.configured(),d,mode="band-pipe",fast=True,worker=Path(worker_path)) as session:
            session.jobs=[job]
            request=dict(mode="band-pipe",jobs=[dict(id=0,svg=core.sampling_svg(source,8,(0,0),1),scale=8,stripRows=0)],
                         cache=False,hashPixels=False)
            session.proc.stdin.write((json.dumps(request)+"\n").encode());session.proc.stdin.flush()
            session.next()
        raise AssertionError("Invalid extraction accepted")
    except (EOFError,RuntimeError,ValueError) as error:
        save(d/"result.json",dict(explicit_failure=True,kind=type(error).__name__,message=str(error),
            no_fit_or_score_or_corpus_used=True,no_selected_svg=True))
        print("EXPLICIT FAILURE",type(error).__name__,flush=True)


def failure_probe(label):
    import shutil
    d=OUT/"failure-protocol"/label;d.mkdir(parents=True,exist_ok=True)
    # Archival snapshot of the actual renderer used; not a second implementation.
    worker_path=d/"worker-snapshot.cjs"
    shutil.copyfile(transport.WORKER,worker_path)
    p=subprocess.Popen([sys.executable,"-B","-u","-m","tools.oracle_web_budget.audit","failure-child",
                        "--label",label,"--worker-path",str(worker_path)],cwd=ROOT,
                        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,
                        env=dict(os.environ,CHROMAPATH_BUDGET_OUTPUT=str(OUT)))
    assert p.stdout.readline().strip()=="READY"
    job=Job();job.assign(p);p.stdin.write("go\n");p.stdin.flush();p.stdin.close();p.stdin=None
    started=time.perf_counter();timed_out=False
    try:stdout,stderr=p.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        timed_out=True;job.terminate();stdout,stderr=p.communicate()
    report=dict(label=label,seconds=time.perf_counter()-started,watchdog_fired=timed_out,
                exit_code=p.returncode,stdout=stdout,stderr=stderr,job=job.report(),
                worker_sha256=live.digest(worker_path),diagnostic_watchdog_only=True,
                explicit_failure=read(d/"result.json") if (d/"result.json").exists() else None)
    job.close();save(d/"probe.json",report);print(json.dumps(report),flush=True)


def error_certificate():
    before=OUT/"failure-protocol/before-error-close/worker-snapshot.cjs"
    old=before.read_text();new=transport.WORKER.read_text()
    original="process.exitCode=1;break;"
    replacement="process.stdin.destroy();process.exit(1);"
    assert old.count(original)==1 and old.replace(original,replacement)==new
    signature=read(OUT/"validation-stripe-128/implementation.json")
    assert live.digest(before)==signature["sources"]["src\\oracle\\worker.cjs"]
    for name,sha in signature["sources"].items():
        if name!="src\\oracle\\worker.cjs":assert live.digest(ROOT/name)==sha,name
    earlier=read(OUT/"failure-protocol/before-error-close/probe.json")
    fixed=read(OUT/"failure-protocol/after-error-close/probe.json")
    recheck=read(OUT/"failure-protocol/limited-recheck.json")
    assert earlier["watchdog_fired"] and not fixed["watchdog_fired"]
    assert fixed["explicit_failure"]["explicit_failure"]
    assert not recheck["success"] and recheck["no_selected_svg_on_failure"] and not recheck["experimental_watchdog_fired"]
    save(OUT/"error-only-certificate.json",dict(
        old_validated_worker_sha256=live.digest(before),current_worker_sha256=live.digest(transport.WORKER),
        exact_entire_file_comparison_except_one_fatal_error_exit=True,
        every_successful_render_statement_unchanged=True,
        scientific_core_backend_registration_candidates_conditions_transport_unchanged=True,
        reused_valid_fresh_success_observations=read(OUT/"validation-stripe-128/validation.json")["fresh_renders"],
        no_claim_that_all_5373_frames_were_rendered_again_after_error_only_change=True,
        isolated_failure_before_and_after=fixed,original_low_memory_case_rechecked=recheck,
        old_hang_not_reclassified_as_natural_graceful_failure=True))
    print("ERROR-ONLY CERTIFICATE PASS: successful path unchanged; failure closes stream",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("stage",choices=("snapshot","pilot","worker","benchmark","validate","budget","budget_all","concurrency","stress","physical_cpu","preservation","summary","failure-child","failure-probe","error_certificate"))
    p.add_argument("--family");p.add_argument("--case");p.add_argument("--mode",default="full");p.add_argument("--rows",type=int,default=64);p.add_argument("--label",default="manual")
    p.add_argument("--worker-path")
    a=p.parse_args()
    if a.stage=="worker":worker(a.family,a.case,a.mode,a.rows,a.label)
    elif a.stage=="failure-child":failure_child(a.label,a.worker_path)
    elif a.stage=="failure-probe":failure_probe(a.label)
    elif a.stage in ("snapshot","pilot","preservation","error_certificate"):globals()[a.stage]()
    else:globals()[a.stage](a.mode,a.rows)
