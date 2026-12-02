import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scenelang.package import load_package
from scenelang.analysis import analyze_package

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
SCRIPT_B = ROOT / "fixtures" / "script_b"


def _write_package(dst: Path, source: str, scenario: dict) -> Path:
    dst.mkdir(parents=True, exist_ok=True)
    (dst / "source.txt").write_text(source, encoding="utf-8")
    (dst / "scenario.json").write_text(json.dumps(scenario, ensure_ascii=False), encoding="utf-8")
    manifest = {"sha256": {
        "source.txt": hashlib.sha256(source.encode("utf-8")).hexdigest(),
        "scenario.json": hashlib.sha256((dst / "scenario.json").read_bytes()).hexdigest(),
    }}
    (dst / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return dst


class AuditExamplesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pkg = load_package(EXAMPLES)
        cls.analysis = analyze_package(cls.pkg, ["missed_meetup", "shorter_wait"])

    def test_missed_classified_premise_changed(self):
        a = next(a for a in self.analysis["assessments"] if a["question"] == "missed_meetup")
        self.assertEqual(a["classification"], "premise_changed")
        self.assertEqual(a["old_verdict"]["status"], "confirmed")
        self.assertTrue(a["old_verdict"]["value"])
        self.assertEqual(a["candidate_verdict"]["status"], "refuted")
        self.assertFalse(a["candidate_verdict"]["value"])
        premises = {c["premise"] for c in a["premise_changes"]}
        self.assertIn("shared_rewrite_order", premises)
        self.assertIn("wait_bound_place", premises)

    def test_shorter_wait_reproduces_with_two_minute_delta(self):
        a = next(a for a in self.analysis["assessments"] if a["question"] == "shorter_wait")
        self.assertEqual(a["classification"], "reproduced")
        m = a["verdict"]["metrics"]
        self.assertEqual(m["transfer_old"], 4)
        self.assertEqual(m["transfer_candidate"], 2)
        self.assertEqual(m["delta_minutes"], 2)
        self.assertTrue(a["verdict"]["value"])

    def test_prior_re1_verified_on_orig(self):
        review = self.analysis["prior_review"]
        self.assertEqual(len(review), 1)
        self.assertEqual(review[0]["ref"], "RE1")
        self.assertTrue(review[0]["verified"])

    def test_old_counterexample_cannot_block_revision(self):
        bd = self.analysis["blocking_decision"]
        self.assertEqual(bd["decision"],
                         "old_counterexample_cannot_block_with_boundary")
        item = bd["items"][0]
        self.assertEqual(item["prior_ref"], "RE1")
        self.assertFalse(item["chain_on_candidate"]["replayable"])
        approvals = {(s["target"], s["decision"]) for s in bd["separate_approvals"]}
        self.assertIn(("shorter_wait", "approve_separately"), approvals)
        self.assertNotIn(("missed_meetup", "do_not_approve"), approvals)

    def test_residual_uncertainty_keeps_both_worlds(self):
        residual = self.analysis["residual_uncertainty"]
        self.assertEqual({(u["world_id"], u["missed_meetup_value"]) for u in residual},
                         {("w_wait_move", False), ("w_move_wait", True)})
        # 每个残留世界都带顺序前置
        self.assertTrue(all(u["preconditions"] for u in residual))

    def test_replay_boundary_identifies_bytes_and_runs(self):
        b = self.analysis["blocking_decision"]["replay_boundary"]
        self.assertEqual(b["source_sha256"], self.pkg.source_sha256)
        self.assertEqual(b["scenario_sha256"], self.pkg.scenario_sha256)
        self.assertEqual(b["comparison_old"], "orig")
        self.assertEqual(b["comparison_candidate"], "v2")
        self.assertIn("unknown", b["replay_runs"])


class AuditScriptBTests(unittest.TestCase):
    def test_unchanged_premise_upholds_block_and_separate_approval(self):
        pkg = load_package(SCRIPT_B)
        analysis = analyze_package(pkg, ["missed_meetup", "shorter_wait"])
        missed = next(a for a in analysis["assessments"] if a["question"] == "missed_meetup")
        self.assertEqual(missed["classification"], "reproduced")
        self.assertTrue(missed["candidate_verdict"]["value"])
        shorter = next(a for a in analysis["assessments"] if a["question"] == "shorter_wait")
        self.assertEqual(shorter["verdict"]["metrics"]["delta_minutes"], 1)
        bd = analysis["blocking_decision"]
        self.assertEqual(bd["decision"], "block_formal_trial")
        self.assertTrue(bd["items"][0]["chain_on_candidate"]["replayable"])
        decisions = {(s["target"], s["decision"]) for s in bd["separate_approvals"]}
        self.assertIn(("missed_meetup", "do_not_approve"), decisions)
        self.assertIn(("shorter_wait", "approve_separately"), decisions)
        # RE2 先在其原始运行上核实
        self.assertTrue(analysis["prior_review"][0]["verified"])


class UncertainCandidateBlockingTests(unittest.TestCase):
    def test_unknown_candidate_order_holds_decision(self):
        source = ("scene t { assign lead, group to west; share token meetup; "
                  "if lead.crosses then move meetup east; wait group at meetup; "
                  "check transfer within 6 }\nprobe transfer, wait_time\n")
        scenario = {
            "runs": [
                {"id": "old_bad", "lead": {"crosses": True}, "group": {"delay": 4},
                 "times": [["move", 2], ["wait", 4]], "meetup": "east"},
                {"id": "cand_unknown", "lead": {"crosses": True}, "group": {"delay": 4},
                 "times": [["wait", 2], ["move", 2]], "time_order": "unknown"},
            ],
            "models": {"id": "m", "valid_vars": ["crosses", "delay"], "max_delay": 5,
                       "checks": [{"var": "lead.crosses", "type": "bool"},
                                  {"var": "group.delay", "type": "int"}]},
            "comparison": {"old": "old_bad", "candidate": "cand_unknown",
                          "questions": ["missed_meetup"]},
            "prior": [{"ref": "RE3", "run": "old_bad", "scope": ["missed_meetup"]}],
        }
        with tempfile.TemporaryDirectory() as td:
            pkg = load_package(_write_package(Path(td) / "p", source, scenario))
            analysis = analyze_package(pkg, ["missed_meetup"])
            bd = analysis["blocking_decision"]
            self.assertEqual(bd["decision"],
                             "indeterminate_needs_ordering_evidence")
            item = bd["items"][0]
            self.assertEqual(item["chain_on_candidate"]["replayable"], "uncertain")
            # 候选的两个世界都保留
            cand = next(a for a in analysis["assessments"]
                        if a["question"] == "missed_meetup")
            self.assertEqual(cand["classification"], "indeterminate_order")
            self.assertEqual(len(cand["candidate_signatures"]), 2)


if __name__ == "__main__":
    unittest.main()
