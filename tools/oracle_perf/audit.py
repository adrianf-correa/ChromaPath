"""Phase-separated exact execution-cost audit; immutable scientific baseline."""
import argparse
from collections import defaultdict
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch
import numpy as np
from PIL import Image
from src.oracle import pipeline as live
from src.oracle import core
from src.preprocess import preprocess_colors
from src.vectorize import preprocess_image
from tools.oracle_integration_audit import cases, contract, OUT as INTEGRATION
from .memory import Monitor
from .transport import Session

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs/backend-investigation/oracle-exact-performance"
SELECTED = (("development","drifting-leaf-128"),("development","openmoji-parrot"),
            ("gate","thin-neck-192-phase0.5"),("gate","seam-384-phase0"),("gate","Cubo mágico"))


def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2),encoding="utf-8")


def snapshot():
    OUT.mkdir(parents=True,exist_ok=True)
    before = OUT / "before.json"
    if before.exists(): return json.loads(before.read_text())
    integration = json.loads((INTEGRATION/"integration-decision.json").read_text())
    for name,expected in integration["integration_implementation_sha256"].items():
        assert live.digest(ROOT/name)==expected,name
    for path in (ROOT/"src/oracle").glob("*.*"):
        destination = OUT/"before-src"/path.relative_to(ROOT)
        destination.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(path,destination)
    result = dict(integration_decision_sha256=live.digest(INTEGRATION/"integration-decision.json"),
                  sources=integration["integration_implementation_sha256"], preservation=contract(),
                  sample=[dict(family=f,id=n) for f,n in SELECTED],quality_and_decisions_frozen=True)
    save(before,result)
    return result


def raw_input(row):
    baseline = json.loads((ROOT/"outputs/geometry-baseline-20260908/baseline.json").read_text())["reports"]
    for name in baseline:
        if Path(name).stem==row["id"]: return Path(name)
    d=Path(row["directory"])
    for path in (Path(row.get("source_directory",d))/"input.png",d/"input.png",d/"reference-1x.png"):
        if path.exists(): return path
    raise FileNotFoundError(row["id"])


class Profile:
    def __init__(self):
        self.rows=defaultdict(lambda:dict(inclusive_seconds=0.,exclusive_seconds=0.,calls=0))
        self.stack=[]; self.renders=[]; self.pixels=[]; self.context=None; self.processes=[]

    def timed(self,label,function):
        def wrapped(*args,**kwargs):
            mark=[time.perf_counter(),0.]
            self.stack.append(mark)
            try: return function(*args,**kwargs)
            finally:
                elapsed=time.perf_counter()-mark[0]; self.stack.pop()
                if self.stack: self.stack[-1][1]+=elapsed
                row=self.rows[label]; row["inclusive_seconds"]+=elapsed
                row["exclusive_seconds"]+=elapsed-mark[1]; row["calls"]+=1
        return wrapped

    def install(self,stack):
        for module,name,label in ((live,"backend","base_vectorization"),(live,"register","eligibility"),
                (live,"candidates","candidate_creation"),(core,"sampling_svg","sampling_serialization"),
                (core,"mse","MSE"),(core,"comparisons","paired_comparison"),(core,"observe","fitter_calls"),
                (tempfile.TemporaryDirectory,"cleanup","cleanup")):
            stack.enter_context(patch.object(module,name,self.timed(label,getattr(module,name))))
        for name in ("write_text","write_bytes","read_text","read_bytes"):
            stack.enter_context(patch.object(Path,name,self.timed("python_file_IO",getattr(Path,name))))
        integrate=core.integrate_bands
        def observed(*args,**kwargs):
            result=integrate(*args,**kwargs)
            self.pixels.append(dict(condition=self.context,native_sha256=hashlib.sha256(memoryview(result)).hexdigest()))
            return result
        stack.enter_context(patch.object(core,"integrate_bands",self.timed("integration",observed)))
        run=subprocess.run
        def invoke(argv,*args,**kwargs):
            renderer=len(argv)>1 and Path(str(argv[1])).name=="render.cjs"
            if renderer: argv=[argv[0],str(ROOT/"tools/oracle_perf/profile_renderer.cjs"),*argv[2:]]
            started=time.perf_counter(); result=run(argv,*args,**kwargs); elapsed=time.perf_counter()-started
            self.processes.append(dict(node="node" in Path(str(argv[0])).name.lower(),
                                       renderer=renderer,seconds=elapsed))
            if renderer:
                data=json.loads(result.stdout); rec=data["records"][0]
                self.renders.append(dict(condition=self.context,client_seconds=elapsed,
                     ready_seconds=data["profile"]["readyMs"]/1000,
                     unassigned_transport_lifecycle_seconds=max(0,elapsed-data["profile"]["scriptMs"]/1000),
                     **rec["profile"],bytes=rec["bytes"],width=rec["width"],height=rec["height"]))
            return result
        stack.enter_context(patch.object(subprocess,"run",self.timed("subprocess",invoke)))
        old_render=live.integrated_render
        def context(source,size,scale,phase,padding,runtime,directory):
            self.context=dict(svg_sha256=hashlib.sha256(source.encode()).hexdigest(),scale=scale,phase=list(phase),padding=padding)
            return old_render(source,size,scale,phase,padding,runtime,directory)
        stack.enter_context(patch.object(live,"integrated_render",self.timed("render_observation",context)))


