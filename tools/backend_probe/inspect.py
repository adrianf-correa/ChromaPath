"""Small command-line runner for the isolated, instrumented Rust binary."""
import argparse
import json
import os
from pathlib import Path
import subprocess


def probe(node, wasm, rgba, size, speckle, output, patch="", watch=None, trace_mode=None, context=False,
          contour_guard=False,
          curve_anchor=False,
          skip_source=None, bypass_veto_sources=(), pin_contact=None, reassign_contact=None,
          trace_source=None, color_ratio=None, fit_trace=False, fit_variant=None,
          fit_representation=None, splice_mode=None):
    def wasi_path(path):
        # Node reads the wasm on the host; file arguments belong to the single
        # WASI preopen. Also accept absolute paths inside this repository.
        return Path(path).resolve().relative_to(Path.cwd().resolve()).as_posix()

    env = {k: v for k, v in os.environ.items() if not k.startswith("CHROMAPATH_")}
    if patch:
        env["CHROMAPATH_PATCH"] = patch
    if fit_trace:
        if watch is None:
            raise ValueError("Fit tracing requires a log destination (watch)")
        env["CHROMAPATH_FIT_TRACE"] = "1"
    if fit_variant is not None:
        if fit_variant not in ("support-back", "support-join", "junction-back", "curvature-back"):
            raise ValueError("Unknown isolated fit candidate")
        env["CHROMAPATH_FIT_VARIANT"] = fit_variant
    if fit_representation is not None:
        directions = ("forward", "reverse")
        positions = ("zero", "one", "quarter", "half", "last")
        fields = fit_representation.split(":")
        if len(fields) != 2 or fields[0] not in directions or fields[1] not in positions:
            raise ValueError("Unknown isolated fit representation")
        env["CHROMAPATH_FIT_REPRESENTATION"] = fit_representation
    if splice_mode is not None:
        if splice_mode not in ("lex", "max-turn"):
            raise ValueError("Unknown isolated splice mode")
        env["CHROMAPATH_SPLICE_MODE"] = splice_mode
    if trace_mode is not None:
        if trace_mode not in ("pixel", "staircase", "polygon", "smooth"):
            raise ValueError("Unknown diagnostic contour stage")
        env["CHROMAPATH_TRACE_MODE"] = trace_mode
    if contour_guard:
        if contour_guard not in ("broad", "run", "hole-run", "hole-run-relative"):
            raise ValueError("Unknown diagnostic contour guard")
        env["CHROMAPATH_CONTOUR_GUARD"] = contour_guard
    if curve_anchor:
        env["CHROMAPATH_CURVE_ANCHOR"] = "1"
    if watch is not None:
        env.update(CHROMAPATH_PROBE_LOG="1", CHROMAPATH_WATCH=str(watch))
    if context:
        if watch is None:
            raise ValueError("Context tracing requires an explicit watched pixel")
        env["CHROMAPATH_CONTEXT"] = "1"
    if trace_source is not None:
        if not context or type(trace_source) is not int or trace_source < 1:
            raise ValueError("Source tracing requires context and a positive diagnostic ID")
        env["CHROMAPATH_TRACE_SOURCE"] = str(trace_source)
    if color_ratio is not None:
        if patch != "local-guard-contact-tip-color" or color_ratio <= 1:
            raise ValueError("Color ratio is only valid for the isolated color hypothesis")
        env["CHROMAPATH_COLOR_RATIO"] = str(color_ratio)
    if skip_source is not None:
        if not context or not patch.startswith("local-") or skip_source < 1:
            raise ValueError("Single-source ablation requires local experiment context and a positive ID")
        env["CHROMAPATH_SKIP_SOURCE"] = str(skip_source)
    if bypass_veto_sources:
        if (not context or patch != "local-guard-ribbon" or skip_source is not None
                or any(type(i) is not int or i < 1 for i in bypass_veto_sources)):
            raise ValueError("Veto ablation requires ribbon context, positive IDs and no skip-source")
        env["CHROMAPATH_BYPASS_VETO_SOURCES"] = ",".join(map(str, sorted(set(bypass_veto_sources))))
    if pin_contact is not None:
        if (not context or patch not in ("local-guard-support", "local-guard-union")
                or skip_source is not None or bypass_veto_sources or len(pin_contact) != 3
                or any(type(i) is not int or i < 0 for i in pin_contact)
                or pin_contact[0] == 0 or pin_contact[2] == 0):
            raise ValueError("Contact ablation requires support/union context, source/pixel/target IDs and no other intervention")
        env["CHROMAPATH_PIN_CONTACT"] = ",".join(map(str,pin_contact))
    if reassign_contact is not None:
        if (not context or patch not in ("local-guard-contact", "local-guard-contact-tip",
                                         "local-guard-contact-tip-color") or skip_source is not None
                or bypass_veto_sources or pin_contact is not None or len(reassign_contact) != 3
                or any(type(i) is not int or i < 0 for i in reassign_contact)
                or reassign_contact[0] == 0 or reassign_contact[2] == 0
                or reassign_contact[1] >= size[0] * size[1]):
            raise ValueError("Contact reassignment requires contact context, valid source/pixel/target and no other intervention")
        env["CHROMAPATH_REASSIGN_CONTACT"] = ",".join(map(str, reassign_contact))
    result = subprocess.run([
        node, "--disable-warning=ExperimentalWarning",
        str(Path(__file__).with_name("run.cjs")), str(wasm), wasi_path(rgba),
        str(size[0]), str(size[1]), str(speckle), wasi_path(output.with_suffix(".svg")),
        wasi_path(output.with_suffix(".rgba")),
    ], env=env, capture_output=True, text=True, check=True)
    if watch is not None:
        output.with_suffix(".jsonl").write_text(result.stderr, encoding="utf-8")
    return output.with_suffix(".svg").read_text(encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", required=True)
    parser.add_argument("--wasm", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--size", type=int, nargs=2, required=True)
    parser.add_argument("--speckle", type=int, default=4)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--patch", default="")
    parser.add_argument("--watch", type=int)
    parser.add_argument("--context", action="store_true")
    parser.add_argument("--skip-source", type=int)
    parser.add_argument("--bypass-veto-sources", type=int, nargs="+", default=[])
    parser.add_argument("--pin-contact", type=int, nargs=3, metavar=("SOURCE","PIXEL","TARGET"))
    parser.add_argument("--reassign-contact", type=int, nargs=3, metavar=("SOURCE", "PIXEL", "TARGET"))
    args = parser.parse_args()
    probe(args.node, args.wasm, args.input, args.size, args.speckle,
          args.output, args.patch, args.watch, context=args.context, skip_source=args.skip_source,
          bypass_veto_sources=args.bypass_veto_sources, pin_contact=args.pin_contact,
          reassign_contact=args.reassign_contact)
    if args.watch is not None:
        for line in args.output.with_suffix(".jsonl").read_text().splitlines():
            event = json.loads(line)
            if event.get("watch_from") or event.get("event") == "output":
                print(json.dumps(event))


if __name__ == "__main__":
    main()
