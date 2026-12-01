"""CLI: demo (verify the golden set) and check (verify one run workspace)."""
import argparse, json, pathlib, sys, tempfile
from .fixtures import golden_runs, build_run
from .verifier import verify_run
from .evals import evaluate

def main(argv=None):
    ap = argparse.ArgumentParser(prog="agent-work-verification-kit")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo")
    sub.add_parser("evals")
    c = sub.add_parser("check"); c.add_argument("workspace")
    args = ap.parse_args(argv)
    if args.cmd == "demo":
        with tempfile.TemporaryDirectory() as td:
            for spec in golden_runs():
                ws = build_run(spec, pathlib.Path(td) / spec["run_id"])
                r = verify_run(ws)
                print(f"{spec['run_id']}: verdict={r['verdict']} failures={r['failure_classes']} claim_precision={r['claim_precision']}")
        return 0
    if args.cmd == "evals":
        print(json.dumps(evaluate(), indent=2)); return 0
    if args.cmd == "check":
        print(json.dumps(verify_run(args.workspace), indent=2)); return 0
    return 2
if __name__ == "__main__":
    raise SystemExit(main())
