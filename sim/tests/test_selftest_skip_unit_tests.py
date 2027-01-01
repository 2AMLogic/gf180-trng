#!/usr/bin/env python3
"""sim/check.sh and the PDK nightly run the harness unit suite once; selftest stage 1 is opt-out.

Both groups of sim/check.sh run ``npm run test`` and then sim/selftest.sh,
whose stage 1 is the same discovery command. The list passes
``--skip-unit-tests`` so the suite is not paid for twice (issue #1191: the
second run was 82-105 s of every CI leg). The nightly runs ``npm run test``
once, as its own step with the simulator-gated tests required, and its
``--require-pdk`` selftest step passes the same flag (issue #1247: the early
run was a second discovery of the suite, with the simulator-gated tests
skipping). These tests pin both wirings and the flag's behaviour. A stub
``python3`` is put on PATH, so no unit suite, record check or simulation
actually runs: the stub passes everything, and fails ``--check-env`` when
``FAIL_ENV`` is set, which is how selftest.sh reaches its no-PDK paths. Stdlib
only.
"""

from __future__ import annotations

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHECK_SCRIPT = REPO_ROOT / "sim" / "check.sh"
SELFTEST = REPO_ROOT / "sim" / "selftest.sh"
NIGHTLY = REPO_ROOT / ".github" / "workflows" / "pdk-nightly.yml"

STAGE1 = "== 1/5 harness unit tests (no PDK required) =="
STAGE2 = "== 2/5 record integrity (raw.files checksums, no PDK required) =="
SKIP_PREFIX = "SKIP: simulation stages"

#: Stands in for python3 on PATH. Each invocation that would run the unit
#: suite appends a line to $STUB_LOG, so a test can count suite runs.
STUB = """\
#!/bin/sh
case " $* " in
  *" --check-env "*) [ "${FAIL_ENV:-0}" = 1 ] && exit 1 ;;
  *" unittest "*) [ -n "${STUB_LOG:-}" ] && echo >> "${STUB_LOG}" ;;
esac
exit 0
"""


def run_selftest(*args: str, fail_env: bool = False) -> tuple[subprocess.CompletedProcess[str], int]:
    """Run selftest.sh against the stub; return the process and its suite-run count."""
    with tempfile.TemporaryDirectory() as tmp:
        stub = Path(tmp) / "python3"
        stub.write_text(STUB)
        stub.chmod(0o755)
        log = Path(tmp) / "suite-runs.log"
        env = dict(os.environ, PATH=os.pathsep.join([tmp, os.environ.get("PATH", "")]), STUB_LOG=str(log))
        env["FAIL_ENV"] = "1" if fail_env else "0"
        proc = subprocess.run(
            ["bash", str(SELFTEST), *args], capture_output=True, text=True, env=env, check=False
        )
        runs = len(log.read_text().splitlines()) if log.exists() else 0
    return proc, runs


def _workflow_step(text: str, run_line: str) -> str:
    """The workflow step whose `run:` line is exactly `run_line`: from its
    `- name:` line through that line, so the step's `if:` and `env:` are in it."""
    match = re.search(
        rf"(?m)^      - name: [^\n]*\n(?:        [^\n]*\n)*?        run: {re.escape(run_line)}\n", text
    )
    assert match is not None, f"no workflow step runs `{run_line}`"
    return match.group(0)


class CheckListWiring(unittest.TestCase):
    def test_both_groups_run_the_suite_then_selftest_with_the_flag(self) -> None:
        """Each group runs `npm run test`, and its selftest step passes the flag.

        A selftest step without --skip-unit-tests after the suite's own step
        puts the second, byte-identical run back.
        """
        text = CHECK_SCRIPT.read_text()
        self.assertEqual(text.count('step "npm run test" npm run test'), 2)
        self.assertIn(
            '    step "sim/selftest.sh --skip-unit-tests" sim/selftest.sh --skip-unit-tests\n', text
        )
        self.assertIn(
            '    step "sim/selftest.sh --require-pdk --skip-unit-tests" \\\n'
            "        sim/selftest.sh --require-pdk --skip-unit-tests\n",
            text,
        )
        for banner, command in re.findall(r'step "(sim/selftest\.sh[^"\\]*)" (sim/selftest\.sh[^\n]*)', text):
            self.assertIn("--skip-unit-tests", banner)
            self.assertIn("--skip-unit-tests", command)


