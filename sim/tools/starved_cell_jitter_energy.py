#!/usr/bin/env python3
"""Derive the jitter-energy invariant ``a`` for the SHIPPED starved delay cell.

    python3 sim/tools/starved_cell_jitter_energy.py          # the table
    python3 sim/tools/starved_cell_jitter_energy.py --check   # gate the method

Like ``sim/tools/jitter_energy_law.py`` this is a *derivation*, not a
simulation: it reads only records already committed under ``sim/records/`` and
does arithmetic on them. It needs neither ngspice nor the PDK, and it writes
nothing.

Why it exists (issue #46)
-------------------------
DR-0010's rate row rests on

    a  =  kappa^2 * P_ring / (k_B * T)   =   1.79 +/- 0.14              (*)

fitted by ``jitter_energy_law.py`` to a **plain, unstarved** 5-stage inverter
ring over the 27-point candidate-A grid. The cell this project ships is a
minimum-width, series-**starved** inverter, and DR-0010 names the gap between
the two as its own largest open risk. This script closes the arithmetic half of
that gap: it evaluates the same ``a`` for the starved cell, from the long-window
transient-noise records ``sim/tb/ro-ring5-starved-jitter-long/`` produces, and
states the ratio to ``(*)``.

The two things it checks about the *method*, not the circuit
------------------------------------------------------------
The measurement this family stands beside
(``sim/records/2026-08-01-ro-array-sanity-jitter-01.md``) produced a plausible
looking ``sigma`` that is not jitter at all. Two diagnostics caught it, and both
are computed here for every record so the same mistake cannot pass silently a
second time. (What that run's ``sigma`` actually *is* was settled by issue #51:
not start-up drift -- this family's own 16-period window refutes that -- but a
deterministic beat driven into ring 1 by ring 2 through the XOR combiner's
input stage. See ``sim/characterization-array-ring-coupling.md`` and
``sim/tools/array_coupling_variants.py``.)

* **Seed spread.** A ``sigma`` estimate from a finite window is itself a random
  variable, and its seed-to-seed scatter scales as ``sqrt(L / NP)`` for lag
  ``L`` over ``NP`` periods. The *absolute* scale of that scatter is NOT taken
  from a formula here. ``sqrt(L / (2 NP))`` -- the textbook standard error of a
  standard deviation from ``NP/L`` independent increments -- is only an upper
  bound, because these estimators use all ``NP-L`` **overlapping** increments
  rather than ``NP/L`` disjoint ones. So the reference is taken from the
  plain-cell records this repository has already committed
  (``2026-07-31-ro-inv-05stage-jitter-*``: 128-period window, 4 seeds each,
  lag-1 spread 5.4 % against the 6.3 % the formula predicts) and rescaled by
  ``sqrt(NP_ref / NP)``. Both the empirical reference and the analytic bound are
  printed; ``--check`` gates on the empirical one.

  The array-sanity run varied **0.3 %** at lag 1 over a 16-period window, where
  the empirical reference predicts ~15 %. That is not a tight measurement, it is
  every seed tracing the same deterministic curve.
* **Accumulation exponent.** A phase random walk gives
  ``sigma_acc(L) ~ L^0.5``. A deterministic perturbation gives ``L^1``. The
  array-sanity run came back at ``L^0.81``.

Both are reported per record; ``--check`` gates on the first only. The exponent
is deliberately **not** gated: a starved ring whose accumulation genuinely
departs from ``L^0.5`` is a finding this repository wants recorded, not a build
failure (issue #46 acceptance criterion 4).

kappa^2, two ways, and why the difference matters
-------------------------------------------------
``jitter_energy_law.py`` takes ``kappa^2 = sigma_1^2 / T0`` -- the lag-1 figure.
That is only the whole story if ``sigma_acc`` is a pure ``sqrt(t)`` law from
lag 1 onwards. Measured, it is not, for **either** cell: the all-lag exponent is
0.39-0.46 for the starved cell and 0.40-0.55 across the plain-cell grid, i.e.
lag 1 sits above the line drawn through the long-lag behaviour, by a
non-accumulating amount. So this script reports **both**:

* ``kappa2_lag1``  -- ``sigma_1^2 / T0``, like-for-like with ``(*)``;
* ``kappa2_asym``  -- a zero-intercept least-squares slope of
  ``sigma_acc^2`` against elapsed time over the **largest** lags measured.

DR-0007 §2 extrapolates ``sigma_acc`` to a sample period thousands of periods
long, so ``kappa2_asym`` is the one that governs the entropy claim; ``kappa2_lag1``
is the one that is comparable with the plain-cell grid. Where they disagree,
that disagreement is the result, and it is printed rather than averaged away.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _record_parsing import (  # noqa: E402
    current_records,
    latest_current_record,
    format_corner,
    iter_result_seed_summaries,
    parse_corner,
    parse_status,
    parse_result_values,
)  # noqa: E402
from jitter_energy_law import KB, INJECTED_DENSITY, derive_a  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
RECORDS = REPO_ROOT / "sim" / "records"

#: The long-window starved-cell family this script reads.
JITTER_GLOB = "*-ro-ring5-starved-jitter-long-*.md"
#: The reduced-supply family (issue #831): the same bench at 3.30 / 2.97 V. It is a
#: DISTINCT family -- ``JITTER_GLOB`` does not match it -- so the corner mean above
#: (the published 10.932 / 23.255) and :func:`sizing_constant` never see these records.
REDSUP_GLOB = "*-ro-ring5-starved-jitter-redsup-*.md"
#: Same-corner comparator for each reduced-supply point: the committed record at the
#: nearest higher supply the long-window family measures there.
REDSUP_COMPARATOR = {
    "ss/125/3.30": "ss/125/3.63", "ss/125/2.97": "ss/125/3.63",
    "ff/-40/3.30": "ff/-40/3.63", "ff/-40/2.97": "ff/-40/3.63",
    "tt/27/2.97": "tt/27/3.30",
}
#: The per-corner device-noise record that scales the fixed injection to a
#: physical one, exactly as jitter_energy_law.py does for the plain cell.
NOISE_GLOB = "*-rostage-noise-*.md"
#: The plain-cell family the seed-spread reference is calibrated against. It is
#: the same family jitter_energy_law.py fits ``a`` to, measured with the same
#: estimator over a 128-period window.
PLAIN_GLOB = "2026-07-31-ro-inv-05stage-jitter-*.md"

#: Periods in the measurement window and periods discarded before it opens.
#: Read off the testbench rather than assumed -- see ``window_geometry``.
TB_MANIFEST = REPO_ROOT / "sim" / "tb" / "ro-ring5-starved-jitter-long" / "tb.json"
PLAIN_TB_MANIFEST = REPO_ROOT / "sim" / "tb" / "ro-inv-05stage-jitter" / "tb.json"

#: ``--check`` tolerance on the seed-spread diagnostic: the measured lag-1
#: spread must be within this factor of the plain-cell family's own lag-1
#: spread rescaled to this window length, in EITHER direction. Three is
#: deliberately generous -- with 8 seeds the sample standard deviation itself
#: carries ~27 % uncertainty, and the reference is itself an 4-seed estimate --
#: and still rejects the ~30x-too-tight signature of the array-sanity run.
SPREAD_TOLERANCE = 3.0

#: The corner whose OWN asymptotic constant sizes the shipped array.
#: ``DR-0011-raw-rate-at-the-measured-starved-cell-jitter-energy`` §2 selects
#: ``a_asym`` at this corner (7.32), not the three-corner asymptotic mean
#: (11.77) and not any lag-1 figure, because "the corner that binds should
#: supply its own constant". It was the entropy-binding corner when that
#: record was written. ``DR-0015`` has since moved the entropy-binding corner
#: to ``ss``/+125 C/3.63 V, where this family has no record; the value here
#: remains the SELECTED constant because it is also the smallest asymptotic
#: ``a`` measured at any corner, which :func:`sizing_constant` reports and
#: ``sim/tools/array_sizing.py --check`` enforces.
SIZING_CONSTANT_CORNER = "ss/-40/3.63"

#: The entropy-binding corner per ``DR-0015``. Its measured asymptotic ``a``
#: (8.42, issue #628) is REPORTED beside the stated constant and never
#: substituted for it: the operator ruled (issue #628, 2026-10-15) to keep
#: :data:`SIZING_CONSTANT_CORNER` as the sizing constant and not to raise any
#: published margin or rate ceiling from one eight-seed record.
BINDING_CORNER = "ss/125/3.63"


class RecordError(RuntimeError):
    pass


class Record:
    """One committed evidence record, with its per-seed spread preserved."""

    def __init__(self, path: Path) -> None:
        text = path.read_text()
        self._text = text
        self.path = path
        self.stem = path.stem
        self.values: dict[str, float] = {}
        self.sd: dict[str, float] = {}
        self.seeds = 1
        self.values.update(
            parse_result_values(text, label=self.stem, error_cls=RecordError)
        )
        for key, summary in iter_result_seed_summaries(
            text, label=self.stem, error_cls=RecordError
        ):
            self.values[key] = summary.mean
            self.seeds = summary.n_seeds
            self.sd[key] = summary.sd
        self.process, self.temp_c, self.vdd = parse_corner(
            text, label=self.stem, error_cls=RecordError
        )
        self.temp_k = self.temp_c + 273.15

    @property
    def corner(self) -> str:
        return format_corner(self.process, self.temp_c, self.vdd)

    @property
    def status(self) -> str:
        """Frontmatter lifecycle (``valid``/``superseded``), parsed on demand
        (only the loaders that select evidence read it); a missing or unknown
        value raises ``RecordError`` naming the record."""
        return parse_status(self._text, label=self.stem, error_cls=RecordError)

    def spread(self, key: str) -> float | None:
        """Relative seed-to-seed standard deviation of ``key``, or None."""
        if key not in self.sd or not self.values.get(key):
            return None
        return self.sd[key] / abs(self.values[key])


def load_family(glob: str, *, include_superseded: bool = False) -> list[Record]:
    """Records matching ``glob``, chronologically; ``status: superseded``
    ones are excluded unless ``include_superseded`` requests an explicit
    historical read (issue #425). Older records that remain ``status: valid``
    are always returned."""
    return current_records(
        RECORDS, glob, make=Record, include_superseded=include_superseded,
        error_cls=RecordError)


def window_geometry(manifest_path: Path = TB_MANIFEST) -> tuple[int, int]:
    """``(periods discarded before the window, periods in the window)``.

    Parsed out of the testbench manifest so the diagnostics below cannot go
    stale against a testbench that was re-tuned.
    """
    import json

    manifest = json.loads(manifest_path.read_text())
    m = re.search(r"tbar = \(tc\[(\d+)\] - tc\[(\d+)\]\)/(\d+)", "\n".join(manifest["analyses"]))
    if m is None:
        raise RecordError(f"{manifest_path}: cannot find the window definition")
    return int(m.group(2)), int(m.group(3))


def analytic_spread(lag: int, n_periods: int) -> float:
    """Textbook standard error of a ``sigma`` estimate at ``lag`` over a window
    of ``n_periods`` periods, treating the increments as ``n_periods/lag``
    independent draws: the standard error of a standard deviation from ``m``
    samples is ``1/sqrt(2m)``.

    This is an **upper bound**, not the expectation. The estimators here use
    all ``n_periods - lag`` overlapping increments, which is strictly more
    information than the ``n_periods/lag`` disjoint ones this assumes -- on the
    committed plain-cell family it overestimates the observed scatter ~2x. Use
    :func:`reference_spread` for the number to compare a measurement against;
    this one is printed to show how much of the gap is method and how much is
    the circuit.
    """
    return math.sqrt(lag / (2.0 * n_periods))


def reference_spread(lag: int, n_periods: int) -> tuple[float, int, int]:
    """Seed-to-seed spread a *genuine* ``sigma_<lag>`` estimate shows over
    ``n_periods`` periods, calibrated on committed evidence.

    Returns ``(spread, number of reference records, reference window length)``.

    Method: take the mean relative seed spread of ``sigma_<lag>`` over the
    plain-cell 5-stage family (``PLAIN_GLOB``), whose window length is read
    from its own manifest, and rescale by ``sqrt(NP_ref / n_periods)``. The
    scaling exponent is the only assumption -- the estimator's scatter is
    ``propto sqrt(lag / NP)`` whatever the overlap factor is, and the overlap
    factor is exactly what the empirical reference absorbs.

    Calibrating against the plain cell rather than the starved one is
    deliberate: the reference must not be derived from the very records the
    check is judging.
    """
    _, ref_periods = window_geometry(PLAIN_TB_MANIFEST)
    spreads = []
    for rec in load_family(PLAIN_GLOB):
        got = rec.spread(f"sigma_{lag}")
        if got is not None:
            spreads.append(got)
    if not spreads:
        raise RecordError(
            f"no sim/records/{PLAIN_GLOB} record carries a sigma_{lag} seed spread, so "
            "the seed-spread diagnostic has nothing to calibrate against"
        )
    ref = sum(spreads) / len(spreads)
    return ref * math.sqrt(ref_periods / n_periods), len(spreads), ref_periods


def _lags(rec: Record, prefix: str = "sigma_") -> list[int]:
    out = []
    for key in rec.values:
        m = re.fullmatch(prefix + r"(\d+)", key)
        if m:
            out.append(int(m.group(1)))
    return sorted(out)


def _loglog_slope(xs: list[float], ys: list[float]) -> float:
    lx = [math.log(x) for x in xs]
    ly = [math.log(y) for y in ys]
    n = len(lx)
    mx, my = sum(lx) / n, sum(ly) / n
    num = sum((a - mx) * (b - my) for a, b in zip(lx, ly))
    den = sum((a - mx) ** 2 for a in lx)
    return num / den


class VariantBase:
    """Shared scaffold of a ``--check`` script's per-variant record view.

    Holds what every variant-comparison script reads off one record the same
    way: the window geometry (from the testbench manifest), the mean
    ``period``, the lag-indexed ``sigma`` and its log-log ``exponent`` (whole
    range and top-octave tail), the 16-period start-up window, and the
    per-block mean periods with their :attr:`block_swing`. Subclasses add only
    what is specific to their experiment (a ``key``, a second ring, a beat).
    """

    def __init__(self, label: str, record: Record, manifest: Path, difference: str) -> None:
        self.label = label
        self.rec = record
        self.difference = difference
        self.discarded, self.n_periods = window_geometry(manifest)
        self.period = record.values["period"]

        self.lags = _lags(record)
        self.sigma = {L: record.values[f"sigma_{L}"] for L in self.lags}
        self.exponent = _loglog_slope(
            [float(L) for L in self.lags], [self.sigma[L] for L in self.lags]
        )
        tail = [L for L in self.lags if L >= max(self.lags) // 8]
        self.tail_lags = tail
        self.exponent_tail = _loglog_slope(
            [float(L) for L in tail], [self.sigma[L] for L in tail]
        )

        s_lags = _lags(record, "sigma_startup16_")
        self.startup_lags = s_lags
        self.startup_sigma = {L: record.values[f"sigma_startup16_{L}"] for L in s_lags}
        self.startup_period = record.values.get("period_startup16", float("nan"))
        self.startup_exponent = (
            _loglog_slope(
                [float(L) for L in s_lags], [self.startup_sigma[L] for L in s_lags]
            )
            if len(s_lags) > 1
            else float("nan")
        )

        self.blocks = [
            record.values[k]
            for k in sorted(k for k in record.values if re.fullmatch(r"period_b\d+", k))
        ]

    @property
    def spread_1(self) -> float | None:
        return self.rec.spread("sigma_1")

    @property
    def block_swing(self) -> float:
        """``(max - min)`` of the per-block mean periods, as a fraction of this
        variant's own mean period.

        A clk that toggles on a microsecond scale shows up here as blocks
        alternating between two levels, where a random walk shows only
        estimator scatter, so this diagnostic does not depend on the sigma
        estimator at all.
        """
        if not self.blocks:
            return float("nan")
        return (max(self.blocks) - min(self.blocks)) / self.period


class Point:
    """One PVT point of the starved cell: jitter, power and noise density."""

    def __init__(self, jitter: Record, noise: Record, discarded: int, n_periods: int) -> None:
        self.rec = jitter
        self.noise = noise
        self.discarded = discarded
        self.n_periods = n_periods
        #: per-corner scaling of the fixed injection to the device's own
        #: high-frequency noise density (the same 1 GHz proxy
        #: jitter_energy_law.py uses for the plain cell).
        self.scale = noise.values["inoise_dens_1g"] / INJECTED_DENSITY
        self.period = jitter.values["period"]
        self.power_w = jitter.values["p_active_w"]
        self.lags = _lags(jitter)
        #: sigma_acc at each measured lag, scaled to a physical noise density
        self.sigma = {L: jitter.values[f"sigma_{L}"] * self.scale for L in self.lags}

        self.exponent = _loglog_slope(
            [float(L) for L in self.lags], [self.sigma[L] for L in self.lags]
        )
        big = [L for L in self.lags if L >= max(self.lags) // 8]
        self.exponent_tail = _loglog_slope(
            [float(L) for L in big], [self.sigma[L] for L in big]
        )

        self.kappa2_lag1 = self.sigma[1] ** 2 / self.period
        #: zero-intercept least-squares slope of sigma_acc^2 against elapsed
        #: time, over the top decade of lag actually measured.
        num = sum(L * self.period * self.sigma[L] ** 2 for L in big)
        den = sum((L * self.period) ** 2 for L in big)
        self.kappa2_asym = num / den
        self.tail_lags = big

        # the 16-period, opened-at-start-up window the sanity run used,
        # reproduced inside the SAME run for a like-for-like comparison.
        s_lags = _lags(jitter, "sigma_startup16_")
        self.startup_lags = s_lags
        self.startup_sigma = {
            L: jitter.values[f"sigma_startup16_{L}"] * self.scale for L in s_lags
        }
        self.startup_exponent = (
            _loglog_slope([float(L) for L in s_lags], [self.startup_sigma[L] for L in s_lags])
            if len(s_lags) > 1
            else float("nan")
        )
        self.startup_kappa2 = (
            self.startup_sigma[1] ** 2 / jitter.values["period_startup16"] if s_lags else float("nan")
        )

    def a(self, kappa2: float) -> float:
        return kappa2 * self.power_w / (KB * self.rec.temp_k)

    @property
    def _blocks(self) -> list[float]:
        """Per-block mean period, in block order, over the WHOLE run."""
        keys = sorted(k for k in self.rec.values if re.fullmatch(r"period_b\d+", k))
        return [self.rec.values[k] for k in keys]

    def _drift_ppm(self, blocks: list[float]) -> float:
        if not blocks:
            return float("nan")
        return 1e6 * (max(blocks) - min(blocks)) / self.period

    @property
    def drift_startup_ppm(self) -> float:
        """Peak-to-peak spread of the per-block mean period over the blocks
        that lie entirely BEFORE the measurement window, in ppm of the window
        mean. This is the settling transient the window exists to skip: a big
        number here and a small one in :attr:`drift_window_ppm` is the record's
        own evidence that the discard length was chosen long enough."""
        blocks = self._blocks
        if not blocks:
            return float("nan")
        per_block = (self.discarded + self.n_periods) / len(blocks)
        return self._drift_ppm(
            [b for i, b in enumerate(blocks) if (i + 1) * per_block <= self.discarded]
        )

    @property
    def drift_window_ppm(self) -> float:
        """Same, over the blocks that lie entirely INSIDE the measurement
        window. Residual deterministic drift here inflates sigma at long lags
        and would push the accumulation exponent above 0.5, so it is reported
        beside the exponent rather than left implicit."""
        blocks = self._blocks
        if not blocks:
            return float("nan")
        per_block = (self.discarded + self.n_periods) / len(blocks)
        return self._drift_ppm(
            [b for i, b in enumerate(blocks) if i * per_block >= self.discarded]
        )

    @property
    def measured_spread_1(self) -> float | None:
        return self.rec.spread("sigma_1")


def load_variants_by_glob(variants, corner: str, factory, *, include_superseded: bool = False):
    """Load one ``factory``-built object per entry of a ``VARIANTS``-style
    sequence of ``(label, glob, *rest)`` tuples, filtered to records at
    ``corner`` that carry a ``sigma_1``.

    Shared by the ring-coupling and liveness-tap-phase variant-comparison
    scripts (issues #51/#75/#76/#87), which otherwise each re-implement the
    same filter-and-pick-latest loop over their own ``VARIANTS`` list. ``rest``
    covers the extra positional fields those scripts' tuples carry beyond
    ``(label, glob)`` -- e.g. a testbench manifest path and a human-readable
    "what makes it different" string -- and is passed straight through to
    ``factory`` after the record, so each caller can keep its own ``Variant``
    constructor and tuple arity: ``factory(label, record, *rest)``.

    Latest record wins; earlier ones (including failed/superseded runs) stay
    on file as append-only evidence. A failed run's record has no ``sigma_1``
    value (measurements come back "no data"), so it never reaches the filter
    below in the first place -- it is the ``"sigma_1" not in rec.values``
    check that excludes it, not any special-casing of failure.

    Records whose frontmatter says ``status: superseded`` are dropped before
    the latest is chosen (issue #427), so a superseded record that sorts last
    is never compared, and a variant with only superseded records at
    ``corner`` is missing evidence (``RecordError``). Every matched record
    must carry a readable ``status:``. ``include_superseded=True`` is the
    explicit historical read.
    """
    out = []
    for label, glob, *rest in variants:
        rec = latest_current_record(
            RECORDS, glob, make=Record, corner=corner, requires=("sigma_1",),
            include_superseded=include_superseded, error_cls=RecordError,
            context=f"variant {label!r}: ", hint=", so this variant cannot be compared",
        )
        out.append(factory(label, rec, *rest))
    return out


def load_points(*, include_superseded: bool = False) -> tuple[list[Point], list[str]]:
    """``(points, skipped)`` -- one Point per usable record, plus the stems of
    any record in the family that carries no data.

    A record whose runs all failed is still a record (``sim/README.md``: an
    invalid run that is never recorded is one the next person re-derives), but
    it has no numbers to derive anything from, so it is named and skipped
    rather than crashing the derivation for the corners that did complete.

    ``status: superseded`` jitter and noise records are dropped before the
    per-corner noise map is built, so a superseded record can never win a
    corner; ``include_superseded`` is the explicit historical read.
    """
    jitter = load_family(JITTER_GLOB, include_superseded=include_superseded)
    if not jitter:
        raise RecordError(f"no sim/records/{JITTER_GLOB} records found")
    noise = {
        r.corner: r
        for r in load_family(NOISE_GLOB, include_superseded=include_superseded)
    }
    discarded, n_periods = window_geometry()
    points, skipped = [], []
    for rec in jitter:
        if "period" not in rec.values or "sigma_1" not in rec.values:
            skipped.append(rec.stem)
            continue
        n = noise.get(rec.corner)
        if n is None:
            raise RecordError(
                f"{rec.stem}: no {NOISE_GLOB} record at {rec.corner}, so the fixed "
                "injection cannot be scaled to this corner's device-noise density"
            )
        points.append(Point(rec, n, discarded, n_periods))
    if not points:
        raise RecordError(
            f"every sim/records/{JITTER_GLOB} record is data-less "
            f"({', '.join(skipped)}); nothing to derive"
        )
    return points, skipped


def load_reduced_supply_points(*, include_superseded: bool = False) -> list[Point]:
    """One Point per reduced-supply record (issue #831), scaled with the device-noise
    record at the same corner exactly as :func:`load_points` does. Raises
    :class:`RecordError` for a record without a same-corner noise record."""
    noise = {r.corner: r for r in load_family(NOISE_GLOB, include_superseded=include_superseded)}
    discarded, n_periods = window_geometry()
    points = []
    for rec in load_family(REDSUP_GLOB, include_superseded=include_superseded):
        n = noise.get(rec.corner)
        if n is None:
            raise RecordError(f"{rec.stem}: no {NOISE_GLOB} record at {rec.corner}")
        points.append(Point(rec, n, discarded, n_periods))
    return points


def report_reduced_supply(points: list[Point], reduced: list[Point], ref_1: float) -> None:
    """Print each reduced-supply ``a`` beside the stated mean and the same-corner comparator."""
    stated_asym = sum(p.a(p.kappa2_asym) for p in points) / len(points)
    stated_lag1 = sum(p.a(p.kappa2_lag1) for p in points) / len(points)
    by_corner = {p.rec.corner: p for p in points}
    print(f"\nreduced-supply records (issue #831; NOT in the corner mean): stated "
          f"a_asym {stated_asym:.3f}, a_lag1 {stated_lag1:.3f}")
    hdr = (f"  {'corner':<12} {'a_asym':>8} {'a_lag1':>8} {'/stated':>8} {'comparator':<12} "
           f"{'cmp a_asym':>10} {'ratio':>6} {'spread_1':>9} {'ref':>7} {'drift win':>10}")
    print(hdr)
    for r in reduced:
        cmp_corner = REDSUP_COMPARATOR.get(r.rec.corner)
        c = by_corner.get(cmp_corner) if cmp_corner else None
        a_as, a_l1 = r.a(r.kappa2_asym), r.a(r.kappa2_lag1)
        got = r.measured_spread_1
        print(f"  {r.rec.corner:<12} {a_as:8.3f} {a_l1:8.3f} {a_as / stated_asym:8.3f} "
              f"{(cmp_corner or 'n/a'):<12} "
              + (f"{c.a(c.kappa2_asym):10.3f} {a_as / c.a(c.kappa2_asym):6.3f}" if c else f"{'n/a':>10} {'n/a':>6}")
              + f" {100 * (got or 0):8.2f}% {100 * ref_1:6.2f}% {r.drift_window_ppm:9.0f}p")


class SizingConstant:
    """The array-sizing jitter-energy constant, with its provenance.

    ``value`` is ``a`` from the asymptotic slope (``kappa2_asym``) at
    :data:`SIZING_CONSTANT_CORNER`; ``stem`` names the record it came from;
    ``by_corner`` holds every measured corner's asymptotic ``a``, so a caller
    can show that the selected value is the smallest of them rather than
    assert it. ``binding_corner`` / ``binding_value`` / ``binding_stem``
    report the asymptotic ``a`` at :data:`BINDING_CORNER` (``None`` when no
    record measures it); they are informational and do not change ``value``.
    """

    def __init__(self, value: float, corner: str, stem: str,
                 by_corner: dict[str, float],
                 binding_corner: str | None = None,
                 binding_value: float | None = None,
                 binding_stem: str | None = None) -> None:
        self.value = value
        self.corner = corner
        self.stem = stem
        self.by_corner = by_corner
        self.binding_corner = binding_corner
        self.binding_value = binding_value
        self.binding_stem = binding_stem

    @property
    def smallest_corner(self) -> str:
        return min(self.by_corner, key=self.by_corner.__getitem__)

    @property
    def is_smallest(self) -> bool:
        # Fail closed on a NaN anywhere: ``min`` is order-dependent when a
        # NaN is present (``nan < x`` and ``x < nan`` are both False), so a
        # NaN at another corner could otherwise hide behind dict order and
        # leave an unfounded "smallest" claim standing.
        values = list(self.by_corner.values())
        if any(math.isnan(v) for v in values):
            return False
        return self.by_corner[self.corner] <= min(values)


def sizing_constant(points: list[Point] | None = None,
                    corner: str = SIZING_CONSTANT_CORNER) -> SizingConstant:
    """Derive the array-sizing constant from committed starved-cell records.

    Selects the asymptotic ``a`` at ``corner`` -- by corner identity, never by
    taking a mean, a minimum or a lag-1 figure -- per
    ``DR-0011-raw-rate-at-the-measured-starved-cell-jitter-energy`` §2. Where
    the family holds more than one record at that corner, the newest wins
    (records load chronologically), which is the convention every other
    reader of ``sim/records/`` follows.

    Fails closed: raises :class:`RecordError` when the family is missing, when
    no usable record measures ``corner``, or when the derived value is not a
    positive finite number. A sizing constant that cannot be derived is a
    ``--check`` failure for the caller, not a default to fall back on.

    The binding corner's own ``a`` is reported alongside (see
    :data:`BINDING_CORNER`); a missing binding record leaves it ``None``
    rather than failing, since it does not feed the sizing.
    """
    if points is None:
        points, _skipped = load_points()
    by_corner: dict[str, float] = {}
    chosen: Point | None = None
    binding: Point | None = None
    for p in points:
        by_corner[p.rec.corner] = p.a(p.kappa2_asym)
        if p.rec.corner == corner:
            chosen = p
        if p.rec.corner == BINDING_CORNER:
            binding = p
    if chosen is None:
        raise RecordError(
            f"no usable sim/records/{JITTER_GLOB} record at {corner}, the corner "
            "DR-0011-raw-rate-at-the-measured-starved-cell-jitter-energy §2 takes "
            "the sizing constant from"
        )
    value = by_corner[corner]
    if not (math.isfinite(value) and value > 0):
        raise RecordError(f"{chosen.rec.stem}: asymptotic a = {value!r} is not a positive finite number")
    if binding is None:
        return SizingConstant(value, corner, chosen.rec.stem, by_corner)
    return SizingConstant(value, corner, chosen.rec.stem, by_corner,
                          BINDING_CORNER, by_corner[BINDING_CORNER],
                          binding.rec.stem)


def spread_within_tolerance(point: Point, ref_1: float) -> bool:
    """Whether the measured lag-1 spread falls within the reference tolerance."""
    spread = point.measured_spread_1
    if not spread:
        return False
    return 1 / SPREAD_TOLERANCE <= spread / ref_1 <= SPREAD_TOLERANCE


def _report_tables(
    points: list[Point], skipped: list[str], a_plain: float, a_lo: float, a_hi: float,
    discarded: int, n_periods: int,
) -> None:
    print(
        f"shipped starved cell, 5-stage ring, window = {n_periods} periods opened "
        f"{discarded} periods after start-up\n"
        f"plain-cell reference (sim/tools/jitter_energy_law.py): "
        f"a = {a_plain:.3f} (min {a_lo:.3f}, max {a_hi:.3f})\n"
    )
    if skipped:
        print(f"skipped (record carries no data): {', '.join(skipped)}\n")

    header = (
        f"{'corner':<15} {'T0 (s)':>11} {'P (W)':>11} {'sig_1 (s)':>11} "
        f"{'expon':>6} {'tail':>6} {'kap2_lag1':>11} {'kap2_asym':>11} "
        f"{'a_lag1':>8} {'a_asym':>8}"
    )
    print(header)
    print("-" * len(header))
    for p in points:
        print(
            f"{p.rec.corner:<15} {p.period:11.4e} {p.power_w:11.4e} {p.sigma[1]:11.4e} "
            f"{p.exponent:6.3f} {p.exponent_tail:6.3f} {p.kappa2_lag1:11.4e} "
            f"{p.kappa2_asym:11.4e} {p.a(p.kappa2_lag1):8.3f} {p.a(p.kappa2_asym):8.3f}"
        )

    print("\naccumulation (sigma_acc, s; scaled to the corner's device-noise density)")
    lags = points[0].lags
    print("  " + f"{'corner':<15}" + "".join(f"{'L=' + str(L):>11}" for L in lags))
    for p in points:
        print("  " + f"{p.rec.corner:<15}" + "".join(f"{p.sigma[L]:11.4e}" for L in lags))
    print("  " + f"{'sqrt(L) x sig_1':<15}" + "".join(
        f"{points[0].sigma[1] * math.sqrt(L):11.4e}" for L in lags
    ))


def _report_method_diagnostics(points: list[Point], n_periods: int) -> float:
    """Print the diagnostics and return the lag-1 reference used in the report."""
    print("\nmethod diagnostics (issue #46)")
    ref_1, ref_n, ref_periods = reference_spread(1, n_periods)
    ana_1 = analytic_spread(1, n_periods)
    print(
        f"  seed-spread reference at lag 1: {100 * ref_1:.2f}%  (mean over {ref_n} "
        f"plain-cell {PLAIN_GLOB} records at a {ref_periods}-period window, rescaled "
        f"by sqrt({ref_periods}/{n_periods}))\n"
        f"  analytic upper bound sqrt(1/(2*{n_periods})): {100 * ana_1:.2f}%"
    )
    print(
        f"  {'corner':<15} {'drift pre':>11} {'drift win':>11} {'spread_1':>9} {'ref':>9} "
        f"{'ratio':>7} {'16-per a':>9} {'16-per expon':>13}"
    )
    for p in points:
        got = p.measured_spread_1
        ratio = (got / ref_1) if got else float("nan")
        print(
            f"  {p.rec.corner:<15} {p.drift_startup_ppm:10.0f}p {p.drift_window_ppm:10.0f}p "
            f"{100 * (got or 0):8.2f}% {100 * ref_1:8.2f}% {ratio:7.2f} "
            f"{p.a(p.startup_kappa2):9.3f} {p.startup_exponent:13.3f}"
        )
    print(
        "  'drift pre'/'drift win' are the peak-to-peak spreads of the per-block mean\n"
        "  period, in ppm, over the blocks entirely before / entirely inside the\n"
        "  measurement window: the record's own evidence that the discard was long\n"
        "  enough, and that what is left in the window is not deterministic drift.\n"
        "  '16-per' columns are the SAME run measured the way the sanity run measured\n"
        "  it: 16 periods, window opened at the second edge."
    )
    return ref_1


def _report_summary(points: list[Point], a_plain: float) -> None:
    mean_lag1 = sum(p.a(p.kappa2_lag1) for p in points) / len(points)
    mean_asym = sum(p.a(p.kappa2_asym) for p in points) / len(points)
    print(
        f"\na (lag-1, like-for-like with (*)): mean {mean_lag1:.3f} over "
        f"{len(points)} corners  ->  {mean_lag1 / a_plain:.2f}x the plain cell's {a_plain:.2f}"
    )
    print(
        f"a (asymptotic slope over lags {points[0].tail_lags}): mean {mean_asym:.3f}  ->  "
        f"{mean_asym / a_plain:.2f}x the plain cell's {a_plain:.2f}"
    )
    try:
        sel = sizing_constant(points)
    except RecordError as exc:
        print(f"array-sizing constant: NOT DERIVABLE -- {exc}")
    else:
        print(
            f"array-sizing constant (DR-0011-raw-rate-at-the-measured-starved-cell-"
            f"jitter-energy §2: asymptotic a at {sel.corner}, not a mean): "
            f"{sel.value:.3f} from {sel.stem}; smallest measured asymptotic a is at "
            f"{sel.smallest_corner}. sim/tools/array_sizing.py --check holds its stated "
            f"constant to this value."
        )
        if sel.binding_value is not None:
            print(
                f"binding corner (DR-0015) {sel.binding_corner}: asymptotic a = "
                f"{sel.binding_value:.3f} from {sel.binding_stem}, "
                f"{sel.binding_value / sel.value:.2f}x the stated constant; reported "
                f"only -- the stated constant and the published margin and rate "
                f"ceiling are not raised from it (issue #628)."
            )


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="starved_cell_jitter_energy.py",
        description="Derive a = kappa^2 P / (kB T) for the shipped starved delay cell.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit non-zero if any record's seed spread is inconsistent with its "
        "window length (the settling-drift signature this family exists to avoid)",
    )
    parser.add_argument(
        "--reduced-supply",
        action="store_true",
        help="also print the reduced-supply records (issue #831) beside the stated "
        "constant and the same-corner comparator; with --check they are gated too",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        points, skipped = load_points()
        a_plain, a_lo, a_hi = derive_a()
    except Exception as exc:  # noqa: BLE001 - reported, never swallowed
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    discarded, n_periods = window_geometry()
    _report_tables(points, skipped, a_plain, a_lo, a_hi, discarded, n_periods)
    ref_1 = _report_method_diagnostics(points, n_periods)

    reduced: list[Point] = []
    if args.reduced_supply:
        try:
            reduced = load_reduced_supply_points()
        except RecordError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        report_reduced_supply(points, reduced, ref_1)
    _report_summary(points, a_plain)

    if args.check:
        if not all(spread_within_tolerance(p, ref_1) for p in (*points, *reduced)):
            print(
                f"\nFAIL: at least one record's lag-1 seed spread is more than "
                f"{SPREAD_TOLERANCE:g}x away from the {100 * ref_1:.2f}% a genuine "
                f"{n_periods}-period estimate shows. A spread far BELOW the reference "
                "is the settling-drift signature of "
                "sim/records/2026-08-01-ro-array-sanity-jitter-01.md; far above it "
                "means something other than stationary jitter is in the window.",
                file=sys.stderr,
            )
            return 1
        print(
            f"\nOK: every record's lag-1 seed spread is within {SPREAD_TOLERANCE:g}x of "
            f"the {100 * ref_1:.2f}% a genuine {n_periods}-period estimate shows."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
