#!/usr/bin/env python3
"""Tests for `layout/analog/check_combiner_sampler_well_boxes.py` (issue #1209).

Three groups:

* stdlib only, no klayout: the committed spec is read the way the driver
  reads it (one `substrate_tap` tie by name, 22 boxes, the layers it
  declares), and the box-list arithmetic that needs no geometry (validation,
  rounding to the database unit, the pairwise interior test) is held to
  hand-computed cases -- including the duplicate-box control.
* the committed stream (needs the `klayout` Python module, skipped without
  it): `--check` passes on the committed GDS and spec, and the derivation
  reproduces the figures `layout/analog/README.md` states.
* scratch inputs (same gate): scratch copies of the committed spec -- a
  dropped box, a duplicate box, the device-free pocket included -- and a
  scratch stream whose complement bears Comp in zero or two polygons, each
  of which must fail `--check` with a diagnostic.
"""

from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
import runpy
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
runpy.run_path(str(ROOT / "sim/tools/repo_bootstrap.py"), run_name="__repo_bootstrap__")
from sim.tools.pathload import load_module_from_path

ANALOG = ROOT / "layout" / "analog"
cw = load_module_from_path(
    "check_combiner_sampler_well_boxes", ANALOG / "check_combiner_sampler_well_boxes.py"
)

SPEC = json.loads(cw.DEFAULT_SPEC.read_text())
TIE = SPEC["ties"][1]
DBU = 0.001
POCKET_UM = [36.13, -0.93, 42.39, 0.31]
db = cw._load_klayout()


