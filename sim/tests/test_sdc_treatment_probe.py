#!/usr/bin/env python3
"""Unit tests for ``sim/tb/digital-sta-power/sdc_treatment_probe.py``'s launch.

The probe itself needs ``openroad`` and the gf180mcu PDK, so its *findings*
-- ``set_load`` a no-op on the six trunk ports, ``set_input_transition``
compared 1:1 against ``max_transition`` -- are gated by
``sdc_treatment_probe.py --check`` and cannot run here; this file draws the
same split ``test_max_transition_probe.py`` does. What needs neither tool is
the one thing it pins: ``_run`` writes the Tcl deck for the named session
and hands the launch to the sweep's own ``run_sta._run_openroad`` rather than
owning a copy of it (#1174). Exercised with a stubbed ``subprocess.run`` and
no PDK, over ``STDOUT`` -- one session's output in the shape ``_deck()``
elicits at the P&R corner: the five ``PROBE`` scalars, ``report_slews`` for
the walked port and one load pin of its net, the max-slew violators block,
and ``report_power``'s summary row.

1. **Success.** Script and log are the session's own paths under
   ``WORK_DIR``; the deck is on disk before OpenROAD is invoked; the log
   bytes are the runner's, with stderr appended when OpenROAD wrote any; and
   the returned row carries the power and slew figures parsed off that text,
   in the shape ``compare()`` and ``domain_walk()`` read them.
2. **Failure.** A non-zero exit raises ``StaError`` naming the exit status
   and the log path, after the log has been written -- and so does a log
   that reached exit 0 without a row or block a parser needs.
3. **Delegation.** The launch is ``run_sta._run_openroad``'s; the probe
   never calls ``subprocess.run`` itself.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path
from unittest import mock

TB_DIR = Path(__file__).resolve().parents[1] / "tb" / "digital-sta-power"
SIM_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(SIM_DIR))
sys.path.insert(0, str(TB_DIR))

import sdc_treatment_probe as probe  # noqa: E402


@dataclass
class FakePdk:
    """Just the two attributes ``run_sta.deck_paths`` reads: the paths it
    derives from them are only ever written into the Tcl deck, never opened."""

    path: Path
    variant: str = "gf180mcuD"


STDOUT = (
    "OpenROAD 26Q3-1510-g6cb3f2b704\n"
    "PROBE setup_slack_s 3.5853504e-08\n"
    "PROBE hold_slack_s 1.234e-09\n"
    "PROBE max_slew_limit 13.2\n"
    "PROBE max_slew_slack -0.1593\n"
    "PROBE max_slew_violations 2\n"
    "PROBE_SLEWS_BEGIN\n"
    "raw_bit ^ 0.000000000:0.012345678 v 0.000000000:0.012345678\n"
    "u_interface/_2577_/I1 ^ 0.000000000:0.012000000 v 0.000000000:0.012000000\n"
    "PROBE_SLEWS_END\n"
    "PROBE_VIOLATORS_BEGIN x\n"
    "max slew\n"
    "\n"
    "Pin u_interface/_2227_/S ^\n"
    "max slew    13.20\n"
    "slew        13.3593\n"
    "----------------\n"
    "Slack      -0.1593 (VIOLATED)\n"
    "Pin u_interface/_2228_/S ^\n"
    "max slew    13.20\n"
    "slew        13.2800\n"
    "----------------\n"
    "Slack      -0.0800 (VIOLATED)\n"
    "PROBE_VIOLATORS_END x\n"
    "Group                        Internal        Switching          Leakage            Total\n"
    "----------------------------------------------------------------------------\n"
    "Total                5.00000000e-04 5.00000000e-04 1.00000000e-08 1.01000000e-03 100.0%\n"
)
STDERR = "[WARNING ORD-0039] a warning OpenROAD wrote to stderr\n"


def _openroad(calls: list, *, stdout: str = STDOUT, stderr: str = "", code: int = 0):
    """A stand-in for ``subprocess.run`` that answers like OpenROAD: each
    call is recorded as ``(argv, keyword arguments, script as it stood at
    launch)`` and the process answers ``stdout`` / ``stderr`` with exit
    status ``code``."""

    def run(argv, **kwargs):
        calls.append((list(argv), kwargs, Path(argv[-1]).read_text()))
        return subprocess.CompletedProcess(argv, code, stdout=stdout, stderr=stderr)

    return run


def _row(log: str) -> dict:
    """The row ``_run`` derives from ``STDOUT``, with its log at ``log``."""
    return {
        "name": "compare-baseline",
        "setup_slack_s": 3.5853504e-08,
        "hold_slack_s": 1.234e-09,
        "max_slew_limit": 13.2,
        "max_slew_slack": -0.1593,
        "max_slew_violations": 2.0,
        "p_internal_w": 5.0e-04,
        "p_switching_w": 5.0e-04,
        "p_leakage_w": 1.0e-08,
        "p_total_w": 1.01e-03,
        "slews": {
            "raw_bit": (0.0, 0.012345678, 0.0, 0.012345678),
            "u_interface/_2577_/I1": (0.0, 0.012, 0.0, 0.012),
        },
        "violators": ["u_interface/_2227_/S", "u_interface/_2228_/S"],
        "log": log,
    }


class RunTests(unittest.TestCase):
    """``_run``: the session's deck on disk, then one launch through the
    sweep's runner."""

    NAME = "compare-baseline"
    BODY = ["set_load 10.0 [get_ports {raw_bit}]"]
    PORT = "raw_bit"

    def setUp(self) -> None:
        scratch = probe.REPO_ROOT / "layout" / ".work"
        scratch.mkdir(parents=True, exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(tmp.cleanup)
        patcher = mock.patch.object(probe, "WORK_DIR", Path(tmp.name))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.pdk = FakePdk(path=Path(tmp.name) / "pdk")
        self.corner = probe.run_sta.Corner(liberty="ss_125C_3v00", rc="nom")
        self.script = probe.WORK_DIR / f"{self.NAME}.tcl"
        self.log = probe.WORK_DIR / f"{self.NAME}.log"
        self.calls = []

    def _run(self, **openroad) -> dict:
        """``probe._run`` for one session, with OpenROAD replaced."""
        with mock.patch("subprocess.run", _openroad(self.calls, **openroad)):
            return probe._run(self.pdk, self.corner, self.NAME, self.BODY, [self.PORT])

    def test_launch_goes_through_the_sweep_runner(self):
        """The probe owns no launch of its own: ``run_sta._run_openroad`` is
        handed the session's script and log paths once its deck is on disk."""
        runner = mock.Mock(return_value=STDOUT)
        with mock.patch.object(probe.run_sta, "_run_openroad", runner), \
                mock.patch("subprocess.run", side_effect=AssertionError(
                    "the probe launched openroad itself instead of "
                    "run_sta._run_openroad")):
            row = probe._run(self.pdk, self.corner, self.NAME, self.BODY, [self.PORT])
        runner.assert_called_once_with(self.script, self.log)
        self.assertEqual(row["name"], self.NAME)
        self.assertIn(self.BODY[0], self.script.read_text())

    def test_success_parses_power_and_slews_off_the_log(self):
        """Exit 0: the transcript -- stderr appended when OpenROAD wrote any
        -- is the log on disk, and the row handed back carries the scalars,
        the ``report_power`` total, the ``report_slews`` pins and the
        violators parsed off it, under the sweep's own launch arguments."""
        row = self._run(stderr=STDERR)
        self.assertEqual(self.log.read_text(), STDOUT + "\n" + STDERR)
        self.assertEqual(row, _row(str(self.log.relative_to(probe.REPO_ROOT))))
        self.assertEqual(len(self.calls), 1)
        argv, kwargs, script = self.calls[0]
        self.assertEqual(argv, ["openroad", "-no_init", "-exit", str(self.script)])
        self.assertEqual(kwargs, {
            "capture_output": True, "text": True,
            "cwd": str(probe.run_sta.REPO_ROOT),
            "timeout": probe.run_sta.OPENROAD_TIMEOUT_S, "check": False,
        })
        self.assertIn(self.BODY[0], script)
        self.assertIn(f"get_ports {{{self.PORT}}}", script)

    def test_a_silent_stderr_leaves_the_log_as_stdout(self):
        """A clean run writes nothing to stderr; the log must not gain a
        blank line from an empty append."""
        self._run(stderr="  \n")
        self.assertEqual(self.log.read_text(), STDOUT)

    def test_failure_names_the_exit_status_and_log_path(self):
        """A non-zero exit is ``StaError`` carrying the status and the log
        path, raised only after the log is on disk."""
        with self.assertRaises(probe.run_sta.StaError) as raised:
            self._run(code=7)
        self.assertIn("openroad exited 7", str(raised.exception))
        self.assertIn(f"see {self.log}", str(raised.exception))
        self.assertEqual(self.log.read_text(), STDOUT)

    def test_a_log_missing_what_a_parser_needs_names_the_log(self):
        """Exit 0 is not enough: a transcript without the power row or the
        slew block is ``StaError`` naming the log it was read from."""
        without_power = STDOUT.replace("Total                ", "Subtotal            ")
        without_slews = STDOUT.replace("PROBE_SLEWS", "PROBE_SLACKS")
        for stdout, complaint in ((without_power, "no report_power total"),
                                  (without_slews, "no report_slews block")):
            with self.subTest(complaint=complaint):
                with self.assertRaises(probe.run_sta.StaError) as raised:
                    self._run(stdout=stdout)
                self.assertIn(f"{complaint} in {self.log}", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
