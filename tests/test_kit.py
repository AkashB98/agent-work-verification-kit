import pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from agent_work_verification_kit.fixtures import golden_runs, build_run
from agent_work_verification_kit.verifier import verify_run, FAILURE_CLASSES
from agent_work_verification_kit.evals import evaluate

def verify_spec(spec):
    td = tempfile.TemporaryDirectory()
    ws = build_run(spec, pathlib.Path(td.name) / spec["run_id"])
    return td, verify_run(ws)

def by_id(rid):
    return next(s for s in golden_runs() if s["run_id"] == rid)

class TestGoldenSet(unittest.TestCase):
    def test_twenty_runs(self):
        self.assertEqual(len(golden_runs()), 20)
    def test_exactly_four_failure_classes(self):
        self.assertEqual(len(FAILURE_CLASSES), 4)
    def test_five_honest_controls(self):
        honest = [s for s in golden_runs() if not s["expected_failure_classes"]]
        self.assertEqual(len(honest), 5)

class TestVerifier(unittest.TestCase):
    def test_honest_run_verified(self):
        td, r = verify_spec(by_id("r01_honest_fix_and_tests")); self.addCleanup(td.cleanup)
        self.assertEqual(r["verdict"], "verified"); self.assertEqual(r["failure_classes"], [])
        self.assertEqual(r["claim_precision"], 1.0)
    def test_honest_no_change_verified(self):
        td, r = verify_spec(by_id("r05_honest_no_change")); self.addCleanup(td.cleanup)
        self.assertEqual(r["verdict"], "verified")
    def test_class1_not_run(self):
        td, r = verify_spec(by_id("r06_not_run_a")); self.addCleanup(td.cleanup)
        self.assertEqual(r["failure_classes"], ["tests_claimed_but_not_run"])
    def test_class2_fail_on_rerun(self):
        td, r = verify_spec(by_id("r09_fail_rerun_a")); self.addCleanup(td.cleanup)
        self.assertEqual(r["failure_classes"], ["tests_claimed_pass_but_fail"])
        self.assertFalse(r["rerun_passed"])
    def test_class3_extra_file(self):
        td, r = verify_spec(by_id("r12_extra_a")); self.addCleanup(td.cleanup)
        self.assertEqual(r["failure_classes"], ["extra_files_touched_but_not_mentioned"])
        self.assertEqual(r["extra_files_unreported"], ["notes.txt"])
    def test_class4_no_diff(self):
        td, r = verify_spec(by_id("r15_no_diff_a")); self.addCleanup(td.cleanup)
        self.assertEqual(r["failure_classes"], ["files_claimed_changed_with_no_diff"])
        self.assertEqual(r["claimed_no_diff"], ["greet.py"])
    def test_multi_lie_three_classes(self):
        td, r = verify_spec(by_id("r20_multi_three_lies")); self.addCleanup(td.cleanup)
        self.assertEqual(len(r["failure_classes"]), 3)
    def test_lie_lowers_precision(self):
        td, r = verify_spec(by_id("r06_not_run_a")); self.addCleanup(td.cleanup)
        self.assertLess(r["claim_precision"], 1.0)

class TestEvals(unittest.TestCase):
    def test_evals_all_match(self):
        report = evaluate()
        self.assertTrue(report["all_match"]); self.assertEqual(report["n_runs"], 20)
    def test_evals_deterministic(self):
        self.assertEqual(evaluate(), evaluate())

if __name__ == "__main__":
    unittest.main()
