"""Export selected historical references, never rerun a gate or benchmark."""
import hashlib
import json
from pathlib import Path
import shutil
from PIL import Image
from src.preprocess import preprocess_and_vectorize
from tools.oracle_integration_audit import cases


ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"outputs/backend-investigation/linux-pilot-preflight/references"
BASE=ROOT/"outputs/backend-investigation/oracle-production-integration/parity"


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare():
    OUT.mkdir(parents=True,exist_ok=True)
    image=OUT/"legacy-simple.png"
    Image.new("RGB",(64,48),"#32bdca").save(image)
    svg=OUT/"legacy-simple.svg"
    preprocess_and_vectorize(image,svg)
    entries=[dict(id="legacy-simple",stage="full_preprocess_and_vectorize",
        input=image.name,input_sha256=sha(image),svg=svg.name,svg_sha256=sha(svg),
        linux_status="not_executed")]
    selected=(("frozen-simple","gate","thin-neck-192-phase0.5"),
              ("frozen-medium","development","openmoji-parrot"),
              ("frozen-heavy","gate","Cubo mágico"))
    all_cases=list(cases())
    for name,family,case_id in selected:
        row=next(row for f,row in all_cases if f==family and row["id"]==case_id)
        source=Path(row["directory"])/"prepared.png"
        shutil.copyfile(source,OUT/(name+".png"))
        reference=BASE/family/case_id
        shutil.copyfile(reference/"selected.svg",OUT/(name+".svg"))
        report=json.loads((reference/"production-report.json").read_text(encoding="utf-8"))
        expected={key:report[key] for key in
            ("winner","fallback","status","fit","registered","realizations","comparisons")}
        (OUT/(name+"-decisions.json")).write_text(json.dumps(expected,indent=2))
        entries.append(dict(id=name,stage="prepared_image_to_oracle_core_NOT_second_preprocessing",
            input=name+".png",input_sha256=sha(OUT/(name+".png")),
            svg=name+".svg",svg_sha256=sha(OUT/(name+".svg")),
            decisions=name+"-decisions.json",linux_status="not_executed",
            existing_windows_reference_reused=True))
    entries.append(dict(id="intentional-failure",stage="worker_failure_injection",
        expected_status="failed",partial_publication=False,linux_status="not_executed",
        test="WorkerTests.test_nonzero_child_after_partial_svg_never_publishes"))
    manifest=dict(cases=entries,linux_execution=False,oracle_approved=False,
        no_new_oracle_scores_or_fits=True,
        core_stage_and_full_http_stage_must_not_be_conflated=True)
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2))
    print(json.dumps(manifest),flush=True)


if __name__=="__main__":prepare()
