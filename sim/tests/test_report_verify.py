#!/usr/bin/env python3
"""Tests for sim/harness/report_verify.py's module boundaries (#1105).

The verifier's behaviour is covered through ``harness.report`` in
test_report.py, which re-exports every public name defined here. These
cases pin what that split has to keep true: the verifier loads on its own
(``report`` imports it, so it must not import ``report`` at module level),
it hashes through ``report.sha256_file`` so a spy on that attribute is
honoured, and every public name it defines is reachable, unchanged,
through ``harness.report``.
"""

from __future__ import annotations

import ast
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SIM_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM_DIR))

from harness import report, report_verify  # noqa: E402


class ModuleBoundaryTests(unittest.TestCase):
    def test_loads_before_report_in_a_fresh_interpreter(self):
        # ``report`` imports this module for its re-exports, so the reverse
        # import has to stay inside the functions that need it: a module-level
        # ``from . import report`` here fails when this module loads first.
        code = (
            "from harness import report_verify, report; "
            "assert report.verify_record is report_verify.verify_record"
        )
        proc = subprocess.run(
            [sys.executable, "-c", code], cwd=SIM_DIR, capture_output=True,
            text=True, check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_every_public_name_is_reexported_unchanged_through_report(self):
        source = (SIM_DIR / "harness" / "report_verify.py").read_text()
        defined: set[str] = set()
        for node in ast.parse(source).body:
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                defined.add(node.name)
            elif isinstance(node, ast.Assign):
                defined.update(t.id for t in node.targets if isinstance(t, ast.Name))
        public = sorted(name for name in defined if not name.startswith("_"))
        self.assertIn("verify_record_file", public)
        for name in public:
            with self.subTest(name=name):
                self.assertIs(getattr(report, name), getattr(report_verify, name))


class HashThroughReportTests(unittest.TestCase):
    """``sha256_file`` stays owned by ``report``; the verifier looks it up
    there at call time, so ``mock.patch.object(report, "sha256_file")`` reaches
    the verifier too."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raw_dir = Path(tmp.name)
        self.data = b"abc"
        (self.raw_dir / "out.bin").write_bytes(self.data)
        self.digest = hashlib.sha256(self.data).hexdigest()

    def test_verify_raw_files_hashes_through_report_sha256_file(self):
        with mock.patch.object(report, "sha256_file", return_value="0" * 64) as spy:
            problems = report_verify.verify_raw_files(self.raw_dir, [("out.bin", self.digest)])
        spy.assert_called_once_with(self.raw_dir / "out.bin")
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("sha256 on disk", problems[0])

    def test_verify_pdk_content_reference_hashes_through_report_sha256_file(self):
        name = "models-manifest.json"
        (self.raw_dir / name).write_bytes(self.data)
        text = (
            f"---\nraw:\n  path: sim/records/raw/s\n  files:\n"
            f"    - {name}  sha256:{self.digest}\n"
            f"pdk_content:\n  manifest_file: {name}\n  sha256: {self.digest}\n---\n"
        )
        with mock.patch.object(report, "sha256_file", return_value="0" * 64) as spy:
            problems = report_verify.verify_pdk_content_reference(
                text, [(name, self.digest)], self.raw_dir
            )
        spy.assert_called_once_with(self.raw_dir / name)
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