def profile_worker(family,name):
    row=next(r for f,r in cases() if (f,r["id"])==(family,name))
    d=OUT/"phase1"/name
    d.mkdir(parents=True,exist_ok=True)
    profiler=Profile()
    with Monitor() as memory, ExitStack() as stack:
        profiler.install(stack)
        started=time.perf_counter()
        preprocess_start=time.perf_counter()
        prep=preprocess_colors(raw_input(row),d/"prepared.png")
        profiler.rows["preprocessing"]=dict(inclusive_seconds=time.perf_counter()-preprocess_start,
            exclusive_seconds=time.perf_counter()-preprocess_start,calls=1)
        assert live.digest(d/"prepared.png")==live.digest(Path(row["directory"])/"prepared.png")
        image=preprocess_image(d/"prepared.png")
        text,report=live.convert(image,prep["filter_speckle"],directory=d)
        begin=time.perf_counter();(d/"selected.svg").write_text(text,encoding="utf-8")
        profiler.rows["chosen_svg"]=dict(inclusive_seconds=time.perf_counter()-begin,exclusive_seconds=time.perf_counter()-begin,calls=1)
        total=time.perf_counter()-started
    expected=json.loads((INTEGRATION/"parity"/family/name/"production-report.json").read_text())
    for key in ("winner","fallback","realizations","comparisons"): assert report[key]==expected[key],(name,key)
    assert text==(INTEGRATION/"parity"/family/name/"selected.svg").read_text()
    table={}
    for label,record in profiler.rows.items():
        table[label]=dict(**record,percent_inclusive=100*record["inclusive_seconds"]/total,
                         mean_call_seconds=record["inclusive_seconds"]/record["calls"])
    by_factor=defaultdict(lambda:dict(render_seconds=0.,client_seconds=0.,renders=0,bands=0,bytes=0))
    by_grid=defaultdict(lambda:dict(render_seconds=0.,renders=0))
    for render in profiler.renders:
        factor=str(render["condition"]["scale"]); grid=json.dumps({k:v for k,v in render["condition"].items() if k!="svg_sha256"},sort_keys=True)
        x=by_factor[factor];x["render_seconds"]+=render["renderMs"]/1000;x["client_seconds"]+=render["client_seconds"]
        x["renders"]+=1;x["bands"]+=render["bandCalls"];x["bytes"]+=render["bytes"]
        x=by_grid[grid];x["render_seconds"]+=render["renderMs"]/1000;x["renders"]+=1
    result=dict(id=name,family=family,total_seconds=total,table=table,render_by_factor=by_factor,
        render_by_phase_origin=by_grid,renders=profiler.renders,pixels=profiler.pixels,
        node_initializations=sum(p["node"] for p in profiler.processes),
        renderer_initializations=sum(p["renderer"] for p in profiler.processes),
        renderer_ready_seconds=sum(r["ready_seconds"] for r in profiler.renders),
        raw_output_bytes=sum(r["bytes"] for r in profiler.renders),renders_count=len(profiler.renders),
        actual_band_render_calls=sum(r["bandCalls"] for r in profiler.renders),
        distinct_candidates=len(report["fit"]["candidates"]),memory=memory.report(),exact_to_integration=True,
        timing_note="Nested inclusive/exclusive timing. Inclusive rows overlap; do not sum percentages. Node ready is its process clock including module setup; parent transport/lifecycle residual measured separately.",
        profiler_overhead_note="Memory sampling and native hashing are included; final benchmark runs without phase instrumentation.")
    save(d/"profile.json",result)
    print("PROFILE",name,round(total,3),"seconds",result["node_initializations"],"Node starts",
          result["actual_band_render_calls"],"band renders; decision exact",flush=True)


