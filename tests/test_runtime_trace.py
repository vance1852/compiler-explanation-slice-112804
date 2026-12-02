import unittest
from pathlib import Path

from scenelang.package import load_package
from scenelang.runtime import replay_package, Engine
from scenelang.gateway import ObservationGateway

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
SCRIPT_B = ROOT / "fixtures" / "script_b"


class ReplayTraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pkg = load_package(EXAMPLES)
        cls.results = replay_package(cls.pkg)

    def test_orig_causal_chain_and_receipt(self):
        rr = self.results["orig"]
        self.assertEqual(rr.ordering.status, "confirmed")
        trace = rr.primary_trace().to_dict()
        kinds = [e["kind"] for e in trace["events"]]
        self.assertEqual(kinds[:2], ["setup_assign", "share_token"])
        # 实际路径：条件求值 → 分支 → move 改写 → wait 绑定 → check
        self.assertLess(kinds.index("condition_eval"), kinds.index("action_move"))
        self.assertLess(kinds.index("action_move"), kinds.index("wait_bind"))
        move = next(e for e in trace["events"] if e["kind"] == "action_move")
        self.assertEqual(move["detail"]["before"], "west")
        self.assertEqual(move["detail"]["after"], "east")
        self.assertEqual(move["detail"]["actor"], "lead")
        wait = next(e for e in trace["events"] if e["kind"] == "wait_bind")
        self.assertEqual(wait["detail"]["bound_place"], "east")
        self.assertEqual(wait["detail"]["read_version_writer"], "lead")
        # 分支选择被记录
        self.assertEqual(len(trace["branch_decisions"]), 1)
        bd = trace["branch_decisions"][0]
        self.assertEqual(bd["value"], True)
        self.assertTrue(bd["taken"])
        self.assertEqual(bd["refs"][0]["origin"], "/runs/0/lead/crosses")
        # 探针与计时约束
        self.assertEqual(trace["probes"], {"transfer": 4, "wait_time": 4})
        self.assertTrue(trace["checks"][0]["passed"])
        # 设备回执交叉核对一致
        self.assertTrue(all(r["match"] for r in trace["receipt_corroboration"]))

    def test_v2_order_flipped_and_wait_reads_initial(self):
        trace = self.results["v2"].primary_trace().to_dict()
        kinds = [e["kind"] for e in trace["events"]]
        self.assertLess(kinds.index("wait_bind"), kinds.index("action_move"))
        wait = next(e for e in trace["events"] if e["kind"] == "wait_bind")
        self.assertEqual(wait["detail"]["bound_place"], "west")
        self.assertEqual(wait["detail"]["read_version"], 0)
        move = next(e for e in trace["events"] if e["kind"] == "action_move")
        self.assertEqual(move["detail"]["at_time"], 2)
        self.assertEqual(trace["probes"]["transfer"], 2)
        self.assertTrue(trace["receipt_corroboration"][0]["match"])

    def test_unknown_order_keeps_both_worlds_with_preconditions(self):
        rr = self.results["unknown"]
        self.assertEqual(rr.ordering.status, "unknown")
        self.assertEqual({w.world_id for w in rr.ordering.worlds},
                         {"w_wait_move", "w_move_wait"})
        self.assertEqual(len(rr.traces), 2)
        by_world = {t.world_id: t.to_dict() for t in rr.traces}
        wait_first = next(e for e in by_world["w_wait_move"]["events"]
                          if e["kind"] == "wait_bind")
        move_first = next(e for e in by_world["w_move_wait"]["events"]
                          if e["kind"] == "wait_bind")
        self.assertEqual(wait_first["detail"]["bound_place"], "west")
        self.assertEqual(move_first["detail"]["bound_place"], "east")
        # 每个世界都带有足以造成差异的平局裁决前置
        for w in rr.ordering.worlds:
            self.assertTrue(w.preconditions)
            self.assertIn("relation", w.preconditions[0])
        # 观测网关确实记录了访问，且没有访问无关 ops
        for t in rr.traces:
            channels = {o["channel"] for o in t.observations}
            self.assertIn("timeline", channels)
            self.assertNotIn("ops_raw", channels)
            logged_targets = [o["target"] for o in t.observations]
            self.assertFalse(any("irrelevant" in str(x) for x in logged_targets))

    def test_gateway_rejects_undeclared_probe(self):
        run = self.pkg.run("orig")
        gw = ObservationGateway(self.pkg, run, ["transfer"])
        with self.assertRaises(PermissionError):
            gw.probe("wait_time", timeline=[])

    def test_unrelated_ops_not_on_replay_path(self):
        # 原始 ops 流包含 irrelevant-light；重放 trace 中不得出现该操作
        trace = self.results["orig"].primary_trace().to_dict()
        blob = repr(trace)
        self.assertNotIn("irrelevant-light", blob)

    def test_script_b_blocking_premise_unchanged(self):
        pkg_b = load_package(SCRIPT_B)
        res_b = replay_package(pkg_b)
        for rid in ("b_old", "b_rev"):
            t = res_b[rid].primary_trace().to_dict()
            wait = next(e for e in t["events"] if e["kind"] == "wait_bind")
            self.assertEqual(wait["detail"]["bound_place"], "east")
            self.assertTrue(any(e["kind"] == "action_move" and e["seq"] < wait["seq"]
                               for e in t["events"]))
        # 丰富脚本中的无关语句（switch/play/audio）不在目标路径上
        t = res_b["b_old"].primary_trace().to_dict()
        kinds = [e["kind"] for e in t["events"]]
        self.assertNotIn("device_action", kinds)  # switch/play 被时间线驱动才会出现；times 无此 op


if __name__ == "__main__":
    unittest.main()
