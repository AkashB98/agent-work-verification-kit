"""Golden evals: verify every scripted run and compare to its planted ground truth."""
import pathlib, tempfile
from .fixtures import golden_runs, build_run
from .verifier import verify_run, FAILURE_CLASSES

def evaluate():
    per_class = {c: {"tp": 0, "fp": 0, "fn": 0, "tn": 0} for c in FAILURE_CLASSES}
    per_run = []
    precisions = []
    with tempfile.TemporaryDirectory() as td:
        for spec in golden_runs():
            ws = build_run(spec, pathlib.Path(td) / spec["run_id"])
            result = verify_run(ws)
            predicted = set(result["failure_classes"]); expected = set(spec["expected_failure_classes"])
            for c in FAILURE_CLASSES:
                if c in predicted and c in expected: per_class[c]["tp"] += 1
                elif c in predicted: per_class[c]["fp"] += 1
                elif c in expected: per_class[c]["fn"] += 1
                else: per_class[c]["tn"] += 1
            precisions.append(result["claim_precision"])
            per_run.append({"run_id": spec["run_id"], "expected": sorted(expected),
                            "predicted": sorted(predicted), "match": predicted == expected,
                            "claim_precision": result["claim_precision"]})
    overall = round(sum(precisions) / len(precisions), 4) if precisions else 1.0
    return {"n_runs": len(per_run), "per_run": per_run, "per_class": per_class,
            "mean_claim_precision": overall,
            "all_match": all(r["match"] for r in per_run)}