def profile():
    snapshot()
    for family,name in SELECTED:
        target=OUT/"phase1"/name/"profile.json"
        if not target.exists():
            subprocess.run([sys.executable,"-B","-m","tools.oracle_perf.audit","worker","--family",family,"--case",name],check=True,cwd=ROOT)
    reports=[json.loads((OUT/"phase1"/name/"profile.json").read_text()) for _,name in SELECTED]
    total=sum(r["total_seconds"] for r in reports)
    result=dict(cases=reports,total_seconds=total,profile_before_optimization=True,
                aggregate_render_seconds=sum(x["renderMs"]/1000 for r in reports for x in r["renders"]),
                aggregate_startup_ready_seconds=sum(r["renderer_ready_seconds"] for r in reports),
                frame_observations=sum(r["renders_count"] for r in reports),
                band_render_calls=sum(r["actual_band_render_calls"] for r in reports))
    save(OUT/"phase1.json",result)
    print("PROFILE COMPLETE",json.dumps({k:v for k,v in result.items() if k!="cases"}),flush=True)


def reference_pixels(row,name,source,size,scale,phase,pad):
    # Independently compare actual fresh pixels, not just scores or decisions.
    from tools.oracle_integration_audit import pixel_replay
    return pixel_replay(Path(row["directory"]).resolve())(name,source,size,scale,phase,pad)[0]


def operations():
    assert (OUT/"phase1.json").exists(),"Profile first"
    rows=json.loads((OUT/"phase1.json").read_text())["cases"]
    report=[]
    for row in rows:
        keys=[json.dumps(r["condition"],sort_keys=True) for r in row["renders"]]
        native=[p["native_sha256"] for p in row["pixels"]]
        report.append(dict(id=row["id"],distinct_candidates=row["distinct_candidates"],
            conceptual_aliases_already_avoided=4-row["distinct_candidates"],
            requests=len(keys),unique_exact_render_keys=len(set(keys)),avoidable_duplicate_renders=len(keys)-len(set(keys)),
            native_arrays_identical_after_render=len(native)-len(set(native)),raw_output_bytes=row["raw_output_bytes"],
            renderer_initializations=row["renderer_initializations"],actual_band_renders=row["actual_band_render_calls"],
            minimum_single_pass_calls=row["renders_count"],
            repeated_band_pipeline_evaluations=row["actual_band_render_calls"]-row["renders_count"]))
    save(OUT/"repeated-work.json",dict(cases=report,
        sharing=dict(reference="once per evaluation, already shared",candidates="exact aliases already collapsed",
          engine="safe persistent instance",raw_raster="all canonical keys distinct; do not infer equality from geometry/score",
          integration="identical native arrays exist at origin controls, only known after rendering; no perturbation dropped",
          score="same reference/pixel bytes can share exact scalar; hash overhead must be measured",
          band_pipeline="one full canvas invocation instead of one per strip can avoid repeated loader/pipeline work"),
        dag="image -> preprocessing -> backend -> fit/candidate SVG -> 27 wrappers -> RGB frames -> native integration -> MSE -> paired decision. Immutable renderer engine/config shared across wrapper nodes; reference shared across score nodes. No geometric/phase approximation."))
    print("REPEATED WORK",[(r["id"],r["avoidable_duplicate_renders"],r["repeated_band_pipeline_evaluations"]) for r in report],flush=True)


VARIANTS={
    "persistent":dict(mode="band-file",batch=False,cache=False,fast=False),
    "batch":dict(mode="band-file",batch=True,cache=False,fast=False),
    "single-pass":dict(mode="full-file",batch=False,cache=False,fast=False),
    "pipe":dict(mode="full-pipe",batch=True,cache=False,fast=False),
    "fast":dict(mode="full-pipe",batch=True,cache=False,fast=True),
}