class NightlyWiring(unittest.TestCase):
    """The PDK nightly runs the suite once, in the step that requires the tools."""

    def test_the_suite_is_one_step_and_the_simulator_gated_tests_are_required(self) -> None:
        text = NIGHTLY.read_text()
        self.assertEqual(re.findall(r"(?m)^[ \t]*run: (npm run test)[ \t]*$", text), ["npm run test"])
        step = _workflow_step(text, "npm run test")
        self.assertRegex(step, r'REQUIRE_RTL_TOOLS: "1"')

    def test_the_suite_verdict_is_still_reported_after_an_earlier_failure(self) -> None:
        """This step is now the job's only run of the suite, so an unrelated
        earlier failure must not hide its result: it runs under `always()`
        whenever the Icarus install succeeded, and that install runs under
        `always()` once the checkout did."""
        text = NIGHTLY.read_text()
        step = _workflow_step(text, "npm run test")
        self.assertRegex(step, r"if: always\(\) && steps\.iverilog\.outcome == 'success'\n")
        self.assertIn(
            "        id: iverilog\n"
            "        if: always() && steps.checkout.outcome == 'success'\n",
            text,
        )

    def test_the_selftest_step_omits_stage_one_and_keeps_the_pdk_required_form(self) -> None:
        """Without the flag the suite's discovery runs a second time in this
        job, before the tools the simulator-gated tests need are installed."""
        text = NIGHTLY.read_text()
        self.assertEqual(
            re.findall(r"(?m)^[ \t]*run: (sim/selftest\.sh[^\n]*?)[ \t]*$", text),
            ["sim/selftest.sh --require-pdk --skip-unit-tests"],
        )


class SkipUnitTestsFlag(unittest.TestCase):
    def test_flag_omits_stage_one_and_the_suite_run(self) -> None:
        proc, suite_runs = run_selftest("--skip-unit-tests")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn(STAGE1, proc.stdout)
        self.assertTrue(proc.stdout.lstrip().startswith(STAGE2), proc.stdout)
        self.assertEqual(suite_runs, 0)

    def test_without_the_flag_stage_one_runs_first(self) -> None:
        proc, suite_runs = run_selftest()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(proc.stdout.lstrip().startswith(STAGE1), proc.stdout)
        self.assertEqual(suite_runs, 1)
        self.assertLess(proc.stdout.index(STAGE1), proc.stdout.index(STAGE2))

    def test_skip_message_does_not_report_unrun_unit_tests_as_passed(self) -> None:
        proc, _ = run_selftest("--skip-unit-tests", fail_env=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn(SKIP_PREFIX, proc.stdout)
        self.assertIn("Unit tests skipped (--skip-unit-tests)", proc.stdout)
        self.assertNotIn("Unit tests passed", proc.stdout)

    def test_without_the_flag_the_skip_message_still_reports_the_suite(self) -> None:
        proc, suite_runs = run_selftest(fail_env=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(suite_runs, 1)
        self.assertIn(SKIP_PREFIX, proc.stdout)
        self.assertIn("Unit tests passed", proc.stdout)

    def test_flag_composes_with_require_pdk(self) -> None:
        proc, suite_runs = run_selftest("--require-pdk", "--skip-unit-tests", fail_env=True)
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(suite_runs, 0)
        self.assertIn("FAIL: ngspice and/or the gf180mcu PDK are not available", proc.stdout)

    def test_help_documents_the_flag_through_the_closing_comment_line(self) -> None:
        """-h prints the usage block with sed; a usage line added without
        widening that range would truncate the help."""
        proc = subprocess.run(["bash", str(SELFTEST), "-h"], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("--skip-unit-tests", proc.stdout)
        self.assertIn("--require-pdk", proc.stdout)
        self.assertTrue(proc.stdout.rstrip().endswith("#"), proc.stdout)
        self.assertNotIn("Exit codes", proc.stdout)

    def test_unknown_option_is_still_refused(self) -> None:
        proc, suite_runs = run_selftest("--skip-unit-test")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("unknown option: --skip-unit-test", proc.stderr)
        self.assertEqual(suite_runs, 0)


if __name__ == "__main__":
    unittest.main()
