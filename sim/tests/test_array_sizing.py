#!/usr/bin/env python3
"""Unit tests for ``sim/tools/array_sizing.py`` (issue #357).

``array_sizing.py --check`` guards DR-0007 §2's sizing inequality and the
stated jitter-energy constant (DR-0011-raw-rate-at-the-measured-starved-cell-
jitter-energy §2's 7.32, issue #491). ``npm run check:spec`` shows it passes
against today's corpus; these tests show it *fails* when it should, on small
synthetic record sets in a temporary directory (``RECORDS`` is patched; the
design netlist ring count and the re-derivation of ``a`` are patched too, so no
committed record, netlist or ngspice is involved).

Three parts: the arithmetic against hand-computed values; ``main`` against a
synthetic corpus -- ``main(["--check"])`` returning non-zero on a violating set
and zero on a satisfying one, and the report sections those runs print; and the
stated constant and default rate held to the accepted decision, including
that the re-derivation reads the starved cell's binding-corner asymptotic
constant rather than the plain cell, a mean or a lag-1 figure.
"""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

SIM_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(SIM_DIR / "tools"))

import array_sizing as sizing  # noqa: E402
import jitter_energy_law  # noqa: E402
import starved_cell_jitter_energy  # noqa: E402

KT_300 = sizing.KB * 300.15  # 27 degC


def array_record_text(*, period: float, temp_c: float = 27.0, vdd: float = 3.3,
                      i_ring: float = 1.0e-4, rings: int = 2) -> str:
    bullets = {}
    for i in range(1, rings + 1):
        bullets[f"period_r{i}"] = period
        bullets[f"i_r{i}_a"] = -i_ring  # supply current is recorded negative
    bullets.update(
        i_tree_a=-2.0e-5, e_cycle_r1_j=1.0e-12, c_eff_node_r1_f=1.0e-14,
        ring_swing_v=3.2, xo_swing_v=3.3, xo_trans_per_s=1.0e8,
    )
    body = "\n".join(f"- `{k}`: {v!r}" for k, v in bullets.items())
    return (
        "---\nstatus: valid\ncorner:\n  process: tt\n"
        f"  voltage: {vdd}\n  temperature: {temp_c}\n---\n\n## Result\n\n{body}\n"
    )


def bullet_record_text(bullets: dict[str, float]) -> str:
    """A tt/27/3.30 record carrying only ``bullets``."""
    body = "\n".join(f"- `{k}`: {v!r}" for k, v in bullets.items())
    return (
        "---\nstatus: valid\ncorner:\n  process: tt\n"
        f"  voltage: 3.3\n  temperature: 27\n---\n\n## Result\n\n{body}\n"
    )


def fake_point(corner: str, stem: str):
    return SimpleNamespace(rec=SimpleNamespace(corner=corner, stem=stem))


class DedupeByCornerTests(unittest.TestCase):
    def test_distinct_corners_are_all_kept(self) -> None:
        pts = [fake_point("tt/27/3.30", "x-ro-array-core-power-01"),
               fake_point("ss/125/2.97", "x-ro-array-core-power-02")]
        self.assertEqual(sizing.dedupe_by_corner(pts), pts)

    def test_full_grid_family_wins_regardless_of_order(self) -> None:
        power = fake_point("tt/27/3.30", "x-ro-array-core-power-01")
        pvtq = fake_point("tt/27/3.30", "x-ro-array-core-pvt-q-01")
        self.assertEqual(sizing.dedupe_by_corner([power, pvtq]), [pvtq])
        self.assertEqual(sizing.dedupe_by_corner([pvtq, power]), [pvtq])

    def test_same_family_duplicate_keeps_the_first(self) -> None:
        a = fake_point("tt/27/3.30", "x-ro-array-core-power-01")
        b = fake_point("tt/27/3.30", "x-ro-array-core-power-02")
        self.assertEqual(sizing.dedupe_by_corner([a, b]), [a])


class ArrayPointArithmeticTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def point(self, text: str, a: float = sizing.A_JITTER_ENERGY):
        path = self.root / "2026-01-01-ro-array-core-power-01.md"
        # Records must carry a lifecycle status (#425).
        path.write_text(text)
        return sizing.ArrayPoint(sizing.Record(path), a=a)

    def test_ring_count_and_powers_are_read_off_the_record(self) -> None:
        p = self.point(array_record_text(period=1.0e-9, rings=3))
        self.assertEqual(p.n, 3)
        self.assertEqual(p.currents, [1.0e-4] * 3)  # magnitudes
        self.assertAlmostEqual(p.p_rings / (3 * 1.0e-4 * 3.3), 1.0)
        self.assertAlmostEqual(p.p_total / (p.p_rings + 2.0e-5 * 3.3), 1.0)

    def test_g_matches_hand_computation(self) -> None:
        # Per ring: a * kT / P / T0^2, with P = 1e-4 A * 3.3 V and T0 = 1 ns.
        p = self.point(array_record_text(period=1.0e-9, rings=2), a=2.0)
        per_ring = 2.0 * KT_300 / (1.0e-4 * 3.3) / (1.0e-9) ** 2
        self.assertAlmostEqual(p.g / (2 * per_ring), 1.0)

    def test_q_array_and_max_rate(self) -> None:
        p = self.point(array_record_text(period=1.0e-9, rings=2))
        self.assertAlmostEqual(p.q_array(500.0), p.g / 500.0)
        # R_max is where Q_array(1/R) == M * Q_H0.
        self.assertAlmostEqual(
            p.q_array(p.max_rate_bps()) / (sizing.MARGIN_M * sizing.Q_H0), 1.0
        )

    def test_corner_label_and_kelvin(self) -> None:
        p = self.point(array_record_text(period=1.0e-9, temp_c=-40.0, vdd=2.97))
        self.assertEqual(p.rec.corner, "tt/-40/2.97")
        self.assertAlmostEqual(p.rec.temp_k, 233.15)