def variant(label):
    assert (OUT/"phase1.json").exists(),"Do not optimize before profiling"
    records=[]; runtime=live.Runtime.configured()
    lookup={(f,r["id"]):r for f,r in cases()}
    # Full conditions on three different choices; large input representative
    # grids first. Full large benchmark and all 86 cases follow final proof.
    for family,name in (("development","drifting-leaf-128"),("gate","thin-neck-192-phase0.5"),
                        ("gate","seam-384-phase0"),("gate","Cubo mágico")):
        row=lookup[family,name];saved=INTEGRATION/"parity"/family/name
        report=json.loads((saved/"production-report.json").read_text())
        sources={n:(saved/f"{n}.svg").read_text() for n in report["fit"]["candidates"]}
        image=preprocess_image(Path(row["directory"])/"prepared.png")
        jobs=[]
        for scale,phase,pad in live.conditions():
            for n,source in sources.items():
                if name=="Cubo mágico" and not (phase==(0.,0.) and pad==1):continue
                jobs.append(dict(id=len(jobs),name=n,source=source,size=image.size,scale=scale,phase=phase,padding=pad))
        directory=OUT/"variants"/label/name;directory.mkdir(parents=True,exist_ok=True)
        checkpoint=directory/"equivalence.json"
        if checkpoint.exists():records.append(json.loads(checkpoint.read_text()));continue
        cursor=0;newframes=[]
        start=time.perf_counter()
        with Monitor() as memory, Session(runtime,directory,hash_pixels=True,**VARIANTS[label]) as session:
            session.submit(jobs)
            def provider(n,source,size,s,phase,pad):
                nonlocal cursor
                if name=="Cubo mágico" and not (phase==(0.,0.) and pad==1):
                    return reference_pixels(row,n,source,size,s,phase,pad),0
                pixels,peak=session.next()
                expected=reference_pixels(row,n,source,size,s,phase,pad)
                np.testing.assert_array_equal(pixels,expected)
                tag=f"{n}-grid-{s}-{phase[0]}-{phase[1]}-{pad}"
                meta=Path(row["directory"])/f"{tag}-render.json"
                if meta.exists():raw_hash=json.loads(meta.read_text())["raw_rgb_sha256"]
                else:
                    with Image.open(Path(row["directory"])/f"{tag}.png") as im:
                        a=np.asarray(im.convert("RGB"));raw_hash=hashlib.sha256(memoryview(a)).hexdigest()
                assert session.records[-1]["raw_sha256"]==raw_hash,(label,name,tag,"raw differs")
                newframes.append(dict(name=n,scale=s,phase=list(phase),padding=pad,raw_exact=True,native_exact=True))
                cursor+=1;return pixels,peak
            actual=live.evaluate(sources,image,runtime,directory,provider)
            for key in ("winner","fallback","realizations","comparisons"):assert actual[key]==report[key],(label,name,key)
        result=dict(id=name,variant=label,seconds=time.perf_counter()-start,
             all_raw_and_integrated_pixels_exact=True,all_scores_rankings_decisions_exact=True,
             actual_fresh_frames=len(newframes),large_input_partial_grids_only=name=="Cubo mágico",
             memory=memory.report(),renderer_startup_seconds=session.startup_seconds,
             renderer_shutdown_seconds=session.shutdown_seconds,renderer_initializations=1,batches=session.batches,
             frames=newframes,renderer_records=session.records,winner=actual["winner"])
        save(checkpoint,result);records.append(result)
        print("EXACT VARIANT",label,name,len(newframes),"frames",round(result["seconds"],3),"seconds",flush=True)
    save(OUT/f"variant-{label}.json",dict(cases=records,all_exact=True,only_infrastructure_changed=True))
    unit=subprocess.run([sys.executable,"-B","-m","unittest","discover","-s","tests","-p","test_oracle*.py"],
                        cwd=ROOT,capture_output=True,text=True)
    save(OUT/f"variant-{label}-tests.json",dict(exit_code=unit.returncode,log=unit.stdout+unit.stderr))
    assert unit.returncode==0,unit.stdout+unit.stderr


