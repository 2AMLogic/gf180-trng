#!/usr/bin/env python3
"""Wiring for `layout/analog/check_combiner_sampler_well_boxes.py` (issue #1209).

Stdlib only; needs no klayout. Two groups:

* inventory: `npm run check:analog-well-boxes` is a step of the `ci` group of
  `sim/check.sh` (#1000) -- the single check list that both `npm run check:ci`
  and the PR-blocking workflow run -- where the driver self-skips on a runner
  without the `klayout` module; the `all` group runs the strict form; and
  ci.yml's tool-provisioned signoff job runs that strict form behind an
  explicit `klayout.db` import, so a missing module fails the job and a
  geometry failure propagates. The docs name the check.
* `--check` semantics, with the derivation stubbed: a clean result passes,
  each failed property is a diagnostic on stderr and a non-zero exit under
  `--check` but not without it, a missing module is an explicit skip without
  `--require-tools` and a failure with it, and nothing is written.
"""

from __future__ import annotations

import contextlib
import io
import json
import re
import runpy
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
runpy.run_path(str(REPO / "sim/tools/repo_bootstrap.py"), run_name="__repo_bootstrap__")
from sim.tools.pathload import load_module_from_path

ANALOG = REPO / "layout" / "analog"
DRIVER = "layout/analog/check_combiner_sampler_well_boxes.py"
CHECK_SCRIPT = REPO / "sim" / "check.sh"
CI_YML = REPO / ".github" / "workflows" / "ci.yml"
STRICT = f"python3 {DRIVER} --check --require-tools"
IMPORT_CHECK = 'python3 -c "import klayout.db"'
STEP_NAME = "- name: Substrate well_boxes assertion"

cw = load_module_from_path(
    "check_combiner_sampler_well_boxes_wiring", ANALOG / "check_combiner_sampler_well_boxes.py"
)


def _whole_line(text: str, needle: str) -> bool:
    """True when `needle` is a whole line of `text`, not a comment or a substring."""
    return re.search(rf"(?m)^[ \t]*{re.escape(needle)}[ \t]*$", text) is not None


def _ci_group() -> str:
    """The `ci` group section of sim/check.sh -- the list the PR job runs."""
    text = CHECK_SCRIPT.read_text()
    match = re.search(r"^# --- group: ci\b.*?(?=^# --- group: )", text, re.M | re.S)
    assert match is not None, "sim/check.sh: no '# --- group: ci' marker"
    return match.group(0)


def _job(ci: str, name: str) -> str:
    """One job's section of the workflow: from its key to the next job's key."""
    start = re.search(rf"(?m)^  {name}:\s*$", ci)
    assert start is not None, f"ci.yml: no {name!r} job"
    rest = ci[start.end():]
    nxt = re.search(r"(?m)^  [\w-]+:", rest)
    return ci[start.start(): start.end() + (nxt.start() if nxt else len(rest))]


class InventoryTests(unittest.TestCase):
    def test_check_ci_and_check_all_expose_the_check(self):
        scripts = json.loads((REPO / "package.json").read_text())["scripts"]
        self.assertEqual(scripts["check:analog-well-boxes"], f"python3 {DRIVER} --check")
        self.assertIn('step "npm run check:analog-well-boxes" npm run check:analog-well-boxes', _ci_group())
        self.assertIn(STRICT, CHECK_SCRIPT.read_text())

    def test_pr_workflow_runs_the_check_list(self):
        self.assertRegex(CI_YML.read_text(), r"(?m)^\s+sim/check\.sh ci$")

    def test_self_check_inventory_names_the_driver(self):
        self.assertIn(f"#   {DRIVER} --check", CI_YML.read_text())

    def test_signoff_job_requires_klayout_and_runs_the_strict_form(self):
        job = _job(CI_YML.read_text(), "signoff")
        self.assertTrue(_whole_line(job, IMPORT_CHECK), "signoff job: no klayout.db import line")
        self.assertTrue(_whole_line(job, STRICT), "signoff job: no strict driver line")
        # after the grader install, which brings the module the import requires ...
        self.assertLess(job.index('pip install "klayout-tools=='), job.index(IMPORT_CHECK))
        # ... and the import is asked before the driver runs
        self.assertLess(job.index(IMPORT_CHECK), job.index(STRICT))

    def test_signoff_driver_step_is_unconditional(self):
        """The driver step carries no `if:`, so a condition cannot turn it
        into a silent skip of the one job that has the module."""
        job = _job(CI_YML.read_text(), "signoff")
        step = job[job.index(STEP_NAME): job.index(STRICT)]
        self.assertNotIn("if:", step)
        self.assertLess(job.index(STEP_NAME), job.index(IMPORT_CHECK))

    def test_docs_name_the_check(self):
        readme = (REPO / "README.md").read_text()
        self.assertIn("npm run check:analog-well-boxes", readme)
        self.assertIn(STRICT.replace("python3 ", ""), readme)
        self.assertIn(f"python3 {DRIVER} --check", (ANALOG / "README.md").read_text())


