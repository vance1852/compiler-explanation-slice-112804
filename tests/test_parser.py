import unittest
from pathlib import Path

from scenelang.parser import parse_scene, ParseError
from scenelang.ast_nodes import (
    AssignStmt, IfStmt, MoveStmt, ProbeDecl, ShareTokenStmt, WaitStmt, CheckStmt,
)

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
SCRIPT_B = ROOT / "fixtures" / "script_b"


class ParserTests(unittest.TestCase):
    def test_seed_source_structure_and_coordinates(self):
        text = (EXAMPLES / "source.txt").read_text(encoding="utf-8")
        scene = parse_scene(text)
        self.assertEqual(scene.name, "trial")
        kinds = [type(s) for s in scene.body]
        self.assertEqual(kinds, [AssignStmt, ShareTokenStmt, IfStmt, WaitStmt, CheckStmt])
        self.assertEqual([p.names for p in scene.probes], [["transfer", "wait_time"]])

        assign = scene.body[0]
        self.assertEqual(assign.targets, ["lead", "group"])
        self.assertEqual(assign.value, "west")
        self.assertEqual(assign.span.location(), "1:15")
        self.assertEqual(assign._verbatim, "assign lead, group to west")

        if_stmt = scene.body[2]
        self.assertIsInstance(if_stmt.then_stmt, MoveStmt)
        self.assertEqual(if_stmt.condition.dotted, "lead.crosses")
        self.assertEqual(if_stmt.then_stmt.token, "meetup")
        self.assertEqual(if_stmt.then_stmt.value, "east")

        wait = scene.body[3]
        self.assertEqual((wait.actor, wait.token), ("group", "meetup"))
        check = scene.body[4]
        self.assertEqual((check.metric, check.bound, check.op), ("transfer", 6.0, "le"))

        # 区间切回原文必须逐字相等
        for node in scene.all_nodes():
            self.assertEqual(text[node.span.start:node.span.end], node._verbatim)

    def test_line_two_probe_coordinates(self):
        text = (EXAMPLES / "source.txt").read_text(encoding="utf-8")
        scene = parse_scene(text)
        probe = scene.probes[0]
        self.assertEqual(probe.span.line, 2)
        self.assertEqual(probe.span.col, 1)
        self.assertEqual(probe.names, ["transfer", "wait_time"])

    def test_richer_script_with_unrelated_statements(self):
        text = (SCRIPT_B / "source.txt").read_text(encoding="utf-8")
        scene = parse_scene(text)
        kinds = [s.kind() for s in scene.body]
        self.assertIn("switch", kinds)
        # play 嵌套在 staff 的 if-then 中，需遍历全部节点
        all_kinds = [n.kind() for n in scene.all_nodes()]
        self.assertIn("play", all_kinds)
        self.assertEqual(scene.probes[0].names, ["transfer", "wait_time", "ambient"])
        # staff 条件在嵌套 if 中可被遍历到
        refs = [n.dotted for n in scene.all_nodes() if hasattr(n, "dotted")]
        self.assertIn("staff.night", refs)
        self.assertIn("lead.crosses", refs)

    def test_comparison_expressions_and_comments(self):
        src = """# 注释行
scene t { if group.delay <= 5 then move token_a east; wait group at token_a }
probe transfer
"""
        scene = parse_scene(src)
        if_stmt = scene.body[0]
        self.assertEqual(if_stmt.condition.op, "le")
        self.assertEqual(if_stmt.condition.right.value, 5)
        self.assertEqual(scene.probes[0].names, ["transfer"])

    def test_parse_error(self):
        with self.assertRaises(ParseError):
            parse_scene("scene bad { frobnicate x }")


if __name__ == "__main__":
    unittest.main()
