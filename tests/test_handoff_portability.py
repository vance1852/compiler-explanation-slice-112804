import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scenelang.package import load_package
from scenelang.slicer import build_slice
from scenelang.handoff import build_handoff, review_handoff
from scenelang.parser import parse_scene

EXAMPLES = ROOT / "examples"
SCRIPT_B = ROOT / "fixtures" / "script_b"


def run_isolated(script: Path, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [sys.executable, "-I", str(script), *args],
        cwd=str(cwd) if cwd else str(script.parent),
        capture_output=True, text=True, env=env, timeout=180,
    )


class SliceTests(unittest.TestCase):
    def test_examples_cone_keeps_full_core_and_prunes_raw_ops(self):
        pkg = load_package(EXAMPLES)
        sl = build_slice(pkg, ["missed_meetup", "shorter_wait"])
        self.assertEqual(set(sl.retained_body_ids), {"n1", "n2", "n5", "n6", "n7"})
        self.assertEqual(sl.retained_probe_names, ["transfer", "wait_time"])
        # 嵌套在 if 中的 move 及其条件在编译计划里
        kinds = [s["kind"] for s in sl.plan["statements"]]
        self.assertIn("if", kinds)
        if_node = next(s for s in sl.plan["statements"] if s["kind"] == "if")
        self.assertEqual(if_node["then"]["kind"], "move")
        self.assertEqual(if_node["condition"]["ref"], "lead.crosses")
        # 无关原始操作被记录为裁剪项
        pruned_fields = json.dumps(sl.pruned_fields, ensure_ascii=False)
        self.assertIn("ops", pruned_fields)
        self.assertIn("irrelevant-light", pruned_fields)
        # 缩减场景本身可被同一解析器编译，且保留语句逐字
        reduced = parse_scene(sl.reduced_scene_text, source_name="reduced.scene")
        self.assertEqual(reduced.name, "trial")
        self.assertEqual([p.names for p in reduced.probes], [["transfer", "wait_time"]])

    def test_script_b_prunes_unrelated_script_content(self):
        pkg = load_package(SCRIPT_B)
        sl = build_slice(pkg, ["missed_meetup", "shorter_wait"])
        retained_kinds = [s.kind() for s in pkg.scene.body
                          if s.id in sl.retained_body_ids]
        self.assertEqual(retained_kinds, ["assign", "share_token", "if", "wait", "check"])
        pruned_kinds = {p["kind"] for p in sl.pruned_nodes}
        self.assertEqual(pruned_kinds, {"assign", "share_token", "switch", "if"})
        self.assertNotIn("ambient", sl.retained_probe_names)
        reduced = parse_scene(sl.reduced_scene_text)
        reduced_text = sl.reduced_scene_text
        self.assertNotIn("switch", reduced_text)
        self.assertNotIn("announcement", reduced_text)
        self.assertNotIn("ambient", reduced_text)
        # 被裁剪的顶层 staff-if 整句（含嵌套 play）记录在 pruned_nodes 中
        pruned_blob = json.dumps(sl.pruned_nodes, ensure_ascii=False)
        self.assertIn("play announcement hall", pruned_blob)
        self.assertIn("switch light lobby", pruned_blob)
        # 被保留的 meetup 布置是 lead,group→west，而不是 staff,visitors→lobby
        self.assertIn("assign lead, group to west", reduced_text)
        self.assertNotIn("staff, visitors", reduced_text)


