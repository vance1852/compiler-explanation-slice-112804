import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from scenelang.package import load_package, validate_run_constraints, PackageError
from bundle import read_package

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class PackageTests(unittest.TestCase):
    def test_loads_seed_package_with_fingerprints(self):
        pkg = load_package(EXAMPLES)
        source_bytes, scenario = read_package(str(EXAMPLES))
        self.assertEqual(pkg.source_bytes, source_bytes)
        self.assertEqual(pkg.scenario, scenario)
        self.assertEqual(pkg.source_sha256,
                         "0b25952beaf3eb4581a89288e42c7f56f666f28eb28eb1015625dde4cc332ec9")
        self.assertEqual(set(pkg.runs), {"orig", "v2", "unknown"})
        self.assertEqual(pkg.model.id, "map1")
        self.assertEqual(pkg.comparison["old"], "orig")
        self.assertEqual(pkg.prior[0]["ref"], "RE1")

    def test_fingerprint_tamper_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            dst = Path(td) / "pkg"
            shutil.copytree(EXAMPLES, dst)
            (dst / "scenario.json").write_bytes(
                (dst / "scenario.json").read_bytes() + b"\n")
            with self.assertRaisesRegex(PackageError, "scenario.json"):
                load_package(dst)

    def test_missing_manifest_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            dst = Path(td)
            (dst / "source.txt").write_text("scene x {}\n", encoding="utf-8")
            (dst / "scenario.json").write_text("{}", encoding="utf-8")
            with self.assertRaises(PackageError):
                load_package(dst)

    def test_model_constraints_pass_for_examples(self):
        pkg = load_package(EXAMPLES)
        for rid in ("orig", "v2", "unknown"):
            findings = validate_run_constraints(pkg, pkg.run(rid))
            self.assertEqual(findings, [], f"{rid} 不应有约束问题: {findings}")

    def test_model_constraint_violations_detected(self):
        with tempfile.TemporaryDirectory() as td:
            dst = Path(td) / "pkg"
            dst.mkdir()
            source = "scene t { if group.delay then move meetup east; wait group at meetup }\nprobe wait_time\n"
            scenario = {
                "runs": [{
                    "id": "bad",
                    "lead": {"crosses": True},
                    "group": {"delay": 9},
                    "times": [["wait", 1]],
                }],
                "models": {
                    "id": "m",
                    "valid_vars": ["delay"],
                    "max_delay": 5,
                    "checks": [{"var": "group.delay", "type": "int"}],
                },
            }
            (dst / "source.txt").write_text(source, encoding="utf-8")
            (dst / "scenario.json").write_text(json.dumps(scenario), encoding="utf-8")
            manifest = {"sha256": {
                "source.txt": sha256(source.encode("utf-8")),
                "scenario.json": sha256((dst / "scenario.json").read_bytes()),
            }}
            (dst / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            pkg = load_package(dst)
            findings = validate_run_constraints(pkg, pkg.run("bad"))
            kinds = {f["constraint"] for f in findings}
            self.assertIn("max_delay", kinds)

    def test_unknown_input_field_rejected_by_model(self):
        with tempfile.TemporaryDirectory() as td:
            dst = Path(td) / "pkg"
            dst.mkdir()
            source = "scene t { if lead.crosses then move meetup east; wait group at meetup }\nprobe transfer\n"
            scenario = {"runs": [{"id": "r", "lead": {"crosses": True},
                                  "group": {"delay": 1},
                                  "times": [["move", 1], ["wait", 2]]}],
                        "models": {"id": "m", "valid_vars": ["delay"], "max_delay": 9,
                                  "checks": [{"var": "group.delay", "type": "int"}]}}
            (dst / "source.txt").write_text(source, encoding="utf-8")
            (dst / "scenario.json").write_text(json.dumps(scenario), encoding="utf-8")
            (dst / "manifest.json").write_text(json.dumps({"sha256": {
                "source.txt": sha256(source.encode()),
                "scenario.json": sha256((dst / "scenario.json").read_bytes())}}),
                encoding="utf-8")
            pkg = load_package(dst)
            findings = validate_run_constraints(pkg, pkg.run("r"))
            self.assertTrue(any(f["constraint"] == "valid_vars" for f in findings))

    def test_evidence_runs_include_unknown_and_prior(self):
        pkg = load_package(EXAMPLES)
        ids = [r.id for r in pkg.evidence_runs()]
        self.assertEqual(ids, ["orig", "v2", "unknown"])


if __name__ == "__main__":
    unittest.main()