def cache():
    assert (OUT/"variant-pipe.json").exists()
    lookup={(f,r["id"]):r for f,r in cases()}
    row=lookup["gate","thin-neck-192-phase0.5"]
    saved=INTEGRATION/"parity"/"gate"/row["id"]
    source=(saved/"normal.svg").read_text()
    jobs=[dict(id=i,name="normal",source=source,size=tuple(row["size"]),scale=8,phase=(.5,.5),padding=1) for i in range(2)]
    result=[]
    for enabled in (False,True):
        d=OUT/"cache"/str(enabled);d.mkdir(parents=True,exist_ok=True)
        start=time.perf_counter()
        with Monitor() as memory,Session(live.Runtime.configured(),d,mode="full-pipe",cache=enabled,hash_pixels=True) as session:
            session.submit(jobs);arrays=[session.next()[0] for _ in jobs]
            np.testing.assert_array_equal(arrays[0],arrays[1])
        result.append(dict(enabled=enabled,seconds=time.perf_counter()-start,actual_render_calls=sum(r["renderCalls"] for r in session.records),
            hits=sum(r["cached"] for r in session.records),hit_rate=sum(r["cached"] for r in session.records)/2,
            peak_retained_cache_bytes=max(r["cacheBytes"] for r in session.records),memory=memory.report(),
            raw_and_native_exact=session.records[0]["raw_sha256"]==session.records[1]["raw_sha256"]))
    save(OUT/"exact-cache.json",dict(repeated_request_experiment=result,
         production_canonical_hit_rate=0,production_renders_avoidable=0,
         decision="Exact cache works for duplicate requests, but approved canonical raster keys are already distinct. Do not retain huge raw cache in production for zero hits.",
         seconds_saved_on_repeated_requests=result[0]["seconds"]-result[1]["seconds"]))
    print("EXACT CACHE",[(r["enabled"],r["actual_render_calls"],r["hits"]) for r in result],flush=True)


def numeric_micro():
    assert (OUT/"phase1.json").exists()
    rng=np.random.default_rng(909)
    a=rng.integers(0,256,(512,1254,8,3),dtype=np.uint8)
    results={}
    baseline=a.sum(axis=2,dtype=np.float64)
    for label in ("float64","uint64","uint16","vector_float64"):
        durations=[]
        for _ in range(5):
            begin=time.perf_counter()
            if label=="vector_float64":
                value=np.zeros((512,1254,3),dtype=np.float64)
                for j in range(8):value+=a[:,:,j,:]
            else:value=a.sum(axis=2,dtype=getattr(np,label)).astype(np.float64,copy=False)
            durations.append(time.perf_counter()-begin)
            np.testing.assert_array_equal(value,baseline)
        results[label]=dict(seconds=durations,mean_seconds=sum(durations)/len(durations),pixels_exact=True)
    save(OUT/"numeric-implementation-micro.json",dict(fixed_seed=909,rows=512,width=1254,scale=8,results=results,
        proof="RGB8 values and frozen scales <=8 give horizontal integer sums <=2040. Original float64 sum and vector additions both represent every partial sum exactly. Fractional corrections/vertical sums/divisions are unchanged.",
        not_a_new_metric_or_precision_or_integration_definition=True))


def promote():
    # Promote implementation only after isolated raw/native/score proofs.
    for label in VARIANTS:
        report=json.loads((OUT/f"variant-{label}.json").read_text())
        assert report["all_exact"]
        assert json.loads((OUT/f"variant-{label}-tests.json").read_text())["exit_code"]==0
    for name in ("transport.py","worker.cjs"):
        source=(Path(__file__).with_name(name)).read_text(encoding="utf-8")
        destination=ROOT/"src/oracle"/name
        if destination.exists():assert destination.read_text(encoding="utf-8")==source;continue
        change="*** Begin Patch\n*** Add File: "+str(destination)+"\n"+"\n".join("+"+s for s in source.splitlines())+"\n*** End Patch"
        subprocess.run([shutil.which("codex"),"--codex-run-as-apply-patch",change],check=True,cwd=ROOT)
    save(OUT/"promotion.json",dict(only_implementation=True,prototype_sources={
        name:live.digest(ROOT/"src/oracle"/name) for name in ("transport.py","worker.cjs")},
        exact_cache_not_enabled_for_zero_canonical_hits=True,no_new_threshold_or_candidate_or_metric=True))
    print("Exact transport promoted; candidate functions untouched",flush=True)


