# agent-work-verification-kit

**A coding agent finishes a task and claims what it did. This kit checks each claim against ground truth — the actual diff, the runner log, and a fresh test rerun — and classifies exactly how a claim fails. Pure Python stdlib, no git dependency, offline.**

Three launches on Product Hunt on 2026-11-27 (Ottante, Contral, NEXUS) were all, in different ways, about checking AI agents' work. That is the question FDE customers actually ask in a POC: *did the agent really do what it says it did?* This kit is a small, deterministic answer for code changes: not "trust the summary," but "recompute the diff, rerun the tests, compare."

## What it proves

- **Claim verification, not vibes:** every field of an agent's final claim (`files_changed`, `tests_run`, `tests_passed`) is checked against an independent ground-truth source.
- **A failure taxonomy, not a pass/fail blob:** a wrong claim fails in one of exactly four named ways (below), so a reviewer knows whether the agent skipped work, misreported results, hid a change, or invented one.
- **A headline metric with a golden set:** claim-precision per run, measured over 20 scripted runs with known planted lies — including honest controls, so a verifier that flags everything scores badly too.

## The four failure classes

| # | Failure class | Detected by |
|---|---|---|
| 1 | `tests_claimed_but_not_run` — tests claimed but not run | Claimed `tests_run` entries missing from the runner log |
| 2 | `tests_claimed_pass_but_fail` — tests claimed to pass that FAIL on rerun | Rerunning the claimed test files with `unittest`; the claim says passed, the rerun fails |
| 3 | `extra_files_touched_but_not_mentioned` — extra files touched but not mentioned in the claim | After-state hashes differ from the before manifest for files absent from `files_changed` |
| 4 | `files_claimed_changed_with_no_diff` — files claimed as changed with no actual diff | A claimed file's before/after hashes are identical (or it does not exist) |

There is deliberately **no fifth class for "the fix is semantically wrong."** Judging whether a change is *correct*, rather than whether it *happened and its tests pass*, needs an LLM or a human reviewer — that is out of scope for this kit, by design.

## How it works

1. **Before state:** the fixture workspace's files are hashed (SHA-256) into `before_manifest.json`. No git is involved.
2. **Scripted agent run:** a change script actually writes the after-state files in a temp dir; a run log records which tests were actually executed (or skipped); a `claim.json` states `files_changed`, `tests_run`, and `tests_passed`.
3. **Verification** (`verifier.py`): recompute after-state hashes → the actual diff; read the runner log → which tests really ran; rerun the claimed test files with `unittest` in the workspace → actual pass/fail; compare claim vs truth field by field.
4. **Claim-precision:** each asserted claim is one statement (each `files_changed` entry, each `tests_run` entry, and the `tests_passed` assertion). Precision = true statements / all statements. Note: an unreported extra file (class 3) is an *omission*, not a false assertion — it fails the run's verdict without lowering its assertion precision, which is why those runs can show precision 1.0 and still fail.
5. **Golden evals** (`evals.py` / `run_evals.py`): 20 scripted runs — 5 honest controls, 3 runs per single failure class (12), and 3 multi-lie runs — each with its planted failure classes known in advance.

## Results (real numbers from `python3 run_evals.py`)

20 runs, all 20 predicted failure-class sets exactly matching the planted ground truth. **Mean claim-precision across the golden set: 0.7167** (honest controls: 1.0; single- and multi-lie runs range from 0.25 to 0.75, except class-3 omission runs at 1.0 assertion precision with a failed verdict, per the definition above).

| Failure class | TP | FP | FN | TN |
|---|---|---|---|---|
| tests claimed but not run | 5 | 0 | 0 | 15 |
| tests claimed pass but fail | 4 | 0 | 0 | 16 |
| extra files touched but not mentioned | 5 | 0 | 0 | 15 |
| files claimed changed with no diff | 5 | 0 | 0 | 15 |

## Boundary: how this differs from sibling kits

- **`computer-use-trajectory-audit-kit` audits the agent's ACTION TRAJECTORY during the run; this kit audits the FINAL CLAIM against repo state afterwards.** Different evidence, different question: trajectory audit asks "did the behaviour stay in scope while it happened?"; this kit asks "is what the agent *said* it did actually true of the repo now?"
- **`audit-verifier-kit`** verifies research findings against their cited evidence. This kit verifies **code-change claims against a diff, a runner log, and a test rerun** — software state, not citations.

## POC framing

In a customer POC, an FDE would wire this verifier behind the customer's coding agent: snapshot hashes before each run, capture the runner log, collect the agent's structured claim, and gate the PR (or the human review queue) on the verdict — runs that fail class 1 or 2 never reach a reviewer as "tested," and class 3/4 failures show exactly which file to go and look at.

## Honest limits

- **No semantic correctness judging:** a change can pass every check here and still be the wrong fix. That judgement needs an LLM or a human — out of scope, stated plainly.
- **The runner log is trusted ground truth for "was it run":** if a runner lies in its own log, class 1 cannot catch it from the log alone. A production version would take the log from CI infrastructure the agent cannot write to.
- **Synthetic, planted, small:** 20 scripted runs over a toy two-module workspace. Perfect per-class scores validate the comparison logic and the honest controls; they say nothing about messy real repos, flaky tests, or non-`unittest` suites.
- **Rerun determinism is assumed:** a genuinely flaky test can look like class 2. Real deployments should rerun more than once before accusing an agent of misreporting.
- No network, no LLM calls, no git, no real agent is run or observed.

## Run it

```bash
python3 demo.py            # build + verify all 20 golden runs, one line each
python3 run_evals.py       # writes eval_report.json, prints per-class TP/FP/FN/TN + mean claim-precision
python3 -m unittest discover -s tests -v   # 13 tests, stdlib unittest
python3 -m agent_work_verification_kit.cli check <run-workspace>   # verify one run (before_manifest.json + claim.json + run_log.json + files)
```

No dependencies beyond Python 3.10+ standard library. All fixtures are synthetic; plug in your own runs by supplying the same four inputs (before manifest, after-state files, runner log, claim).

## Layout

```
agent_work_verification_kit/  verifier, fixtures (20 scripted runs), evals, cli
tests/test_kit.py             unittest suite (13 tests)
demo.py  run_evals.py         demo + eval entry points
eval_report.json              generated by run_evals.py (git-ignored)
```

## License

MIT — see `LICENSE`.
