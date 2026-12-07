#!/usr/bin/env python3
"""Tests for the whole-block supply ERC over the composed floorplan
(`layout/floorplan/erc_supply.py`, issues #447 and #1210).

Three groups:

* Tool-free, spec: every body the stream draws is a declared `ties[]`
  entry, each Nwell entry scoped to its region's placed bounding box, and
  nothing is left to a `ties_disclosure`. Every `npm run test:layout`.
* Tool-free, report: the committed `reports/erc-supply.json` must pin the
  committed GDS and spec by hash and show every declared supply and every
  declared tie as computed work, and `floorplan.py`'s check path must fail
  when it does not. Every `npm run test:layout`.
* Negative/positive controls through a release `klt erc`, against small
  synthetic streams drawn on the real layer numbers. The composed stream is
  pinned by hash, so the controls mutate tiny stand-ins in a temp dir (never
  a committed file). The supply controls run a copy of the committed spec
  without its `ties`: those name the composed placement (the boxes are the
  regions' placed bounding boxes), which the supply stand-in does not draw,
  and a tie declaration cannot alter the `nets[]` findings. The tie controls
  run the committed spec verbatim on a stand-in drawn inside its own boxes.
  They skip unless the `klt` on PATH reports a tagged release; on a host
  with a different klt, put a release shim first: `uvx --from
  "klayout-tools" klt`.
"""

from __future__ import annotations

import copy
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "design"))

from layout.floorplan import erc_supply  # noqa: E402
from layout.floorplan import floorplan  # noqa: E402
from sim.tools.pathload import load_module_from_path  # noqa: E402

_GDSII = REPO_ROOT / "layout" / "testcells" / "gdsii.py"
gdsii = load_module_from_path("_gdsii_for_erc_tests", _GDSII)

Rect, Label = gdsii.Rect, gdsii.Label
METALS = (34, 36, 42, 46, 81)
VIAS = (35, 38, 40, 41)


def _stack(x: float, y: float, w: float = 2.0) -> list:
    """Metal1..Metal5 pads at (x, y) joined by Via1..Via4."""
    rects = [Rect(m, 0, x, y, x + w, y + w) for m in METALS]
    rects += [Rect(v, 0, x + 0.5, y + 0.5, x + 1.5, y + 1.5) for v in VIAS]
    return rects


def build_stand_in(path: str, *, drop_label=None, drop_second_stack_via=None,
                   bridge=None) -> None:
    """One flat cell: a Metal1-Metal5 stack per declared supply with its
    trunk label on Metal4 (46/10), a gate on vss, and a second vss stack
    (labelled `vss` on Metal1) strapped to the first on Metal4."""
    rects: list = []
    labels: list = []
    for i, net in enumerate(erc_supply.DECLARED_SUPPLIES):
        rects += _stack(i * 10, 0)
        if net != drop_label:
            labels.append(Label(46, 10, i * 10 + 1, 1, net))
    # a gate (poly over active) contacted to the vss Metal1 pad
    rects += [Rect(22, 0, 40, 5, 44, 8), Rect(30, 0, 41.5, 4, 42.3, 9),
              Rect(33, 0, 41.5, 8.2, 42.3, 8.9), Rect(34, 0, 41.2, 8, 42.6, 9.2)]
    second = _stack(40, 20)
    if drop_second_stack_via is not None:
        second = [r for r in second if r.layer != drop_second_stack_via]
    rects += second
    labels.append(Label(34, 10, 41, 21, "vss"))
    rects.append(Rect(46, 0, 40.5, 2, 41.5, 21))  # the Metal4 strap
    if bridge:  # a Metal4 bar (x0, x1) across the trunks it spans
        rects.append(Rect(46, 0, bridge[0], 0.5, bridge[1], 1.5))
    gdsii.write_gds(path, "stand_in", [("top", rects, labels)])