class CheckSemanticsTests(unittest.TestCase):
    CLEAN = {
        "problems": [],
        "top": "combiner_sampler",
        "dbu": 0.001,
        "klayout_version": "0.0.0",
        "complement_polygons": 2,
        "bearing": [{"bbox_um": [0, 0, 1, 1], "area_um2": 1.0}],
        "excluded": [{"bbox_um": [0, 0, 0.5, 0.5], "area_um2": 0.25}],
        "boxes": [(0, 0, 1, 1)],
        "substrate_shapes": 1,
        "substrate_area_um2": 1.0,
    }
    PROBLEMS = [
        "the boxes leave 5.0 um^2 of the Comp-bearing polygon (250.0 um^2) uncovered",
        "well_boxes[3] and well_boxes[4] share interior area",
    ]

    def _main(self, result, *argv, klayout=object(), verify=None):
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(cw, "_load_klayout", return_value=klayout),
            mock.patch.object(cw, "verify", return_value=result, side_effect=verify),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            rc = cw.main(list(argv))
        return rc, out.getvalue(), err.getvalue()

    def test_clean_result_passes(self):
        rc, out, err = self._main(self.CLEAN, "--check", "--require-tools")
        self.assertEqual((rc, err), (0, ""))
        self.assertIn("cover every Comp shape outside Nwell", out)

    def test_each_failed_property_is_a_diagnostic_and_fails_the_check(self):
        rc, _, err = self._main(dict(self.CLEAN, problems=self.PROBLEMS), "--check", "--require-tools")
        self.assertEqual(rc, 1)
        for problem in self.PROBLEMS:
            self.assertIn(f"{cw.TOOL}: {problem}", err)
        self.assertIn("2 well_boxes properties do not hold on", err)
        self.assertIn("(FAIL)", err)

    def test_one_failed_property_reads_as_one(self):
        rc, _, err = self._main(dict(self.CLEAN, problems=self.PROBLEMS[:1]), "--check")
        self.assertEqual(rc, 1)
        self.assertIn("one well_boxes property does not hold on", err)

    def test_without_check_the_same_result_exits_zero(self):
        for argv in ((), ("--require-tools",)):
            with self.subTest(argv=argv):
                rc, out, err = self._main(dict(self.CLEAN, problems=self.PROBLEMS), *argv)
                self.assertEqual(rc, 0)
                self.assertIn("would fail --check", err)
                self.assertNotIn("(FAIL)", err)

    def test_missing_module_is_an_explicit_skip_unless_required(self):
        rc, _, err = self._main(self.CLEAN, "--check", klayout=None)
        self.assertEqual(rc, 0)
        self.assertIn("skipping", err)
        rc, _, err = self._main(self.CLEAN, "--check", "--require-tools", klayout=None)
        self.assertEqual(rc, 2)
        self.assertIn("not installed", err)
        self.assertNotIn("skipping", err)

    def test_unreadable_input_is_a_diagnostic_not_a_traceback(self):
        rc, _, err = self._main(None, "--check", "--require-tools", verify=cw.CheckError("top cell 'x' is not in y"))
        self.assertEqual(rc, 1)
        self.assertIn(f"{cw.TOOL}: top cell 'x' is not in y", err)

    def test_check_never_writes(self):
        def forbidden(*args, **kwargs):
            raise AssertionError(f"the driver wrote: {args!r}")

        with (
            mock.patch.object(Path, "write_text", side_effect=forbidden),
            mock.patch.object(Path, "write_bytes", side_effect=forbidden),
            mock.patch.object(Path, "mkdir", side_effect=forbidden),
        ):
            for result in (self.CLEAN, dict(self.CLEAN, problems=self.PROBLEMS)):
                with self.subTest(problems=len(result["problems"])):
                    self._main(result, "--check", "--require-tools")


if __name__ == "__main__":
    unittest.main()