def validate():
    """Fresh optimized production on every applicable 20+66 input and grid."""
    from src.oracle.transport import Session as ProductionSession
    results=[]
    for family,row in cases():
        name=row["id"];directory=OUT/"validation"/family/name
        checkpoint=directory/"equivalence.json"
        if checkpoint.exists():results.append(json.loads(checkpoint.read_text()));continue
        records=[]
        class Observed(ProductionSession):
            def __init__(self,*args,**kwargs):
                kwargs["hash_pixels"]=True
                super().__init__(*args,**kwargs)
            def next(self):
                result=super().next();actual=result[0];job=self.jobs[self.position-1]
                expected=reference_pixels(row,job["name"],job["source"],job["size"],job["scale"],job["phase"],job["padding"])
                np.testing.assert_array_equal(actual,expected)
                assert hashlib.sha256(memoryview(actual)).digest()==hashlib.sha256(memoryview(expected)).digest()
                tag=f"{job['name']}-grid-{job['scale']}-{job['phase'][0]}-{job['phase'][1]}-{job['padding']}"
                meta=Path(row["directory"])/f"{tag}-render.json"
                if meta.exists():expected_raw=json.loads(meta.read_text())["raw_rgb_sha256"]
                else:
                    with Image.open(Path(row["directory"])/f"{tag}.png") as im:
                        raw=np.asarray(im.convert("RGB"));expected_raw=hashlib.sha256(memoryview(raw)).hexdigest()
                assert self.records[-1]["raw_sha256"]==expected_raw,(name,tag,"raw differs")
                records.append(dict(tag=tag,raw_exact=True,native_array_and_bits_exact=True))
                return result
        start=time.perf_counter()
        with patch("src.oracle.transport.Session",Observed):
            text,actual=live.convert(preprocess_image(Path(row["directory"])/"prepared.png"),
                        row["preprocessing"]["filter_speckle"],directory=directory)
        expected=json.loads((INTEGRATION/"parity"/family/name/"production-report.json").read_text())
        for key in ("winner","fallback","status","registered","fit","backend_sha256"):
            assert actual[key]==expected[key],(family,name,key)
        if text is not None:
            for key in ("realizations","comparisons"):assert actual[key]==expected[key],(family,name,key)
            assert text==(INTEGRATION/"parity"/family/name/"selected.svg").read_text()
            for candidate in actual["fit"]["candidates"]:
                assert live.digest(directory/f"{candidate}.svg")==live.digest(INTEGRATION/"parity"/family/name/f"{candidate}.svg")
        result=dict(id=name,family=family,seconds=time.perf_counter()-start,status=actual["status"],
             winner=actual["winner"],fresh_frames=len(records),frames=records,all_candidates_pixels_scores_rankings_paired_abstentions_and_svg_exact=True,
             numeric_max_error=0 if text is not None else None)
        save(checkpoint,result);results.append(result)
        print("FRESH OPTIMIZED PARITY",family,name,len(records),"frames",actual["winner"],flush=True)
    assert len(results)==86
    save(OUT/"validation.json",dict(cases=results,all_86_processed=True,applicable=80,not_applicable=6,
         fresh_renders=sum(r["fresh_frames"] for r in results),zero_difference=True,
         no_frozen_scores_or_decisions_supplied_to_production=True,pixels_fresh_not_replayed=True))


