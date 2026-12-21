#!/usr/bin/env python3
"""Hold sim/characterization-analog-summary.md to the tools it quotes (#313).

That document is the analog partition's T1 item-8 aggregate, and
signoff/evidence/characterization-analog.generic.json pins its sha256. The
pin proves the document has not changed since it was cited, but it says
nothing about whether the document still agrees with the evidence. This test
covers that second question: every row-level figure the summary quotes from
``power_rollup.py``, ``time_to_first_valid.py``, ``worst_corner_entropy.py``
or ``layout/floorplan/reports/area.json`` must still be what that source
reports today.

Each check is a pair: a snippet that must appear in the summary, and a
pattern that must appear in the tool output it was copied from. If a record
family moves (a digital rebuild, a re-run array family), the tool output
moves, this test fails, and the summary has to be re-read and re-pinned in
the same change. Needs no PDK and no ngspice. The tools read committed
records only.

The same holds for the envelope's restatement of those figures. The sha256
pin proves the summary has not changed since it was cited; it says nothing
about the envelope's own ``summary`` prose, which repeats the whole-block and
area figures in its limits (c) and (d) and once drifted from them unnoticed
(#1196). Those are held to the same tool output here.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

SIM_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = SIM_DIR.parent
SUMMARY = SIM_DIR / "characterization-analog-summary.md"
ENVELOPE = REPO_ROOT / "signoff" / "evidence" / "characterization-analog.generic.json"
AREA = REPO_ROOT / "layout" / "floorplan" / "reports" / "area.json"
TOOLS = SIM_DIR / "tools"

# The summary's §1 figures are HISTORICAL: power and time-to-first-valid are
# quoted at DR-0003's original 1 Mbps, the sizing/entropy tables at DR-0010's
# superseded 500 bps. The tools' defaults are now the ratified 2 kbps
# (DR-0011-raw-rate-at-the-measured-starved-cell-jitter-energy), so every
# historical rate is pinned explicitly here and the summary names the same
# command beside each figure.
RUNS = {
    "power": ["power_rollup.py", "--rate", "1e6"],
    "power_analog": ["power_rollup.py", "--no-digital", "--rate", "1e6"],
    # --check prints the same report plus its own OK verdict line, and exits
    # non-zero if the records stop supporting the stated corner or floor.
    # The summary quotes its time-to-first-valid figures at DR-0003's original
    # 1 Mbps (the rate #14 reported at); the tool's default is now the ratified
    # 2 kbps, so the historical rate is pinned explicitly here.
    "ttfv": ["time_to_first_valid.py", "--check", "--rate", "1e6"],
    "entropy": ["worst_corner_entropy.py", "--check", "--rate", "500"],
    # Current-rate (2 kbps) derivations quoted in the summary: the tools' defaults.
    "power_current": ["power_rollup.py"],
    "ttfv_current": ["time_to_first_valid.py", "--check"],
}

#: (snippet in the summary, tool run, regex over that run's stdout)
QUOTED = [
    # Power, active
    ("entropy source **393.2 µW**", "power", r"entropy source \(measured\)\s*:\s*393\.2 uW"),
    ("sampler **16.88 µW**", "power", r"\| ff/-40/3\.63\s*\|[^|]*\|[^|]*\|\s*16\.88 uW"),
    ("**471.7 µW = 94.3 %**", "power_analog", r"Worst active corner: ff/-40/3\.63\s*-> 471\.7 uW\s*= 94\.3%"),
    ("**815.3 µW = 163.1 %**", "power", r"Worst active corner: ff/-40/3\.63\s*-> 815\.3 uW\s*= 163\.1%"),
    ("**61.65 µW** (39.87 µW of flops plus 21.78 µW of array loading)", "power",
     r"ff/-40/3\.63\s+without xsr1/xsr2\s+753\.7 uW -> with\s+815\.3 uW\s+"
     r"\(\+61\.65 uW = flops 39\.87 uW \+ array loading 21\.78 uW"),
    ("digital term is 343.6 µW", "power", r"digital \(MEASURED-at-gate-level\): 343\.6 uW"),
    ("`ff_125C_3v60`/`rc-max`", "power", r"active binds ff_125C_3v60/rc-max"),
    ("106.8 µW headroom", "power", r"headroom left by the entropy source: 106\.8 uW"),
    # Power, idle
    ("**32.77 nA**", "power", r"analog, whole sampler_core \(measured\):\s*32\.77 nA"),
    ("**2.272 µA = 227 %**", "power", r"Worst idle corner: ff/125/3\.63\s*-> 2\.272 uA\s*= 227%"),
    ("digital leakage at 2.239 µA", "power", r"digital leakage \(MEASURED-at-gate-level\): 2\.239 uA"),
    # Current ratified rate (2 kbps), DERIVED -- section 1.1 of the summary
    ("measurement (343.6 µW)", "power_current",
     r"rate-scaled from 343\.6 uW @ 1 MHz"),
    ("**8.73 µW** at 2 kbps", "power_current", r"digital \(MEASURED-at-gate-level\): 8\.73\d* uW"),
    ("**480.3 µW = 96.1 %**", "power_current",
     r"Worst active corner: ff/-40/3\.63\s*-> 480\.3 uW\s*= 96\.1%"),
    ("**61.59 µW**: 39.81 µW of", "power_current",
     r"ff/-40/3\.63\s+without xsr1/xsr2\s+418\.7 uW -> with\s+480\.3 uW\s+"
     r"\(\+61\.59 uW = flops 39\.81 uW \+ array loading 21\.78 uW"),
    ("**2.272 µA = 227 %**", "power_current",
     r"Worst idle corner: ff/125/3\.63\s*-> 2\.272 uA\s*= 227%"),
    ("**640.5 ms** at 2 kbps", "ttfv_current", r"TIME-TO-FIRST-VALID\s*: 640\.5 ms"),
    # Time-to-first-valid and the rate-binding period
    ("**1.281 ms**, binding at `ss`/125 °C/2.97 V", "ttfv", r"Binding corner \(longest total\): ss/125/2\.97"),
    ("**1.281 ms**", "ttfv", r"TIME-TO-FIRST-VALID\s*: 1\.281 ms"),
    ("**12.41 ns**, 0.001 %", "ttfv", r"oscillator start-up\s*: 12\.41 ns"),
    ("0.001 % of the total", "ttfv", r"oscillator share of that total : 0\.001%"),
    ("all 27 corners converged", "ttfv", r"OK: 27 corners converged"),
    ("**12.3 ns** pre-layout", "ttfv", r"\| ss/125/2\.97\s*\|\s*12\.3 ns"),
    # Entropy source
    ("**`ss`/125 °C/3.63 V** at every jitter-energy constant", "entropy",
     r"OK: ss/125/3\.63 minimizes Q over all 27 covered grid points at every constant"),
    ("**678.1 bps**", "entropy", r"ss/125/3\.63\s+8\.1376e-03\s+1\.36x\s+678\.1"),
    ("**4141 bps**", "entropy", r"ss/125/3\.63\s+4\.9697e-02\s+8\.28x\s+4141"),
    ("**8810 bps**", "entropy", r"ss/125/3\.63\s+1\.0572e-01\s+17\.62x\s+8810"),
    ("1.356× (pre-layout)", "entropy", r"ss/125/3\.63\s+8\.1376e-03\s+1\.36x"),
    # Health-test bias ceiling
    ("`p_major` = 0.5078", "entropy", r"at ss/-40/3\.63\): p_major = 0\.5078"),
    ("RCT false-alarm probability at 2.842e-24", "entropy", r"RCT: Pr\(81 identical consecutive samples\) = 2\.842e-24"),
    ("APT at 1.395e-86", "entropy", r"APT: Pr\(X >= 824\) .* = 1\.395e-86"),
    # Monte Carlo
    ("mean 1.0691 (sd 0.0018)", "entropy", r"mean 1\.0691\s+sd 0\.0018"),
    ("1.0726 (sd 0.0013)", "entropy", r"mean 1\.0726\s+sd 0\.0013"),
    ("−265.2 mV (nominal)", "entropy", r"offset from ideal mid-supply 1\.650 V: -265\.2 mV"),
    ("−274.8 mV (`ss`/125 °C/3.63 V)", "entropy", r"systematic offset -274\.8 mV"),
    ("14.78 mV and 15.02 mV sd", "entropy", r"mismatch sd 15\.02 mV vs nominal-corner 14\.78 mV"),
]


class AnalogSummaryAgreesWithItsTools(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.summary = SUMMARY.read_text()
        cls.out: dict[str, str] = {}
        for key, argv in RUNS.items():
            proc = subprocess.run(
                [sys.executable, str(TOOLS / argv[0]), *argv[1:]],
                capture_output=True, text=True, cwd=REPO_ROOT, check=False,
            )
            if proc.returncode != 0:
                raise AssertionError(f"{argv} exited {proc.returncode}:\n{proc.stderr}")
            cls.out[key] = proc.stdout

    def test_every_quoted_figure_is_what_the_tool_prints(self) -> None:
        for snippet, run, pattern in QUOTED:
            with self.subTest(snippet=snippet):
                self.assertIn(snippet, self.summary, "summary no longer quotes this figure")
                self.assertRegex(self.out[run], pattern,
                                 f"{RUNS[run]} no longer prints what the summary quotes")

    def test_generic_envelope_restates_the_figures_the_tools_print(self) -> None:
        """The envelope writes figures the way the tools do (``uW``, no space
        before ``%``), so each snippet is built from the tool's own tokens
        rather than copied from the summary's typography."""
        envelope = json.loads(ENVELOPE.read_text())
        self.assertEqual(envelope["source"], SUMMARY.relative_to(REPO_ROOT).as_posix())

        def printed(run: str, pattern: str) -> tuple[str, ...]:
            match = re.search(pattern, self.out[run])
            self.assertIsNotNone(match, f"{RUNS[run]} no longer prints {pattern!r}")
            return match.groups()

        active = printed("power", r"Worst active corner: ff/-40/3\.63\s*-> (\S+) uW\s*= (\S+)%")
        idle = printed("power", r"Worst idle corner: ff/125/3\.63\s*-> (\S+) uA\s*= (\S+)%")
        analog = printed("power_analog", r"Worst active corner: ff/-40/3\.63\s*-> (\S+) uW\s*= (\S+)%")
        analog_idle = printed("power", r"analog, whole sampler_core \(measured\):\s*(\S+ nA)")
        current = printed("power_current", r"Worst active corner: ff/-40/3\.63\s*-> (\S+) uW\s*=")
        area = json.loads(AREA.read_text())["rollup"]["subtotals"]["analog"]["share_of_budget_pct"]
        for limit, snippet in [
            ("(c) whole-block rows",
             f"at {active[0]} uW ({active[1]}%) and {idle[0]} uA ({idle[1]}%)"),
            ("(c) analog share",
             f"the analog terms are {analog[0]} uW active ({analog[1]}% of the row)"
             f" and {analog_idle[0]} idle pre-layout"),
            ("(c) current-rate derivation",
             f"at the current 2 kbps: {current[0]} uW, in the summary's section 1.1"),
            ("(d) area", f"the analog regions are {area:.2f}% of the row"),
        ]:
            with self.subTest(limit=limit):
                self.assertIn(snippet, envelope["summary"],
                              "envelope no longer quotes this figure as the tools print it")

    def test_one_mbps_shortfall_is_the_ratio_of_the_tool_rates(self) -> None:
        # Q is proportional to the sample period, so the 1 Mbps shortfall is
        # 1e6 / R_max at each constant -- arithmetic on the tool's own R_max.
        rates = [float(m) for m in re.findall(
            r"^ss/125/3\.63\s+\S+\s+\S+x\s+(\S+)$", self.out["entropy"], re.M)]
        self.assertEqual(len(rates), 3, "expected one ss/125/3.63 row per constant")
        shortfalls = [round(1e6 / r) for r in rates]
        self.assertIn(
            f"about {shortfalls[0]}×, {shortfalls[1]}× and {shortfalls[2]}×", self.summary)
        self.assertIn(
            f"{shortfalls[2]}× to {shortfalls[0]}× below 1 Mbps", self.summary)

    def test_extracted_idle_substitution_arithmetic(self) -> None:
        sys.path.insert(0, str(TOOLS))
        import power_rollup  # noqa: PLC0415

        digital_a = power_rollup.digital_measured(1e6)["leakage_a"]
        total_ua = (digital_a + 127.04e-9) * 1e6
        self.assertIn(f"about {total_ua:.3f} µA", self.summary)

    def test_analog_area_share(self) -> None:
        analog = json.loads(AREA.read_text())["rollup"]["subtotals"]["analog"]
        area = f"{analog['area_um2']:,.1f}".replace(",", " ")
        self.assertIn(f"**{area} µm² = {analog['share_of_budget_pct']:.2f} %**", self.summary)
        self.assertEqual(sorted(analog["regions"]), ["combiner_sampler", "ring1", "ring2"])


if __name__ == "__main__":
    unittest.main()