class HandoffArtifactTests(unittest.TestCase):
    def _build(self, package: Path, targets, tmp: Path, name="handoff"):
        pkg = load_package(package)
        out = tmp / name
        result = build_handoff(pkg, targets, out, run_self_check=True)
        return pkg, out, result

    def test_examples_handoff_contents_and_originals(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            pkg, out, result = self._build(
                EXAMPLES, ["missed_meetup", "shorter_wait"], tmp)
            for rel in ("reduced.scene", "reduced_program.py", "review.py",
                        "evidence.json", "MANIFEST.json", "report.md",
                        "README_复核说明.md", "original/source.txt",
                        "original/scenario.json", "original/manifest.json",
                        "runtime/scenelang/__init__.py"):
                self.assertTrue((out / rel).is_file(), f"缺少 {rel}")
            # 原始依据字节一致
            self.assertEqual((out / "original/source.txt").read_bytes(),
                             (EXAMPLES / "source.txt").read_bytes())
            self.assertEqual((out / "original/scenario.json").read_bytes(),
                             (EXAMPLES / "scenario.json").read_bytes())
            # MANIFEST 哈希全部可验
            manifest = json.loads((out / "MANIFEST.json").read_text(encoding="utf-8"))
            import hashlib
            for rel, expected in manifest["files"].items():
                actual = hashlib.sha256((out / rel).read_bytes()).hexdigest()
                self.assertEqual(actual, expected, f"MANIFEST 哈希不符 {rel}")
            # review_handoff 直接通过
            review = review_handoff(out)
            self.assertTrue(review["ok"], review["problems"])
            self.assertEqual(review["replayed"]["decisions"],
                             "old_counterexample_cannot_block_with_boundary")
            # evidence 中期望结论齐全
            evidence = json.loads((out / "evidence.json").read_text(encoding="utf-8"))
            self.assertEqual(evidence["expected"]["blocking_decision"],
                             "old_counterexample_cannot_block_with_boundary")
            self.assertEqual(evidence["model"]["id"], "map1")

    def test_copied_to_another_office_runs_under_isolated_python(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _, out, _ = self._build(EXAMPLES, ["missed_meetup", "shorter_wait"], tmp)
            office = tmp / "another_office"
            shutil.copytree(out, office)
            # 全量移交包在隔离模式、不同 cwd 下运行
            proc = run_isolated(office / "reduced_program.py", "--check", cwd=tmp)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("与编译核定一致", proc.stdout)
            proc_review = run_isolated(office / "review.py", "--check", cwd=tmp)
            self.assertEqual(proc_review.returncode, 0, proc_review.stdout + proc_review.stderr)
            # 只拷贝单文件到空目录也能跑（证明不读编制者场地/包内其它文件）
            solo_dir = tmp / "solo"
            solo_dir.mkdir()
            shutil.copyfile(out / "reduced_program.py", solo_dir / "reduced_program.py")
            proc_solo = run_isolated(solo_dir / "reduced_program.py", "--json", cwd=solo_dir)
            self.assertEqual(proc_solo.returncode, 0, proc_solo.stderr)
            summary = json.loads(proc_solo.stdout)
            self.assertEqual(set(summary["runs"]), {"orig", "v2", "unknown"})
            self.assertEqual(summary["blocking_decision"],
                             "old_counterexample_cannot_block_with_boundary")

    def test_tampered_file_detected_by_review(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _, out, _ = self._build(EXAMPLES, ["missed_meetup", "shorter_wait"], tmp)
            target = out / "report.md"
            target.write_text(target.read_text(encoding="utf-8") + "\n被人改动\n",
                              encoding="utf-8")
            review = review_handoff(out)
            self.assertFalse(review["ok"])
            self.assertTrue(any("MANIFEST 哈希不一致" in p for p in review["problems"]))
            proc = run_isolated(out / "review.py", "--check")
            self.assertNotEqual(proc.returncode, 0)

    def test_script_b_handoff_block_decision_and_portability(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _, out, _ = self._build(SCRIPT_B, ["missed_meetup", "shorter_wait"], tmp)
            proc = run_isolated(out / "reduced_program.py", "--check")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            summary = json.loads(run_isolated(
                out / "reduced_program.py", "--json").stdout)
            self.assertEqual(summary["blocking_decision"], "block_formal_trial")
            miss = next(a for a in summary["assessments"]
                        if a["question"] == "missed_meetup")
            self.assertEqual(miss["classification"], "reproduced")
            review = review_handoff(out)
            self.assertTrue(review["ok"], review["problems"])


if __name__ == "__main__":
    unittest.main()