def benchmark_worker(family,name,mode):
    row=next(r for f,r in cases() if (f,r["id"])==(family,name))
    d=OUT/"benchmark"/name/mode;d.mkdir(parents=True,exist_ok=True)
    from src.vectorize import vectorize_image
    nodes=[];old_run=subprocess.run
    def measured(argv,*args,**kwargs):
        if "node" in Path(str(argv[0])).name.lower():nodes.append(str(argv[0]))
        return old_run(argv,*args,**kwargs)
    with Monitor() as memory,patch.object(subprocess,"run",measured):
        started=time.perf_counter()
        if mode=="legacy":
            vectorize_image(Path(row["directory"])/"prepared.png",d/"selected.svg",
                            filter_speckle=row["preprocessing"]["filter_speckle"])
            report={}
        else:
            text,report=live.convert(preprocess_image(Path(row["directory"])/"prepared.png"),
                       row["preprocessing"]["filter_speckle"],directory=d)
            expected=json.loads((INTEGRATION/"parity"/family/name/"production-report.json").read_text())
            for key in ("winner","fallback","realizations","comparisons"):assert report[key]==expected[key],(name,key)
            (d/"selected.svg").write_text(text,encoding="utf-8")
        elapsed=time.perf_counter()-started
    execution=report.get("execution",{})
    result=dict(id=name,mode=mode,seconds=elapsed,memory=memory.report(),
                renders=execution.get("logical_renders",0),rasterizer_calls=execution.get("rasterizer_calls",0),
                node_initializations=len(nodes)+execution.get("renderer_initializations",0),
                execution=execution,complete_fresh_conversion=True,scores_and_decisions_exact=True)
    save(d/"measurement.json",result)
    print("BENCHMARK",name,mode,round(elapsed,3),"seconds",flush=True)


def benchmark():
    import statistics
    rows=[]
    for family,name in SELECTED:
        for mode in ("legacy","optimized"):
            target=OUT/"benchmark"/name/mode/"measurement.json"
            if not target.exists():
                subprocess.run([sys.executable,"-B","-m","tools.oracle_perf.audit","bench-worker",
                                "--family",family,"--case",name,"--mode",mode],check=True,cwd=ROOT)
            rows.append(json.loads(target.read_text()))
    history=json.loads((INTEGRATION/"performance.json").read_text())
    summaries={}
    for label,values in (("legacy",[r for r in rows if r["mode"]=="legacy"]),
                         ("before",[r for r in history["records"] if r["mode"]=="oracle"]),
                         ("optimized",[r for r in rows if r["mode"]=="optimized"])):
        times=[r["seconds"] for r in values]
        summaries[label]=dict(mean_seconds=statistics.mean(times),median_seconds=statistics.median(times),
                min_seconds=min(times),max_seconds=max(times),worst_case=max(values,key=lambda r:r["seconds"])["id"],
                simultaneous_peak_observed_bytes=max((r.get("memory",{}).get("simultaneous_tree_peak_observed_bytes",0) for r in values),default=0) or None,
                node_initializations=sum(r.get("node_initializations",1+27*r.get("candidate_count",0)) for r in values) if label!="legacy" else 0,
                logical_renders=sum(r.get("renders",27*r.get("candidate_count",0)) for r in values))
    summaries["speedup"]=summaries["before"]["mean_seconds"]/summaries["optimized"]["mean_seconds"]
    save(OUT/"benchmark.json",dict(rows=rows,before_rows=history["records"],summary=summaries,
        scope="Exact original five-image sample, one cold subprocess per mode/input, sequential. Conversion-only timer. Historical before had some concurrent validation; phase1 serial profile also supplied.",
        before_simultaneous_memory_note="Historical integration measured component peaks separately; never sum them. Phase1 supplies actual simultaneous observations for unoptimized runs.",
        quality_unchanged=True))
    print("FINAL BENCHMARK",json.dumps(summaries),flush=True)


def lifecycle():
    from src.oracle.transport import Session as ProductionSession
    runtime=live.Runtime.configured();d=OUT/"lifecycle";d.mkdir(parents=True,exist_ok=True)
    manifest=d/"empty.json";save(manifest,dict(jobs=[]))
    old=[];new=[]
    for _ in range(10):
        began=time.perf_counter()
        subprocess.run([runtime.node,str(ROOT/"src/oracle/render.cjs"),str(manifest)],
                       env=runtime.environment(),capture_output=True,check=True)
        old.append(time.perf_counter()-began)
        with ProductionSession(runtime,d,mode="full-pipe",batch=True) as s:pass
        new.append(dict(startup_seconds=s.startup_seconds,shutdown_seconds=s.shutdown_seconds))
    save(d/"measurement.json",dict(repetitions=10,empty_old_process_lifecycle_seconds=old,
        persistent_process_lifecycle=new,mean_old_seconds=sum(old)/len(old),
        mean_new_startup_seconds=sum(x["startup_seconds"] for x in new)/len(new),
        mean_new_shutdown_seconds=sum(x["shutdown_seconds"] for x in new)/len(new),
        note="Empty process measurement isolates lifecycle from rendering; not substituted for actual image timings."))
    print("LIFECYCLE MEASURED",flush=True)


