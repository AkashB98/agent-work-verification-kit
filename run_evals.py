#!/usr/bin/env python3
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from agent_work_verification_kit.evals import evaluate
def main():
    root = pathlib.Path(__file__).parent
    report = evaluate()
    (root / "eval_report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({"n_runs": report["n_runs"], "all_match": report["all_match"],
                      "mean_claim_precision": report["mean_claim_precision"],
                      "per_class": report["per_class"]}, indent=2))
    return 0 if report["all_match"] else 1
if __name__ == "__main__":
    raise SystemExit(main())