def _main(*argv):
    """Run the driver's CLI in-process; `(rc, stdout, stderr)`."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = cw.main(list(argv))
    return rc, out.getvalue(), err.getvalue()


class CommittedSpecTests(unittest.TestCase):
    def test_one_substrate_tap_tie_declares_the_boxes(self):
        tie = cw.substrate_tie(SPEC)
        self.assertIs(tie, TIE)
        self.assertIsNone(tie["well_layer"])
        self.assertEqual(len(tie["well_boxes"]), 22)

    def test_substrate_tap_is_found_by_name_not_by_position(self):
        self.assertIs(cw.substrate_tie({"ties": [TIE]}), TIE)

    def test_missing_or_duplicated_substrate_tap_is_an_error(self):
        other = dict(TIE, name="other")
        for ties in ([], [other], [TIE, dict(TIE)]):
            with self.subTest(ties=len(ties)), self.assertRaises(cw.CheckError):
                cw.substrate_tie({"ties": ties})

    def test_layers_are_read_from_the_spec(self):
        self.assertEqual(cw.declared_layers(SPEC), ((21, 0), (22, 0)))

    def test_layers_need_one_drawn_well_and_a_tap_layer(self):
        other = dict(TIE, name="other")
        for spec in (
            {"ties": [TIE]},
            {"ties": [TIE, other]},
            {"ties": [TIE, dict(other, well_layer="21/0"), dict(other, well_layer="204/0")]},
            {"ties": [dict(TIE, tap_layer="22"), dict(TIE, name="nwell_tap", well_layer="21/0")]},
        ):
            with self.subTest(ties=spec["ties"]), self.assertRaises(cw.CheckError):
                cw.declared_layers(spec)

    def test_ties_must_be_a_list_of_objects(self):
        for spec in ({"ties": "x"}, {"ties": [TIE, "x"]}, {}):
            with self.subTest(spec=spec), self.assertRaises(cw.CheckError):
                cw.substrate_tie(spec)

    def test_boxes_round_to_the_stream_database_unit(self):
        boxes = cw.parse_boxes(TIE, DBU)
        self.assertEqual(len(boxes), 22)
        self.assertEqual(boxes[0], (-500, -930, 35190, 1390))
        self.assertEqual(boxes[-1], (-500, 2330, 297740, 15950))
        self.assertTrue(all(left < right and bottom < top for left, bottom, right, top in boxes))

    def test_committed_boxes_have_disjoint_interiors(self):
        self.assertEqual(cw.overlapping_pairs(cw.parse_boxes(TIE, DBU)), [])

    def test_duplicate_in_the_committed_list_is_caught_by_the_arithmetic_alone(self):
        raw = copy.deepcopy(TIE["well_boxes"])
        raw.insert(7, list(raw[7]))
        boxes = cw.parse_boxes(dict(TIE, well_boxes=raw), DBU)
        self.assertEqual(len(boxes), 23)
        self.assertEqual(cw.overlapping_pairs(boxes), [(7, 8)])


class BoxListTests(unittest.TestCase):
    GOOD = [0, 0, 10, 10]

    def test_rounding_is_to_the_nearest_database_unit(self):
        self.assertEqual(
            cw.parse_boxes({"well_boxes": [[-0.93, 0.31, 42.39, 1.47]]}, DBU),
            [(-930, 310, 42390, 1470)],
        )

    def test_malformed_entries_are_rejected(self):
        for entry in (
            "0 0 1 1", [0, 0, 1], [0, 0, 1, 1, 1], [True, 0, 1, 1], ["0", 0, 1, 1],
            [float("nan"), 0, 1, 1], [float("inf"), 0, 1, 1], None, 5,
        ):
            with self.subTest(entry=entry), self.assertRaises(cw.CheckError):
                cw.parse_boxes({"well_boxes": [self.GOOD, entry]}, DBU)

    def test_inverted_degenerate_and_sub_unit_boxes_are_rejected(self):
        for entry in (
            [10, 0, 0, 10], [0, 10, 10, 0], [0, 0, 0, 10], [0, 0, 10, 0],
            [0, 0, 0.0004, 10], [-0.0004, 0, 0.0004, 10],
        ):
            with self.subTest(entry=entry), self.assertRaises(cw.CheckError):
                cw.parse_boxes({"well_boxes": [self.GOOD, entry]}, DBU)

    def test_integer_coordinates_are_accepted(self):
        self.assertEqual(cw.parse_boxes({"well_boxes": [[0, 0, 10, 10]]}, DBU), [(0, 0, 10000, 10000)])

    def test_missing_or_empty_box_list_is_an_error(self):
        for tie in ({}, {"well_boxes": None}, {"well_boxes": []}, {"well_boxes": "0 0 1 1"}):
            with self.subTest(tie=tie), self.assertRaises(cw.CheckError):
                cw.parse_boxes(tie, DBU)


class OverlappingPairsTests(unittest.TestCase):
    def test_touching_edges_and_corners_are_disjoint(self):
        a = (0, 0, 10, 10)
        for b in ((10, 0, 20, 10), (0, 10, 10, 20), (10, 10, 20, 20), (-10, 2, 0, 4)):
            with self.subTest(b=b):
                self.assertEqual(cw.overlapping_pairs([a, b]), [])

    def test_duplicate_inside_and_partly_overlapping_boxes_overlap(self):
        a = (0, 0, 10, 10)
        for b in (a, (1, 1, 2, 2), (5, 0, 15, 10), (-5, -5, 1, 1)):
            with self.subTest(b=b):
                self.assertEqual(cw.overlapping_pairs([a, b]), [(0, 1)])

    def test_every_overlapping_pair_is_named(self):
        boxes = [(0, 0, 10, 10), (5, 0, 15, 10), (12, 0, 20, 10), (30, 0, 40, 10)]
        self.assertEqual(cw.overlapping_pairs(boxes), [(0, 1), (1, 2)])
        self.assertEqual(cw.overlapping_pairs([]), [])


@unittest.skipIf(db is None, "klayout Python module not installed")
class CommittedStreamTests(unittest.TestCase):
    def test_check_passes_on_the_committed_gds_and_spec(self):
        rc, out, err = _main("--check", "--require-tools")
        self.assertEqual((rc, err), (0, ""))
        self.assertIn("boxes: 22", out)
        self.assertIn("sha256 " + hashlib.sha256(cw.DEFAULT_GDS.read_bytes()).hexdigest(), out)
        self.assertIn("sha256 " + hashlib.sha256(cw.DEFAULT_SPEC.read_bytes()).hexdigest(), out)

    def test_derivation_reproduces_the_readme_figures(self):
        nwell, comp = cw.declared_layers(SPEC)
        derived = cw.derive(db, cw.DEFAULT_GDS, "combiner_sampler", nwell, comp)
        um = derived["dbu"]
        self.assertEqual((len(derived["bearing"]), len(derived["excluded"])), (1, 1))
        box = derived["excluded"][0].bbox()
        self.assertEqual([round(v * um, 2) for v in (box.left, box.bottom, box.right, box.top)], POCKET_UM)
        self.assertAlmostEqual(derived["excluded"][0].area() * um * um, 7.7624, places=4)
        self.assertAlmostEqual(derived["bearing"][0].area() * um * um, 4888.5876, places=4)
        self.assertEqual(
            (derived["substrate"].count(), round(derived["substrate"].area() * um * um, 4)),
            (64, 46.7104),
        )


@unittest.skipIf(db is None, "klayout Python module not installed")
class ScratchInputTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def _check(self, gds, spec, top="combiner_sampler"):
        path = self.dir / "spec.json"
        path.write_text(json.dumps(spec))
        return _main("--check", "--gds", str(gds), "--top", top, "--spec", str(path))

    def _mutated(self, mutate):
        spec = copy.deepcopy(SPEC)
        mutate(spec["ties"][1]["well_boxes"])
        return spec

    def test_dropped_box_fails(self):
        for label, mutate in (
            ("first", lambda b: b.pop(0)),
            ("middle", lambda b: b.pop(11)),
            ("last", lambda b: b.pop()),
        ):
            with self.subTest(box=label):
                rc, _, err = self._check(cw.DEFAULT_GDS, self._mutated(mutate))
                self.assertEqual(rc, 1)
                self.assertIn("uncovered", err)
                self.assertNotIn("would fail", err)

    def test_duplicate_box_fails(self):
        rc, _, err = self._check(cw.DEFAULT_GDS, self._mutated(lambda b: b.insert(7, list(b[7]))))
        self.assertEqual(rc, 1)
        self.assertIn("well_boxes[7] and well_boxes[8] share interior area", err)
        self.assertIn("box areas sum to", err)
        self.assertNotIn("uncovered", err)

    def test_including_the_device_free_pocket_fails(self):
        rc, _, err = self._check(cw.DEFAULT_GDS, self._mutated(lambda b: b.append(POCKET_UM)))
        self.assertEqual(rc, 1)
        self.assertIn("7.7624 um^2 outside the Comp-bearing polygon", err)
        self.assertNotIn("uncovered", err)

    def test_report_mode_prints_the_problem_but_exits_zero(self):
        spec = self._mutated(lambda b: b.pop())
        path = self.dir / "spec.json"
        path.write_text(json.dumps(spec))
        rc, _, err = _main("--gds", str(cw.DEFAULT_GDS), "--spec", str(path))
        self.assertEqual(rc, 0)
        self.assertIn("would fail --check", err)
        self.assertIn("uncovered", err)

    def test_missing_inputs_are_an_error_not_a_traceback(self):
        for gds, spec in ((self.dir / "absent.gds", SPEC), (cw.DEFAULT_GDS, {"ties": "x"})):
            with self.subTest(gds=gds.name, spec=spec):
                rc, _, err = self._check(gds, spec)
                self.assertEqual(rc, 1)
                self.assertTrue(err.startswith(cw.TOOL + ": "))

    def test_unknown_top_cell_is_an_error(self):
        rc, _, err = self._check(cw.DEFAULT_GDS, SPEC, top="not_a_cell")
        self.assertEqual((rc, "not in" in err), (1, True))

    def _stream(self, name: str, *, strip_comp: bool, pocket_comp: bool) -> Path:
        """A 30 x 10 um cell whose Nwell forms a U open to the bottom edge.

        The extent is drawn on a layer the driver does not read, so the top
        cell's bounding box is defined. Nwell (21/0): bars x 5-10 and 20-25
        for y 0-8, joined by a bar x 5-25 for y 6-8. Its complement in the
        extent is one connected polygon (both sides and above the U) and a
        pocket at (10, 0)-(20, 6) um, enclosed by Nwell on three sides and by
        the cell edge below. `strip_comp` draws Comp in the left strip;
        `pocket_comp` draws Comp in the pocket.
        """
        ly = db.Layout()
        ly.dbu = DBU
        top = ly.create_cell("fixture")

        def box(layer, left, bottom, right, top_um):
            top.shapes(ly.layer(*layer)).insert(db.Box(left, bottom, right, top_um))

        box((99, 0), 0, 0, 30000, 10000)
        box((21, 0), 5000, 0, 10000, 8000)
        box((21, 0), 20000, 0, 25000, 8000)
        box((21, 0), 5000, 6000, 25000, 8000)
        if strip_comp:
            box((22, 0), 1000, 1000, 3000, 2000)
        if pocket_comp:
            box((22, 0), 12000, 1000, 14000, 2000)
        path = self.dir / f"{name}.gds"
        ly.write(str(path))
        return path

    @staticmethod
    def _spec(boxes):
        return {
            "ties": [
                {"name": "nwell_tap", "well_layer": "21/0", "tap_layer": "22/0"},
                {"name": "substrate_tap", "well_layer": None, "well_boxes": boxes, "tap_layer": "22/0"},
            ]
        }

    BEARING = [[0, 0, 5, 10], [5, 8, 25, 10], [25, 0, 30, 10]]

    def test_synthetic_stream_passes_with_the_bearing_polygon_as_boxes(self):
        gds = self._stream("one", strip_comp=True, pocket_comp=False)
        rc, out, err = self._check(gds, self._spec(self.BEARING), top="fixture")
        self.assertEqual((rc, err), (0, ""))
        self.assertIn("complement polygons: 2 (1 bearing Comp outside Nwell, 1 without)", out)

    def test_synthetic_stream_fails_when_a_strip_of_the_polygon_is_dropped(self):
        gds = self._stream("one", strip_comp=True, pocket_comp=False)
        rc, _, err = self._check(gds, self._spec(self.BEARING[:2]), top="fixture")
        self.assertEqual(rc, 1)
        self.assertIn("50.0 um^2 of the Comp-bearing polygon", err)

    def test_zero_comp_bearing_polygons_fail(self):
        gds = self._stream("none", strip_comp=False, pocket_comp=False)
        rc, out, err = self._check(gds, self._spec(self.BEARING), top="fixture")
        self.assertEqual(rc, 1)
        self.assertIn("0 polygons of the Nwell complement bear Comp outside Nwell", err)

    def test_two_comp_bearing_polygons_fail(self):
        gds = self._stream("two", strip_comp=True, pocket_comp=True)
        rc, out, err = self._check(gds, self._spec(self.BEARING + [[10, 0, 20, 6]]), top="fixture")
        self.assertEqual(rc, 1)
        self.assertIn("2 polygons of the Nwell complement bear Comp outside Nwell", err)
        self.assertNotIn("uncovered", err)


if __name__ == "__main__":
    unittest.main()