def preservation():
    import ast
    before=json.loads((OUT/"before.json").read_text())
    for name in ("backend","mapped_trace","register","candidates","conditions"):
        old=ast.parse((OUT/"before-src/src/oracle/pipeline.py").read_text())
        new=ast.parse((ROOT/"src/oracle/pipeline.py").read_text())
        get=lambda tree:next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
        assert ast.dump(get(old),include_attributes=False)==ast.dump(get(new),include_attributes=False),name
    status=contract()
    # New outputs for new tests; historical quality gate/candidate are untouched.
    import tools.oracle_integration_audit as original_audit
    test_file=OUT/"final-tests/test-results.json"
    test_file.parent.mkdir(parents=True,exist_ok=True)
    if test_file.exists():
        assert all(r["exit_code"]==0 for r in json.loads(test_file.read_text()).values())
    else:
        with patch.object(original_audit,"OUT",OUT/"final-tests"):original_audit.suites()
    with patch.multiple(original_audit,OUT=OUT/"legacy-regeneration",contract=lambda:status):
        original_audit.baseline()
    save(OUT/"preservation.json",dict(scientific_function_bodies_unchanged=True,candidate_registration_and_fitting_exact=True,
         original_frozen_manifest_exact=True,corpus_preservation=status,default_legacy_regenerated_36_exact=True,
         api_sha256=live.digest(ROOT/"api/app.py")))
    print("PRESERVATION + FULL SUITES + LEGACY36 PASS",flush=True)


def finish():
    validation=json.loads((OUT/"validation.json").read_text())
    benchmark_report=json.loads((OUT/"benchmark.json").read_text())
    preserve=json.loads((OUT/"preservation.json").read_text())
    suites=json.loads((OUT/"final-tests/test-results.json").read_text())
    assert validation["all_86_processed"] and validation["zero_difference"]
    assert validation["fresh_renders"]==5373 and validation["applicable"]==80 and validation["not_applicable"]==6
    assert preserve["default_legacy_regenerated_36_exact"]
    assert suites["python"]["count"]==249 and suites["python"]["skipped"]==0
    assert all(s["exit_code"]==0 for s in suites.values())
    assert benchmark_report["summary"]["optimized"]["logical_renders"]==benchmark_report["summary"]["before"]["logical_renders"]
    phase=json.loads((OUT/"phase1.json").read_text())
    result=dict(decision="B - large exact speedup, still expensive and higher simultaneous RAM",
         quality_candidate_metric_supersampling_phases_integration_policy_paired_selection_and_svg_unchanged=True,
         fresh_all_20_plus_66_equivalence=validation["fresh_renders"],tests=suites,
         benchmark=benchmark_report["summary"],before_simultaneous_rss_observed_bytes=max(r["memory"]["simultaneous_tree_peak_observed_bytes"] for r in phase["cases"]),
         implementation_tradeoff="One complete raw frame in Node increases peak simultaneous working set; Python keeps bands/halo/native. No raw disk frames; same 27 logical observations.",
         exact_cache_canonical_hits=0,cache_enabled_in_production=False,default="legacy",
         oracle_activated_in_api=False,commit_or_push_performed=False,
         sources={str(p.relative_to(ROOT)):live.digest(p) for p in (ROOT/"src/oracle").glob("*.*") if p.is_file()},
         documentation=[str(ROOT/"docs"/n) for n in ("experiments.md","next-steps.md","oracle-architecture.md")],
         no_semantic_speed_optimization_authorized_or_implemented=True)
    save(OUT/"decision.json",result)
    print("DECISION B; 5373 new renders exact; measured speedup and RAM trade-off; legacy/API preserved",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("stage",choices=("profile","worker","snapshot","operations","variant","cache","numeric_micro","promote","validate","benchmark","bench-worker","lifecycle","preservation","finish"))
    p.add_argument("--family");p.add_argument("--case");p.add_argument("--mode");p.add_argument("--variant",choices=tuple(VARIANTS));a=p.parse_args()
    if a.stage=="worker": profile_worker(a.family,a.case)
    elif a.stage=="bench-worker":benchmark_worker(a.family,a.case,a.mode)
    elif a.stage=="variant": variant(a.variant)
    else: globals()[a.stage]()