def _pinned_klt_available() -> bool:
    if shutil.which("klt") is None:
        return False
    try:
        done = subprocess.run(["klt", "--version"], capture_output=True,
                              text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return False
    return re.fullmatch(r"klt\s+\d+\.\d+\.\d+", (done.stdout or done.stderr).strip()) is not None


def run_erc_on(gds: str, spec=None) -> dict:
    done = subprocess.run(
        ["klt", "erc", gds, str(spec or erc_supply.SPEC), "--top", "top",
         "--findings-only", "--format", "json"],
        capture_output=True, text=True, timeout=600, cwd=str(REPO_ROOT),
    )
    return json.loads(done.stdout)


def build_tie_stand_in(path: str, *, drop_tap=None, alias=None,
                       drop_p_taps=False, stray_well=False) -> None:
    """One flat cell for the committed spec, verbatim: inside each Nwell
    entry's own `well_requires_boxes` box of the spec, an Nwell holding a
    contacted P+ diffusion (a PMOS source/drain, on the supply) and an N+
    tap, both under one Metal1 pad labelled with the entry's net; plus one
    LVPWELL holding a contacted N+ diffusion and a P+ tap, and one bare P+
    tap, all on one `vss` Metal1 bar. Every body thus carries diffusion the
    implant narrowing has to remove, as on the composed stream, so no entry
    is a degenerate tap declaration; and the wells take a few percent of the
    cell's extent, so the substrate complement is not the degenerate
    "whole extent" assertion either.

    `drop_tap` names a region whose Nwell keeps its labelled pad and the
    source/drain on it but loses the N+ tap. `alias` is `(region, text)`:
    that region's pad is labelled with an undeclared spelling, and a second
    pad keeps the declared name on an island of its own. `drop_p_taps`
    removes both P+ taps. `stray_well` adds an untied Nwell outside every
    box.
    """
    spec = json.loads(erc_supply.SPEC.read_text())
    rects: list = []
    labels: list = []
    for tie in spec["ties"]:
        if not tie["name"].startswith("nwell_tap"):
            continue
        x0, y0, x1, y1 = tie["well_requires_boxes"][0]
        w, h = 23.0, min(24.0, (y1 - y0) - 0.4)
        wx, wy = x1 - w - 0.2, y0 + 0.2
        cx, cy = wx + w / 2, wy + h / 2
        rects += [
            Rect(21, 0, wx, wy, wx + w, wy + h),              # the well
            Rect(22, 0, wx + 1.0, cy - 0.5, wx + 2.0, cy + 0.5),  # PMOS source/drain
            Rect(31, 0, wx + 0.7, cy - 0.8, wx + 2.3, cy + 1.1),
            Rect(33, 0, wx + 1.39, cy - 0.11, wx + 1.61, cy + 0.11),
        ]
        if not (drop_tap and tie["name"] == f"nwell_tap_{drop_tap}"):
            rects += gdsii.tap_rects("n", wx + 5.0, cy)
        rects.append(Rect(34, 0, wx + 0.5, cy - 1.0, wx + 6.5, cy + 1.0))
        net = tie["net"]
        if alias and tie["name"] == f"nwell_tap_{alias[0]}":
            rects.append(Rect(34, 0, 298, 30, 302, 34))
            labels.append(Label(34, 10, 300, 32, net))
            net = alias[1]
        labels.append(Label(34, 10, wx + 6.0, cy, net))
    rects += [
        Rect(204, 0, 96, 26, 104, 30),                      # LVPWELL
        Rect(22, 0, 97.0, 27.5, 98.0, 28.5),                # NMOS source/drain
        Rect(32, 0, 96.7, 27.2, 98.3, 28.8),
        Rect(33, 0, 97.39, 27.89, 97.61, 28.11),
    ]
    if not drop_p_taps:
        rects += gdsii.tap_rects("p", 100.5, 28)
        rects += gdsii.tap_rects("p", 100.5, 34)
    rects += [Rect(34, 0, 97.0, 27.4, 101.4, 28.6), Rect(34, 0, 100.0, 27.4, 101.0, 34.6)]
    labels.append(Label(34, 10, 100.5, 31, "vss"))
    if stray_well:
        rects.append(Rect(21, 0, 250, 30, 262, 38))
    gdsii.write_gds(path, "stand_in", [("top", rects, labels)])


def spec_without_ties(folder: str) -> Path:
    """The committed spec minus `ties`, written to `folder`."""
    spec = json.loads(erc_supply.SPEC.read_text())
    spec.pop("ties")
    path = Path(folder) / "spec-without-ties.json"
    path.write_text(json.dumps(spec))
    return path


class SpecShapeTests(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads(erc_supply.SPEC.read_text())

    def test_release_version_form(self):
        self.assertTrue(erc_supply._RELEASE_RE.match("0.9.0"))
        self.assertFalse(erc_supply._RELEASE_RE.match("0.9.1.dev3+gabc"))
        self.assertFalse(erc_supply._RELEASE_RE.match("None"))

    def test_one_supply_net_per_physical_supply(self):
        nets = self.spec["nets"]
        self.assertEqual([n["name"] for n in nets], list(erc_supply.DECLARED_SUPPLIES))
        self.assertTrue(all(n["kind"] == "supply" for n in nets))
        # no second spelling of a supply, and no substrate net merged in
        names = {n["name"].lower() for n in nets}
        self.assertNotIn("vsubs", names)
        self.assertNotIn("vddr", names)

    def test_metal1_to_metal5_stack(self):
        stack = self.spec["stackup"]
        self.assertEqual(stack[0]["role"], "gate")
        self.assertEqual([s["name"] for s in stack[1:]],
                         ["Metal1", "Metal2", "Metal3", "Metal4", "Metal5"])
        self.assertEqual([v["name"] for v in self.spec["vias"] if v["name"].startswith("Via")],
                         ["Via1", "Via2", "Via3", "Via4"])
        labelled = {s["label_layer"] for s in stack if "label_layer" in s}
        self.assertIn("46/10", labelled)  # the trunk labels interregion.py draws

    def test_every_body_is_declared_and_nothing_is_disclosed(self):
        self.assertNotIn("ties_disclosure", self.spec)
        ties = self.spec["ties"]
        self.assertEqual([(t["name"], t["net"]) for t in ties], list(erc_supply.DECLARED_TIES))
        self.assertTrue(all(t["net"] in erc_supply.DECLARED_SUPPLIES for t in ties))

    def test_tap_booleans_are_narrowed_by_their_implant(self):
        ties = {t["name"]: t for t in self.spec["ties"]}
        for name, _net in erc_supply.DECLARED_TIES:
            self.assertEqual(ties[name]["tap_layer"], "22/0")
            self.assertEqual(ties[name]["connect_to"], "Metal1")
            self.assertEqual(ties[name]["tap_requires"],
                             ["32/0"] if name.startswith("nwell_tap") else ["31/0"])
        for name, _net in erc_supply.DECLARED_TIES[:4]:
            self.assertEqual(ties[name]["well_layer"], "21/0")
        self.assertEqual(ties["pwell_tap"]["well_layer"], "204/0")
        self.assertIsNone(ties["substrate_tap"]["well_layer"])
        self.assertEqual(ties["substrate_tap"]["well_complement_of"], "21/0")
        # the digital wells are declared against the trunk spelling, the one
        # net this spec declares for that island, not the rail's `VDD`
        self.assertEqual(ties["nwell_tap_digital"]["net"], "vddd")
        self.assertEqual(ties["pwell_tap"]["net"], "vss")

    def test_nwell_entries_are_scoped_to_the_placed_regions(self):
        ties = {t["name"]: t for t in self.spec["ties"]}
        compose = json.loads(
            (REPO_ROOT / "layout" / "floorplan" / "reports" / "compose.json").read_text())
        placed = {b["id"]: b["bbox_um"] for b in compose["response"]["blocks"]}
        boxes = []
        for entry, block in (("nwell_tap_ring1", "ring1_ring"), ("nwell_tap_ring2", "ring2_ring"),
                             ("nwell_tap_combiner_sampler", "combiner_sampler_ring"),
                             ("nwell_tap_digital", "digital_ring")):
            b = placed[block]
            expected = [[round(b[k], 3) for k in ("x0", "y0", "x1", "y1")]]
            self.assertEqual(ties[entry]["well_requires_boxes"], expected, entry)
            self.assertNotIn("well_boxes", ties[entry])
            boxes.append(expected[0])
        for i, a in enumerate(boxes):  # disjoint: no well shape is selected twice
            for b in boxes[i + 1:]:
                self.assertFalse(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3], (a, b))


class FreshnessTests(unittest.TestCase):
    def setUp(self):
        self.report = json.loads(erc_supply.REPORT.read_text())

    def test_committed_report_is_current_and_clean(self):
        self.assertEqual(erc_supply.freshness_problems(), [])

    def test_changed_stream_is_stale(self):
        with tempfile.TemporaryDirectory() as tmp:
            gds = Path(tmp) / "s.gds"
            gds.write_bytes(erc_supply.GDS.read_bytes() + b"\0\0")
            problems = erc_supply.report_problems(self.report, gds=gds)
        self.assertTrue(any("input.content_hash" in p for p in problems), problems)

    def test_changed_spec_is_stale(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / "spec.json"
            spec.write_text(erc_supply.SPEC.read_text().replace('"vss"', '"vss" ', 1))
            problems = erc_supply.report_problems(self.report, spec=spec)
        self.assertTrue(any("spec.content_hash" in p for p in problems), problems)

    def test_findings_fail(self):
        bad = copy.deepcopy(self.report)
        bad["erc_status"] = "violations"
        bad["erc_finding_count"] = 1
        bad["erc_findings"] = [{"rule": "erc.supply_short"}]
        self.assertTrue(any("not clean" in p for p in erc_supply.report_problems(bad)))

    def test_zero_coverage_supply_fails(self):
        bad = copy.deepcopy(self.report)
        bad["erc_coverage"]["checked"] = [
            c for c in bad["erc_coverage"]["checked"] if '"vddd"' not in c]
        problems = erc_supply.report_problems(bad)
        self.assertTrue(any("'vddd'" in p and "coverage" in p for p in problems), problems)

    def test_skipped_coverage_fails(self):
        bad = copy.deepcopy(self.report)
        bad["erc_coverage"]["skipped"] = [{"id": "x", "reason": "y"}]
        self.assertTrue(any("skipped" in p for p in erc_supply.report_problems(bad)))

    def test_wrong_klt_version_fails(self):
        bad = copy.deepcopy(self.report)
        bad["provenance"]["klt_version"] = "0.9.1.dev3+gabc1234"  # not a tagged release
        self.assertTrue(any("klt_version" in p for p in erc_supply.report_problems(bad)))

    def test_disclosure_fails(self):
        bad = copy.deepcopy(self.report)
        bad["ties_disclosure"] = {"kind": "unexpressible", "reason": "stale"}
        self.assertTrue(any("ties_disclosure" in p for p in erc_supply.report_problems(bad)))

    def test_unchecked_tie_fails(self):
        bad = copy.deepcopy(self.report)
        bad["erc_coverage"]["checked"] = [
            c for c in bad["erc_coverage"]["checked"] if "nwell_tap_digital" not in c]
        problems = erc_supply.report_problems(bad)
        self.assertTrue(any("'nwell_tap_digital'" in p for p in problems), problems)

    def test_tie_flag_fails(self):
        bad = copy.deepcopy(self.report)
        bad["erc_coverage"]["missing_tie_checked"] = False
        self.assertTrue(any("missing_tie_checked" in p for p in erc_supply.report_problems(bad)))

    def test_reassigned_tie_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / "spec.json"
            spec.write_text(erc_supply.SPEC.read_text().replace('"net": "vddd"', '"net": "vdd"', 1))
            problems = erc_supply.report_problems(self.report, spec=spec)
        self.assertTrue(any("spec declares ties" in p for p in problems), problems)

    def test_missing_report_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            problems = erc_supply.freshness_problems(Path(tmp) / "absent.json")
        self.assertTrue(problems and "missing" in problems[0])

    def test_floorplan_check_path_fails_on_stale_report(self):
        with mock.patch.object(erc_supply, "freshness_problems",
                               return_value=["stale for the test"]):
            with mock.patch("builtins.print"):
                rc = floorplan.main([])
        self.assertEqual(rc, floorplan.EXIT_FAIL)

    def test_project_report_trims_but_keeps_supply_coverage(self):
        native = {
            "gates": [{"gate_id": "gate0"}], "coverage": {"scope": "antenna"},
            "gate_count": 1, "erc_findings": [], "erc_finding_count": 0,
            "erc_status": "clean",
            "erc_coverage": {"checked": ['erc.floating_gate:["gate0"]',
                                         'erc.net_connectivity:["vss"]'],
                             "skipped": []},
        }
        out = erc_supply.project_report(native)
        self.assertNotIn("gates", out)
        self.assertNotIn("coverage", out)
        self.assertEqual(out["erc_coverage"]["checked"], ['erc.net_connectivity:["vss"]'])
        self.assertEqual(out["erc_coverage"]["floating_gate_checked_count"], 1)
        self.assertEqual(native["erc_coverage"]["checked"][0], 'erc.floating_gate:["gate0"]')

    def test_project_report_gates_stub_keeps_an_empty_gates_key(self):
        native = {
            "gates": [{"gate_id": "gate0"}], "coverage": {"scope": "antenna"},
            "gate_count": 1, "erc_coverage": {"checked": [], "skipped": []},
        }
        out = erc_supply.project_report(native, gates_stub=True)
        self.assertEqual(out["gates"], [])
        self.assertEqual(out["gate_count"], 1)
        self.assertNotIn("coverage", out)
        self.assertIn("empty list", out["trimmed"]["gates"])


@unittest.skipUnless(_pinned_klt_available(),
                     "needs a release klt first on PATH")
class KltControlTests(unittest.TestCase):
    def _run(self, **kw) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            gds = str(Path(tmp) / "stand_in.gds")
            build_stand_in(gds, **kw)
            return run_erc_on(gds, spec=spec_without_ties(tmp))

    @staticmethod
    def _rules(result: dict) -> list:
        return sorted({(f["rule"], f.get("net")) for f in result["erc_findings"]})

    def test_baseline_is_clean_with_every_supply_computed(self):
        result = self._run()
        self.assertEqual(result["erc_status"], "clean", result["erc_findings"])
        checked = set(result["erc_coverage"]["checked"])
        for net in erc_supply.DECLARED_SUPPLIES:
            self.assertIn(f'erc.net_connectivity:["{net}"]', checked)

    def test_shared_vss_over_two_stacks_is_one_island(self):
        # the baseline's second vss stack is a distinct labelled pad joined
        # on Metal4: no finding means the shared net resolved to one island
        self.assertEqual(self._rules(self._run()), [])

    def test_opened_join_is_unconnected_net(self):
        # Via1 removed from the second vss stack: its Metal1-labelled pad is
        # no longer on the Metal4 strap, so `vss` resolves to two islands.
        rules = self._rules(self._run(drop_second_stack_via=35))
        self.assertEqual(rules, [("erc.unconnected_net", "vss")])

    def test_metal_bridge_between_distinct_supplies_is_supply_short(self):
        for span, shorted in (((1.9, 11.1), {"vddr1", "vddr2"}),
                              ((21.9, 31.1), {"vdd", "vddd"})):
            rules = self._rules(self._run(bridge=span))
            named = {n for r, n in rules if r == "erc.supply_short"}
            self.assertTrue(named and named <= shorted, rules)
            self.assertFalse([r for r, _ in rules if r != "erc.supply_short"], rules)

    def test_missing_trunk_label_is_not_a_pass(self):
        result = self._run(drop_label="vddd")
        self.assertEqual(result["erc_status"], "violations")
        self.assertIn(("erc.unconnected_net", "vddd"), self._rules(result))


@unittest.skipUnless(_pinned_klt_available(),
                     "needs a release klt first on PATH")
class KltTieControlTests(unittest.TestCase):
    """The committed spec, verbatim, on a stand-in drawn inside its own boxes."""

    def _run(self, **kw) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            gds = str(Path(tmp) / "tie_stand_in.gds")
            build_tie_stand_in(gds, **kw)
            return run_erc_on(gds)

    @staticmethod
    def _untied(result: dict) -> list:
        return sorted(f["layer"] for f in result["erc_findings"] if f["rule"] == "erc.missing_tie")

    def test_baseline_is_clean_with_every_tie_checked(self):
        result = self._run()
        self.assertEqual(result["erc_status"], "clean", result["erc_findings"])
        checked = set(result["erc_coverage"]["checked"])
        for name, _net in erc_supply.DECLARED_TIES:
            self.assertIn(f'erc.missing_tie:["{name}"]', checked)
        self.assertEqual(result["erc_coverage"]["skipped"], [])
        self.assertIsNone(result["ties_disclosure"])

    def test_well_without_its_tap_is_one_finding_on_its_own_entry(self):
        result = self._run(drop_tap="ring2")
        self.assertEqual(result["erc_status"], "violations")
        self.assertEqual(self._untied(result), ["nwell_tap_ring2"])
        self.assertEqual([f["rule"] for f in result["erc_findings"]], ["erc.missing_tie"])

    def test_well_on_an_undeclared_spelling_is_not_tied_to_the_declared_net(self):
        result = self._run(alias=("digital", "VDD"))
        self.assertEqual(self._untied(result), ["nwell_tap_digital"])
        self.assertEqual(len(result["erc_findings"]), 1)

    def test_both_p_taps_removed_fails_both_p_bodies(self):
        result = self._run(drop_p_taps=True)
        self.assertEqual(self._untied(result), ["pwell_tap", "substrate_tap"])
        self.assertEqual(len(result["erc_findings"]), 2)

    def test_an_untied_well_outside_every_box_is_graded_by_no_entry(self):
        # The limit of a box-scoped partition: only the four boxes' wells are
        # asked for a tap, so coverage of the whole layer is the caller's to
        # re-verify (README, "Re-verify the boxes").
        result = self._run(stray_well=True)
        self.assertEqual(result["erc_status"], "clean", result["erc_findings"])


if __name__ == "__main__":
    unittest.main()