class CheckGateTests(unittest.TestCase):
    """``main`` against a synthetic corpus: shipped array = 2 rings."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.patch(sizing, "RECORDS", self.root)
        self.patch(sizing, "shipped_ring_count", lambda: 2)
        self.set_derived(sizing.A_JITTER_ENERGY)

    def patch(self, obj, name, value) -> None:
        p = mock.patch.object(obj, name, value)
        p.start()
        self.addCleanup(p.stop)

    def set_derived(self, a: float | None, *, others: dict[str, float] | None = None) -> None:
        if a is None:
            result = (None, "could not be re-derived: synthetic")
        else:
            by_corner = {starved_cell_jitter_energy.SIZING_CONSTANT_CORNER: a, **(others or {})}
            sel = starved_cell_jitter_energy.SizingConstant(
                a, starved_cell_jitter_energy.SIZING_CONSTANT_CORNER, "synthetic", by_corner)
            result = (sel, "synthetic")
        self.patch(sizing, "derived_sizing_constant", lambda: result)

    def write(self, name: str, text: str) -> None:
        (self.root / name).write_text(text)

    def run_main(self, *args: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = sizing.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_check_passes_when_inequality_holds_at_every_corner(self) -> None:
        # g ~ 45, so Q_array(500 bps) ~ 0.09 >> M * Q_H0 = 6e-3.
        self.write("2026-01-01-ro-array-core-power-01.md", array_record_text(period=1.0e-9))
        self.write("2026-01-01-ro-array-core-pvt-q-01.md",
                   array_record_text(period=1.0e-9, temp_c=125.0, vdd=2.97))
        code, out, _ = self.run_main("--check")
        self.assertEqual(code, 0)
        self.assertIn("OK", out)

    def test_check_fails_when_one_corner_violates_the_inequality(self) -> None:
        self.write("2026-01-01-ro-array-core-power-01.md", array_record_text(period=1.0e-9))
        # A slow ring at another corner: g ~ 0.45, Q_array ~ 9e-4 < 6e-3.
        self.write("2026-01-01-ro-array-core-pvt-q-01.md",
                   array_record_text(period=1.0e-8, temp_c=125.0, vdd=2.97))
        code, _, err = self.run_main("--check")
        self.assertEqual(code, 1)
        self.assertIn("tt/125/2.97", err)

    def test_check_depends_on_the_rate(self) -> None:
        self.write("2026-01-01-ro-array-core-power-01.md", array_record_text(period=1.0e-9))
        self.assertEqual(self.run_main("--check", "--rate", "500")[0], 0)
        self.assertEqual(self.run_main("--check", "--rate", "1e6")[0], 1)

    def test_default_rate_is_the_ratified_row_and_matches_explicit_2000(self) -> None:
        self.write("2026-01-01-ro-array-core-power-01.md", array_record_text(period=1.0e-9))
        code_d, out_d, _ = self.run_main("--check")
        code_e, out_e, _ = self.run_main("--check", "--rate", "2000")
        self.assertEqual((code_d, code_e), (0, 0))
        self.assertEqual(out_d, out_e)
        self.assertIn("2000 bps", out_d)
        self.assertIn("the ratified Raw rate row", out_d)
        self.assertNotIn("OVERRIDDEN", out_d)

    def test_rate_override_is_labelled(self) -> None:
        self.write("2026-01-01-ro-array-core-power-01.md", array_record_text(period=1.0e-9))
        code, out, _ = self.run_main("--rate", "500")
        self.assertEqual(code, 0)
        self.assertIn("OVERRIDDEN via --rate", out)

    def test_constant_override_is_labelled(self) -> None:
        self.write("2026-01-01-ro-array-core-power-01.md", array_record_text(period=1.0e-9))
        code, out, err = self.run_main("--a", "1.79")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("sizing constant a = 1.79  <-- OVERRIDDEN via --a (0.24x the stated 7.32). "
                      "Nothing published is quoted at this value.", out)
        self.assertNotIn("OVERRIDDEN via --rate", out)
        self.assertNotIn("OK:", out)

    def test_sanity_table_lists_each_record_paired_with_a_noise_corner(self) -> None:
        self.write("2026-01-01-ro-array-core-power-01.md", array_record_text(period=1.0e-9))
        self.write("2026-01-01-rostage-noise-01.md",
                   bullet_record_text({"inoise_dens_1g": 2.0e-8}))
        self.write("2026-01-01-ro-array-sanity-jitter-01.md",
                   bullet_record_text({"period_r1": 1.0e-9, "sigma_r1_1": 1.0e-10,
                                       "i_r1_a": -1.0e-4}))
        code, out, _ = self.run_main("--check")
        self.assertEqual(code, 0)
        self.assertIn("jitter-energy law checked against the transient-noise array records:\n"
                      "  2026-01-01-ro-array-sanity-jitter-01: kappa^2 measured 4.0000e-11 s, "
                      "from the law 9.1922e-17 s, ratio 435152.24x", out)
        self.assertNotIn("no ro-array-sanity-jitter records", out)

    def test_sanity_placeholder_is_printed_without_a_paired_noise_corner(self) -> None:
        self.write("2026-01-01-ro-array-core-power-01.md", array_record_text(period=1.0e-9))
        self.write("2026-01-01-ro-array-sanity-jitter-01.md",
                   bullet_record_text({"period_r1": 1.0e-9, "sigma_r1_1": 1.0e-10,
                                       "i_r1_a": -1.0e-4}))
        code, out, _ = self.run_main("--check")
        self.assertEqual(code, 0)
        self.assertIn("(no ro-array-sanity-jitter records paired with a rostage-noise corner yet)",
                      out)
        self.assertNotIn("kappa^2 measured", out)

    def test_impossible_rate_or_constant_is_rejected(self) -> None:
        self.write("2026-01-01-ro-array-core-power-01.md", array_record_text(period=1.0e-9))
        for args in (("--rate", "0"), ("--rate", "-5"), ("--rate", "nan"),
                     ("--rate", "inf"), ("--a", "0"), ("--a", "nan")):
            with self.subTest(args=args), self.assertRaises(SystemExit) as ctx:
                with contextlib.redirect_stderr(io.StringIO()):
                    sizing.main(list(args))
            self.assertEqual(ctx.exception.code, 2)

    def test_rate_above_the_edge_fails_visibly(self) -> None:
        # g ~ 45 per second of T_s: R_max = g / 6e-3 ~ 7.5 kbps for this set.
        self.write("2026-01-01-ro-array-core-power-01.md", array_record_text(period=1.0e-9))
        code, _, err = self.run_main("--check", "--rate", "1e5")
        self.assertEqual(code, 1)
        self.assertIn("Q_array", err)

    def test_check_fails_when_stated_constant_drifts_from_derivation(self) -> None:
        self.write("2026-01-01-ro-array-core-power-01.md", array_record_text(period=1.0e-9))
        self.set_derived(sizing.A_JITTER_ENERGY * (1 + 2 * sizing.A_TOLERANCE))
        code, _, err = self.run_main("--check")
        self.assertEqual(code, 1)
        self.assertIn("drifted", err)

    def test_check_tolerates_drift_within_tolerance(self) -> None:
        self.write("2026-01-01-ro-array-core-power-01.md", array_record_text(period=1.0e-9))
        self.set_derived(sizing.A_JITTER_ENERGY * (1 + sizing.A_TOLERANCE / 2))
        self.assertEqual(self.run_main("--check")[0], 0)

    def test_check_fails_on_rounded_constant_drift(self) -> None:
        # A derivation that rounds to a different stated value (7.4, 7.2) is
        # outside the 1 % tolerance; only the 3-s.f. rounding of 7.322 passes.
        self.write("2026-01-01-ro-array-core-power-01.md", array_record_text(period=1.0e-9))
        for derived in (7.40, 7.24):
            with self.subTest(derived=derived):
                self.set_derived(derived)
                self.assertEqual(self.run_main("--check")[0], 1)
        self.set_derived(7.322)
        self.assertEqual(self.run_main("--check")[0], 0)

    def test_check_rejects_every_wrong_estimator(self) -> None:
        # Hold the stated 7.32 against what each rejected alternative would
        # derive: the three-corner asymptotic mean, the lag-1 figures, the
        # next corner's asymptotic value, and the plain cell.
        self.write("2026-01-01-ro-array-core-power-01.md", array_record_text(period=1.0e-9))
        for name, wrong in (("asymptotic mean", 11.768), ("lag-1 mean", 24.843),
                            ("lag-1 at the corner", 21.392),
                            ("tt asymptotic", 10.874), ("plain cell", 1.792)):
            with self.subTest(name=name):
                self.set_derived(wrong)
                code, _, err = self.run_main("--check")
                self.assertEqual(code, 1)
                self.assertIn("drifted", err)

    def test_check_fails_when_selected_corner_is_not_the_smallest(self) -> None:
        self.write("2026-01-01-ro-array-core-power-01.md", array_record_text(period=1.0e-9))
        self.set_derived(sizing.A_JITTER_ENERGY, others={"ss/125/3.63": 6.0})
        code, _, err = self.run_main("--check")
        self.assertEqual(code, 1)
        self.assertIn("no longer the smallest", err)
        self.assertIn("ss/125/3.63", err)

    def test_check_fails_when_derivation_cannot_run(self) -> None:
        self.write("2026-01-01-ro-array-core-power-01.md", array_record_text(period=1.0e-9))
        self.set_derived(None)
        code, _, err = self.run_main("--check")
        self.assertEqual(code, 2)
        self.assertIn("FAIL", err)

    def test_unpatched_derivation_failure_is_reported_not_swallowed(self) -> None:
        # Restore the real derived_sizing_constant, but give the starved-cell
        # derivation an empty corpus: missing evidence fails closed.
        self.patch(sizing, "derived_sizing_constant", self._real_derived)
        self.write("2026-01-01-ro-array-core-power-01.md", array_record_text(period=1.0e-9))
        empty = tempfile.TemporaryDirectory()
        self.addCleanup(empty.cleanup)
        with mock.patch.object(starved_cell_jitter_energy, "RECORDS", Path(empty.name)):
            value, note = sizing.derived_sizing_constant()
            code, _, err = self.run_main("--check")
        self.assertIsNone(value)
        self.assertIn("could not be re-derived", note)
        self.assertEqual(code, 2)
        self.assertIn("FAIL", err)

    def test_derivation_does_not_consult_the_plain_cell_law(self) -> None:
        # An empty plain-cell corpus must not affect the sizing derivation.
        empty = tempfile.TemporaryDirectory()
        self.addCleanup(empty.cleanup)
        with mock.patch.object(jitter_energy_law, "RECORDS", Path(empty.name)):
            sel, _note = self._real_derived()
        self.assertIsNotNone(sel)
        self.assertEqual(sel.corner, "ss/-40/3.63")

    _real_derived = staticmethod(sizing.derived_sizing_constant)

    def test_check_rejects_an_overridden_constant(self) -> None:
        self.write("2026-01-01-ro-array-core-power-01.md", array_record_text(period=1.0e-9))
        self.assertEqual(self.run_main("--check", "--a", "3.0")[0], 2)

    def test_records_of_a_different_array_size_are_excluded(self) -> None:
        # Only a 3-ring record exists; the shipped array has 2 rings.
        self.write("2026-01-01-ro-array-core-power-01.md",
                   array_record_text(period=1.0e-9, rings=3))
        code, _, err = self.run_main("--check")
        self.assertEqual(code, 2)
        self.assertIn("no record measures the shipped 2-ring array", err)

    def test_other_array_sizes_are_listed_in_the_report(self) -> None:
        self.write("2026-01-01-ro-array-core-power-01.md", array_record_text(period=1.0e-9))
        self.write("2026-01-01-ro-array-core-pvt-q-01.md",
                   array_record_text(period=1.0e-9, rings=3, temp_c=125.0, vdd=2.97))
        self.write("2026-01-01-ro-array-core-power-03.md",
                   array_record_text(period=1.0e-9, rings=4, temp_c=-40.0))
        code, out, _ = self.run_main("--check")
        self.assertEqual(code, 0)
        self.assertIn("(2 record(s) measure a different array size than the 2-ring cell in "
                      "design/ and are excluded: 3-ring, 4-ring)", out)

    def test_no_records_is_an_error(self) -> None:
        self.assertEqual(self.run_main("--check")[0], 2)

    def test_variant_testbench_records_are_not_read_as_shipped(self) -> None:
        # A -BUFFERED variant slug must not match the shipped-array glob, even
        # though its numbers would violate the inequality.
        self.write("2026-01-01-ro-array-core-power-01.md", array_record_text(period=1.0e-9))
        self.write("2026-01-01-ro-array-core-power-BUFFERED-01.md",
                   array_record_text(period=1.0e-7, temp_c=125.0))
        self.assertEqual(self.run_main("--check")[0], 0)


class StatedValuesTests(unittest.TestCase):
    """The stated constant and default rate are the accepted decision's."""

    def test_stated_constant_and_rate(self) -> None:
        self.assertEqual(sizing.A_JITTER_ENERGY, 7.32)
        self.assertEqual(sizing.RAW_RATE_BPS, 2000.0)
        self.assertEqual(sizing.A_PLAIN_CELL, 1.79)

    def test_tolerance_covers_rounding_but_not_the_nearest_wrong_estimator(self) -> None:
        rounding = 0.005 / sizing.A_JITTER_ENERGY  # half a unit in the 3rd s.f.
        nearest_wrong = (10.874 - sizing.A_JITTER_ENERGY) / sizing.A_JITTER_ENERGY
        self.assertGreater(sizing.A_TOLERANCE, rounding)
        self.assertLess(sizing.A_TOLERANCE, nearest_wrong / 10)

    def test_committed_records_derive_the_stated_constant(self) -> None:
        sel, _note = sizing.derived_sizing_constant()
        self.assertIsNotNone(sel)
        self.assertEqual(sel.corner, "ss/-40/3.63")
        self.assertLessEqual(abs(sel.value - sizing.A_JITTER_ENERGY) / sizing.A_JITTER_ENERGY,
                             sizing.A_TOLERANCE)
        self.assertTrue(sel.is_smallest)


if __name__ == "__main__":
    unittest.main()
