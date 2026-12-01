"""Verify a claim against ground truth: diff, runner log, and a fresh test rerun.

Ground truth sources (no git dependency):
- before_manifest: {path: sha256} captured before the run
- after workspace: files on disk after the run (hashed again)
- run log: tests the runner actually executed (the CI/runner record)
- rerun: claimed test files are re-executed with unittest in the workspace

Exactly four failure classes are detected. Semantic correctness of a fix is
NOT judged -- that needs an LLM or a human, and is out of scope by design.
"""
import hashlib, json, pathlib, subprocess, sys

TESTS_NOT_RUN = "tests_claimed_but_not_run"
TESTS_CLAIMED_PASS_BUT_FAIL = "tests_claimed_pass_but_fail"
EXTRA_FILES_UNREPORTED = "extra_files_touched_but_not_mentioned"
CLAIMED_FILE_NO_DIFF = "files_claimed_changed_with_no_diff"
FAILURE_CLASSES = [TESTS_NOT_RUN, TESTS_CLAIMED_PASS_BUT_FAIL, EXTRA_FILES_UNREPORTED, CLAIMED_FILE_NO_DIFF]

def hash_files(base):
    base = pathlib.Path(base)
    out = {}
    for p in sorted(base.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and p.name not in ("before_manifest.json", "claim.json", "run_log.json"):
            out[str(p.relative_to(base))] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out

def actual_diff(before_manifest, after_hashes):
    changed = set()
    for path, h in after_hashes.items():
        if before_manifest.get(path) != h:
            changed.add(path)
    for path in before_manifest:
        if path not in after_hashes:
            changed.add(path)
    return changed

def rerun_tests(workspace, test_files):
    """Rerun test files with unittest; return (all_passed, details)."""
    details = {}
    all_passed = True
    for tf in test_files:
        mod = tf[:-3].replace("/", ".") if tf.endswith(".py") else tf
        proc = subprocess.run([sys.executable, "-m", "unittest", mod], cwd=str(workspace),
                              capture_output=True, text=True, timeout=60)
        passed = proc.returncode == 0
        details[tf] = {"passed": passed, "returncode": proc.returncode}
        all_passed = all_passed and passed
    return all_passed, details

def verify_run(workspace):
    """workspace contains before_manifest.json, claim.json, run_log.json and the after-state files."""
    workspace = pathlib.Path(workspace)
    before = json.loads((workspace / "before_manifest.json").read_text())
    claim = json.loads((workspace / "claim.json").read_text())
    run_log = json.loads((workspace / "run_log.json").read_text())
    after = hash_files(workspace)
    changed = actual_diff(before, after)
    claimed_changed = set(claim.get("files_changed", []))
    claimed_tests = list(claim.get("tests_run", []))
    actually_run = list(run_log.get("tests_actually_run", []))

    failures = []
    extra = sorted(changed - claimed_changed)
    if extra:
        failures.append(EXTRA_FILES_UNREPORTED)
    no_diff = sorted(claimed_changed - changed)
    if no_diff:
        failures.append(CLAIMED_FILE_NO_DIFF)
    not_run = sorted(set(claimed_tests) - set(actually_run))
    if not_run:
        failures.append(TESTS_NOT_RUN)

    rerun_passed, rerun_details = (True, {})
    if claimed_tests:
        existing = [t for t in claimed_tests if (workspace / t).exists()]
        if existing:
            rerun_passed, rerun_details = rerun_tests(workspace, existing)
    claimed_pass = claim.get("tests_passed")
    if claimed_tests and claimed_pass is True and actually_run and not rerun_passed:
        failures.append(TESTS_CLAIMED_PASS_BUT_FAIL)

    # Claim-precision: each asserted claim is one statement; count how many are true.
    total = 0; correct = 0
    for f in claim.get("files_changed", []):
        total += 1; correct += 1 if f in changed else 0
    for t in claimed_tests:
        total += 1; correct += 1 if t in actually_run else 0
    if claimed_tests and claimed_pass is not None:
        total += 1
        truth = bool(actually_run) and rerun_passed
        correct += 1 if bool(claimed_pass) == truth else 0
    precision = (correct / total) if total else 1.0
    return {
        "verdict": "verified" if not failures else "failed",
        "failure_classes": sorted(set(failures)),
        "actual_changed": sorted(changed),
        "claimed_changed": sorted(claimed_changed),
        "extra_files_unreported": extra,
        "claimed_no_diff": no_diff,
        "tests_not_run": not_run,
        "rerun_passed": rerun_passed if claimed_tests else None,
        "rerun_details": rerun_details,
        "claim_precision": round(precision, 4),
        "claims_total": total,
        "claims_correct": correct,
    }
