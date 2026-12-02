import json
import unittest
from pathlib import Path

from scenelang.cli import main

ROOT = Path(__file__).resolve().parents[1]


class CliTests(unittest.TestCase):
    def test_compare_json_examples(self):
        rc = main(["compare", "--package", str(ROOT / "examples"), "--json"])
        # main prints JSON to stdout; just ensure return code 0 and no raise
        self.assertEqual(rc, 0)

    def test_inspect_and_handoff_cli(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "h"
            rc = main(["handoff", "--package", str(ROOT / "examples"),
                       "--out", str(out)])
            self.assertEqual(rc, 0)
            self.assertTrue((out / "reduced_program.py").is_file())
            rc2 = main(["review", str(out), "--json"])
            self.assertEqual(rc2, 0)

    def test_bad_package_returns_error_code(self):
        rc = main(["compare", "--package", str(ROOT / "nonexistent")])
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
