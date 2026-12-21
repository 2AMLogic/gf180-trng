#!/usr/bin/env python3
"""Fmax, area and power of the digital section across the corner set, from
the committed gate-level records.

    python3 sim/tools/digital_corner_characterization.py           # the tables
    python3 sim/tools/digital_corner_characterization.py --check   # gate the findings
    python3 sim/tools/digital_corner_characterization.py --estimate  # + the
                                                          # library-based estimate

Like ``sim/tools/power_rollup.py`` and ``sim/tools/worst_corner_entropy.py``
this is a *derivation*, not a run: it reads evidence already committed under
``sim/records/`` (the ``digital-sta-power`` family, ``level: gate`` per
[DR-0021]) plus two committed report artefacts, and does arithmetic on them.
It needs no PDK, no ``openroad`` and no ``klt``, writes nothing, and is what
``npm run check:spec`` runs to keep
``sim/characterization-digital-sta-area-power.md`` from going stale.

The four legs
-------------
**Timing.** Per-corner worst setup and hold slack against the 50 ns (20 MHz)
constraint the place-and-route run itself used, and the Fmax each corner
supports (bisected on the clock period, not extrapolated). The binding corner
is named on both the setup and the hold side, because they are different
corners and always will be: setup binds slow/hot/low-supply, hold binds
fast/cold/high-supply.

**Area.** The placed standard-cell area OpenROAD reports from the committed
routed DEF, against the bottom-up inventory estimate in
``layout/floorplan/reports/area.json`` that predates any synthesis. Both are
cell area, so they are directly comparable; the *die* area in
``layout/digital/reports/place_and_route.json`` is not comparable to either
(it follows arithmetically from that run's own 40 % utilization target) and
this tool refuses to present it as if it were.

**Design rules.** The library's own `max_transition` check across the
family — how many corners violate it, the worst corner and slack, and how
many violating pins sit on one of #233's six inter-region trunk nets
(none, at any depth so far). #237 found nine of the fifteen corners
violating this at `FIFO_DEPTH = 8` and accepted it as a bounded residual
because the build flow could not yet state a `set_max_transition`; #240
landed that constraint once klayout-tools#1860 made it expressible, and the
rebuilt depth-8 DEF violated at zero corners. #255's depth-2 re-synthesis
and re-place-and-route (DR-0020) reused the same fixed
`max_transition_ns`/`max_capacitance_pf` pair from `layout/digital/
build.py`'s `CONSTRAINTS` — tuned against the depth-8 topology, not
re-derived for the smaller depth-2 one — and the depth-2 DEF violated at
**eleven** of the fifteen corners, worse than the nine #237 found and #240
closed. #264 re-derived `CONSTRAINTS.max_transition_ns` for the depth-2
topology (`sim/tb/digital-sta-power/max_transition_probe.py`'s per-net
decomposition, same method #240 used at depth 8) and rebuilt: the current
DEF violates at zero of the fifteen corners again. `RECORDED` pins that
clean state so a future change is an enforced invariant rather than a
paragraph in the document; the per-net decomposition lives in
``sim/tb/digital-sta-power/max_transition_probe.py``.

**Power.** Per-corner total, per-group and leakage power at two operating
points -- the 20 MHz implementation constraint and [DR-0003]'s ratified 1 MHz
raw rate -- and, with ``--estimate`` (which needs the PDK), the same corners'
figures from ``design/digital_power_estimate.py``, the library-based estimate
this measurement supersedes. The comparison is deliberately made at 1 MHz on
both sides: comparing a 20 MHz measurement against a 1 MHz estimate would
mostly measure the clock rate.

What this tool does not do
--------------------------
It does not edit, propose or evaluate a README row. The digital section's
area and idle-current overages are already routed by [DR-0019] and [DR-0017];
the area row itself is #150's decision, and nothing here changes it. This
tool supplies the measurement, states it against the row, and stops there.

[DR-0003]: ../../spec/decision-records/DR-0003-throughput-defined-at-the-raw-tap.md
[DR-0017]: ../../spec/decision-records/DR-0017-idle-current-row-versus-ungated-standard-cell-leakage.md
[DR-0019]: ../../spec/decision-records/DR-0019-area-row-versus-output-fifo-dominated-digital-section.md
[DR-0020]: ../../spec/decision-records/DR-0020-fifo-depth-set-to-two-against-power-area-and-streaming.md
[DR-0021]: ../../spec/decision-records/DR-0021-gate-level-timing-and-power-records.md
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _record_parsing import current_records, parse_result_values  # noqa: E402
from harness.report import git_blob_sha1  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
RECORDS = REPO_ROOT / "sim" / "records"
RECORD_GLOB = "*-digital-sta-power-[0-9]*.md"

PNR_REPORT = REPO_ROOT / "layout" / "digital" / "reports" / "place_and_route.json"
FLOORPLAN_AREA = REPO_ROOT / "layout" / "floorplan" / "reports" / "area.json"
ESTIMATE_SCRIPT = REPO_ROOT / "design" / "digital_power_estimate.py"

#: The ratified README area row, in um^2. Quoted, never enforced: this tool
#: reports the measured area against the row and leaves the row to #150.
AREA_BUDGET_UM2 = 50_000.0

#: [DR-0003]'s ratified raw rate. The operating point the power comparison is
#: made at, because it is the one the library-based estimate prices.
RATIFIED_RATE_HZ = 1e6

#: The interface ``FIFO_DEPTH`` the MEASURED netlist was synthesized at.
#:
#: The area comparison below is measured-9-track-placed against
#: estimated-7-track-inventory, and it only means anything if both sides price
#: the *same design*. Issue #254 set [DR-0020]'s ratified ``FIFO_DEPTH = 2`` in
#: the regmap, the RTL and the inventory estimate, but deliberately did not
#: re-synthesize ``design/trng_top/trng_top.synth.v`` / ``layout/digital/
#: trng_top.def`` -- so as of that issue the two sides were at different
#: depths, and dividing one by the other would have reported the x1.597
#: cell-count/library gap this document used to record as an x3.535 one.
#:
#: Issue #255 did that re-synthesis and re-place-and-route, so the two sides
#: agree again as of this constant's value below: both are ``FIFO_DEPTH = 2``.
#: The pin this comment used to describe (holding the estimate side at the
#: depth-8 figures while the two disagreed) is retired automatically now that
#: ``depths_agree`` is ``True`` -- ``area()`` reads the *live*
#: ``reports/area.json`` figures unconditionally in that case, and the three
#: constants below stop being read. They are kept, unused, as the depth-8
#: comparison basis this document's own historical section (`sim/
#: characterization-digital-sta-area-power.md` section 3, retained verbatim
#: as the depth-8 record) still cites -- so a future reader who diffs this
#: file against a depth-8 checkout can see where those numbers came from
#: without reconstructing them.
MEASURED_NETLIST_FIFO_DEPTH = 2
ESTIMATE_CELL_AREA_AT_MEASURED_DEPTH_UM2 = 74_485.33
ESTIMATE_CELLS_AT_MEASURED_DEPTH = 1655
ESTIMATE_PLACED_60PCT_AT_MEASURED_DEPTH_UM2 = 124_142.22

_FIFO_DEPTH_RE = re.compile(r"^FIFO_DEPTH\s*=\s*(\d+)\s*$", re.M)


def estimate_fifo_depth() -> int:
    """The ``FIFO_DEPTH`` ``design/digital_power_estimate.py``'s inventory --
    and therefore ``reports/area.json``'s digital region -- is built at."""
    m = _FIFO_DEPTH_RE.search(ESTIMATE_SCRIPT.read_text())
    if m is None:
        raise RecordError(
            f"{ESTIMATE_SCRIPT.name}: no FIFO_DEPTH constant found; the area "
            "cross-check cannot tell which depth the inventory prices"
        )
    return int(m.group(1))


#: The findings the committed records support, as recorded in
#: ``sim/characterization-digital-sta-area-power.md``. ``--check`` gates on
#: the records still supporting *these*, so that a re-run that moves a number
#: fails here rather than leaving a stale figure in the document. Written
#: after the measurement, exactly as ``sim/tools/sampler_bit_bias_variants.py``
#: writes its own ``RECORDED_VERDICT``.
RECORDED = {
    "corner_count": 15,
    "setup_binding_corner": "ss_125C_3v00/rc-max",
    "setup_binding_slack_ns": 31.58532,
    "hold_binding_corner": "ff_n40C_3v60/rc-min",
    "hold_binding_slack_ns": 0.6954816,
    "fmax_floor_mhz": 54.30343,
    "fmax_floor_corner": "ss_125C_3v00/rc-max",
    "cell_area_um2": 62_547.21,
    "area_ratio_vs_inventory": 1.882323,
    "power_1mhz_max_w": 3.436284e-4,
    "power_1mhz_max_corner": "ff_125C_3v60/rc-max",
    "leakage_max_w": 8.060364e-6,
    "leakage_max_corner": "ff_125C_3v60",
    "leakage_max_current_a": 2.23899e-6,
    # [#255] re-synthesized and re-placed-and-routed at DR-0020's ratified
    # `FIFO_DEPTH = 2`, reusing `layout/digital/build.py`'s existing
    # `CONSTRAINTS` (`max_transition_ns`/`max_capacitance_pf`, [#240]) --
    # tuned against the depth-8 topology, not re-derived for the smaller
    # depth-2 one -- and that reuse violated the library's own
    # `max_transition` at eleven of the fifteen corners, worse than the nine
    # [#237] found (and [#240] closed) at depth 8. [#264] re-derived the
    # constraint for the depth-2 topology the same way [#240] did at depth 8
    # (`sim/tb/digital-sta-power/max_transition_probe.py`'s per-net
    # decomposition over the depth-2 DEF, which found the residual confined
    # to two nets -- `net4`, a 42-load reset-tree fanout net driven by a
    # `dlyd_1` delay cell, and `u_interface/_0519_`, a 33-load net driven by
    # an `and4_1` gate -- neither on a #233 trunk): tightening
    # `max_transition_ns` from 8.0 ns (the depth-8 value, 60.6 % of the
    # `ss_125C_3v00` P&R corner's own 13.2 ns limit) to 4.0 ns (30.3 % of
    # that same limit -- chosen to match the tightest corner the family
    # sweeps, `ff_n40C_3v60` at 4.4 ns, rather than the smaller naive
    # guard-band the probe's own `pnr_corner_target` computed against the
    # *unfixed* DEF, 10.99 ns, which itself proved insufficient once
    # measured: the unfixed DEF's own `ss_125C_3v00` worst slew was already
    # 14.1 ns against an 8.0 ns target, so the placement-estimated-vs.
    # extracted-parasitics gap #240's own docstring describes is wider for
    # this topology's two nets than it was for depth-8's four) rebuilt clean
    # on the first attempt, at a modest area cost (measured cell area
    # 61,692.02 um^2 vs the violating build's 59,465.14 um^2, +3.7 %, from
    # design-wide `repair_design` buffering, not only on the two named nets
    # -- `layout/digital/build.py`'s
    # own `place_and_route.json` puts the achieved utilization at 43.11 %
    # against the violating build's 41.56 %, the same +3.7 % relative move,
    # inside one unchanged 159,117 um^2 die since the floorplan's own 40 %
    # utilization target, not the cell count, sets that). Pinned here so
    # this clean state is an enforced invariant rather than a paragraph: a
    # re-built DEF that moves this count fails this gate and forces section
    # 2a to be re-read.
    #
    # [#293] re-ran the same place-and-route on the re-baselined
    # `design/trng_top/trng_top.synth.v` (#292: one `nor2_1` -> `nor2_2`
    # drive-strength swap, +11.29 um^2 synthesized) under a different
    # OpenROAD build (26Q3-1510, the pinned-digest Docker image, vs the
    # 26Q3-2276 native build #264 used). Every figure above moved by < 3 %
    # (the leakage pair by +4.4 %), and the max_transition count stays 0;
    # the worst-slack *corner* moved from `ff_n40C_3v60/rc-max` to
    # `ff_125C_3v60/rc-max`, both still clean with > 3 ns of slack. A control
    # run (pre-#292 netlist, same OpenROAD build) attributes most of each move
    # to the OpenROAD build rather than to the netlist -- see the document's
    # section 0b for the three-way table.
    "max_transition_violating_corners": 0,
    "max_transition_worst_slack_ns": 3.146366,
    "max_transition_worst_corner": "ff_n40C_3v60/rc-max",
    "max_transition_worst_violating_pins": 0,
    # No violating pin is on one of the six #233 trunk nets, at any corner --
    # true before #240 (when it mattered because a residual existed to check
    # this against), true through #255's depth-2 regression, and true again
    # after #264's fix.
    "interface_load_max_slew_violations": 0,
    # [#709] re-synthesized and re-placed-and-routed after the interface
    # `raw_shift` / `raw_bit_count` change (1459 -> 1395 instances). The same
    # OpenROAD build (26Q3-1510) was used; every figure above moved by < 3 %
    # except the leakage pair (-2.9 %), and the max_transition count stays 0;
    # the worst-slack corner moved back to `ff_n40C_3v60/rc-max`.
    #
    # [#866] re-synthesized and re-placed-and-routed under the toolchain
    # `.github/workflows/pdk-nightly.yml` actually installs -- Yosys 0.69
    # (`yowasp-yosys==0.69.0.0.post1233`) instead of the 0.67+post local
    # source build #709 used, and klayout-tools 0.9.1 instead of 0.6.0 --
    # because the committed netlist was off that pin and the nightly's
    # synthesis staleness guard had been red since 2026-11-04. Same OpenROAD
    # build (26Q3-1510), same instance count (1395), different cell mix;
    # every figure above moved by < 6 % (Fmax floor +5.9 %, the largest), the
    # binding corners are unchanged, and the max_transition count stays 0.
    #
    # [#717] re-placed at a 30 um tapcell pitch (the 100 um default measured
    # 49.7 um boundary-to-tap against the 15 um limit, #449): same netlist
    # and OpenROAD build, 456 well ties and 3567 fillers against 114 and
    # 3130, so 5596 placed components against 4816. Re-timed in #718 over the
    # committed DEF (`e09f4ec0fe0a`, whose GDS was re-merged on the 0.001 um
    # stream grid without moving a wire). Every binding corner is unchanged
    # and every corner still closes; the figures moved by up to 3.7 % --
    # placed cell area +3.7 %, from the added ties and fillers; Fmax floor
    # -1.7 %; setup slack -1.0 %; 1 MHz power +1.6 % -- except the leakage
    # pair, +6.3 %. The max_transition count stays 0.
}

#: Fractional tolerance for the numeric gates above. The analysis is
#: deterministic (no seeds, no solver) but not bit-portable: a different
#: OpenROAD build or a different PDK revision moves the last digits. 1 % is
#: far tighter than any real regression and far looser than that noise.
TOLERANCE = 0.01

_FIELD = {
    "liberty": re.compile(r"^\s*liberty:\s*(\S+)\s*$", re.M),
    "interconnect": re.compile(r"^\s*interconnect:\s*(\w+)", re.M),
    "process": re.compile(r"^\s*process:\s*(\w+)\s*$", re.M),
    "temperature": re.compile(r"^\s*temperature:\s*(-?[\d.]+)", re.M),
    "voltage": re.compile(r"^\s*voltage:\s*([\d.]+)\s*V", re.M),
    "level": re.compile(r"^level:\s*(\w+)", re.M),
    "status": re.compile(r"^status:\s*(\w+)", re.M),
    "openroad": re.compile(r'^\s*openroad:\s*"([^"]+)"', re.M),
    "netlist_sha": re.compile(r"^netlist:\s*\n\s*path:.*\n\s*sha:\s*([0-9a-f]+)", re.M),
}


class RecordError(RuntimeError):
    """A record this tool must read is missing, malformed or not gate-level."""


class Record:
    """One committed ``digital-sta-power`` record."""

    def __init__(self, path: Path) -> None:
        text = path.read_text()
        self.path = path
        self.stem = path.stem
        self.values = parse_result_values(text, label=self.stem, error_cls=RecordError)
        self.fields = {}
        for name, pattern in _FIELD.items():
            m = pattern.search(text)
            if m is None and name not in ("netlist_sha", "openroad"):
                raise RecordError(f"{self.stem}: no {name} in the frontmatter")
            self.fields[name] = m.group(1) if m else None
        if self.fields["level"] != "gate":
            raise RecordError(
                f"{self.stem}: level is {self.fields['level']!r}, not 'gate' -- "
                "this tool aggregates gate-level records only (DR-0021)"
            )

    @property
    def liberty(self) -> str:
        # `corner.liberty` is the full deck name (<library>__<corner>).
        return self.fields["liberty"].split("__")[-1]

    @property
    def rc(self) -> str:
        return self.fields["interconnect"]

    @property
    def corner(self) -> str:
        return f"{self.liberty}/rc-{self.rc}"

    @property
    def valid(self) -> bool:
        return self.fields["status"] == "valid"

    def v(self, key: str) -> float:
        if key not in self.values:
            raise RecordError(f"{self.stem}: no `{key}` in the Result section")
        return self.values[key]


def resolve_pdk_root() -> Path:
    """The installed PDK root, through the repo's one resolver
    (``sim/harness/pdk.py``) -- never a hardcoded path. Raises
    ``RecordError`` when no install resolves, so the PDK-dependent legs can
    be skipped rather than guessed at."""
    sys.path.insert(0, str(REPO_ROOT / "sim"))
    try:
        from harness import pdk as pdk_mod  # noqa: PLC0415
        found = pdk_mod.find_pdk()
    except Exception as exc:  # pragma: no cover - depends on the machine
        raise RecordError(f"no gf180mcu PDK install found: {exc}") from exc
    if found is None:
        raise RecordError("no gf180mcu PDK install found (see sim/harness/pdk.py)")
    return Path(found.path)


#: The routed DUT this tool's current-layout claims are about.
DUT_DEF = REPO_ROOT / "layout" / "digital" / "trng_top.def"

#: The swept grid: 5 liberty decks x 3 interconnect decks.
LIBERTY_CORNERS = ("ss_125C_3v00", "ss_n40C_3v00", "tt_025C_3v30",
                   "ff_125C_3v60", "ff_n40C_3v60")
RC_CORNERS = ("min", "nom", "max")
EXPECTED_CORNERS = tuple(
    f"{lib}/rc-{rc}" for lib in LIBERTY_CORNERS for rc in RC_CORNERS
)


def blob_sha(path: Path) -> str:
    """Git blob SHA of ``path``'s content, computed in-process.

    Same value as ``git hash-object`` / ``git rev-parse HEAD:<path>`` (the
    convention ``run_sta.py`` records as ``netlist.sha``), without needing
    git or a committed file."""
    return git_blob_sha1(path.read_bytes())


def _latest_per_corner(records: list[Record]) -> dict[str, Record]:
    # Latest record per corner wins: a re-run mints a new stem (append-only),
    # and sorted() puts it later.
    by_corner: dict[str, Record] = {}
    for rec in records:
        by_corner[rec.corner] = rec
    return by_corner


def _read_all(records_dir: Path) -> list[Record]:
    if not current_records(
        records_dir, RECORD_GLOB, include_superseded=True, error_cls=RecordError
    ):
        raise RecordError(
            f"no records matching {RECORD_GLOB} under {records_dir} -- run "
            "`python3 sim/tb/digital-sta-power/run_sta.py` first"
        )
    return current_records(records_dir, RECORD_GLOB, make=Record, error_cls=RecordError)


def load_historical(records_dir: Path | None = None) -> list[Record]:
    """Record-only loading: the newest valid record per corner, whatever DUT
    revision each one describes. Use for historical analysis ONLY -- the
    result may mix routed-DUT revisions, so it must never back a claim about
    the current layout. ``load`` is the current-layout path.

    ``records_dir`` defaults to ``RECORDS``, resolved at call time."""
    by_corner = _latest_per_corner(
        _read_all(RECORDS if records_dir is None else records_dir))
    return [by_corner[k] for k in sorted(by_corner)]


def dut_revisions(records: list[Record]) -> dict[str, list[str]]:
    """Each distinct DUT identity (``netlist.sha``) among ``records``, mapped
    to the corners it covers. A record with no identity is listed under
    ``"unknown"``. Ordered by first appearance in ``records``."""
    out: dict[str, list[str]] = {}
    for r in records:
        out.setdefault(r.fields["netlist_sha"] or "unknown", []).append(r.corner)
    return out


#: First line of every ``--historical`` text report.
HISTORICAL_BANNER = ("HISTORICAL (record-only, not a current-layout claim): "
                     "newest valid record per corner, whatever routed-DUT "
                     "revision it describes")


def dut_provenance_failures(
    records: list[Record],
    current_sha: str,
    expected_corners: tuple[str, ...] = EXPECTED_CORNERS,
) -> list[str]:
    """Why ``records`` cannot support a current-layout claim; empty if they can.

    They must each carry a DUT identity equal to ``current_sha`` (the blob
    SHA of the committed routed DEF) and cover every expected corner."""
    fails: list[str] = []
    missing_id = [r.stem for r in records if not r.fields["netlist_sha"]]
    if missing_id:
        fails.append(
            "no DUT identity (`netlist.sha`) in: " + ", ".join(missing_id)
        )
    stale = [r for r in records
             if r.fields["netlist_sha"] and r.fields["netlist_sha"] != current_sha]
    for r in stale:
        fails.append(
            f"{r.stem}: describes DUT {r.fields['netlist_sha']}, the committed "
            f"{DUT_DEF.relative_to(REPO_ROOT)} is {current_sha}"
        )
    have = {r.corner for r in records
            if r.fields["netlist_sha"] == current_sha}
    absent = [c for c in expected_corners if c not in have]
    if absent:
        fails.append(
            f"{len(have)} of {len(expected_corners)} corners have a record for "
            f"the current DUT {current_sha}; missing: {', '.join(absent)} -- "
            "re-run `python3 sim/tb/digital-sta-power/run_sta.py` for them "
            "(records of other DUT revisions are never substituted)"
        )
    return fails


def load(
    records_dir: Path = RECORDS,
    def_path: Path = DUT_DEF,
    expected_corners: tuple[str, ...] = EXPECTED_CORNERS,
) -> list[Record]:
    """The current-layout family: one record per expected corner, every one
    describing the committed routed DEF. Raises ``RecordError`` naming the
    offending stems and the expected/actual DUT identities otherwise.

    Older records of earlier DUT revisions stay on disk (append-only) and are
    simply not selected; a valid record that carries no identity at all is an
    error, since it cannot be shown to be older. Historical analysis uses
    ``load_historical``."""
    live = _read_all(records_dir)
    current_sha = blob_sha(def_path)
    missing_id = [r.stem for r in live if not r.fields["netlist_sha"]]
    if missing_id:
        raise RecordError(
            "records carry no DUT identity (`netlist.sha`), so they cannot be "
            f"tied to the current routed DEF ({current_sha}): "
            + ", ".join(missing_id)
        )
    mine = [r for r in live if r.fields["netlist_sha"] == current_sha]
    if not mine:
        seen = sorted({r.fields["netlist_sha"] for r in live})
        raise RecordError(
            f"no valid record describes the committed routed DEF "
            f"({def_path.name} blob {current_sha}); the records are for "
            f"{', '.join(seen)} -- re-run "
            "`python3 sim/tb/digital-sta-power/run_sta.py`"
        )
    by_corner = _latest_per_corner(mine)
    absent = [c for c in expected_corners if c not in by_corner]
    if absent:
        other = sorted({r.fields["netlist_sha"] for r in live} - {current_sha})
        raise RecordError(
            f"incomplete family for the current DUT {current_sha}: "
            f"{len(by_corner)} of {len(expected_corners)} corners recorded "
            f"({', '.join(sorted(r.stem for r in by_corner.values()))}); "
            f"missing: {', '.join(absent)}. Records of other DUT revisions "
            f"({', '.join(other) or 'none'}) are not substituted -- re-run "
            "`python3 sim/tb/digital-sta-power/run_sta.py` for the missing corners"
        )
    return [by_corner[k] for k in sorted(by_corner)]


# --------------------------------------------------------------------------- #
# Derivations
# --------------------------------------------------------------------------- #


def timing(records: list[Record]) -> dict:
    setup = min(records, key=lambda r: r.v("worst_setup_slack_ns"))
    hold = min(records, key=lambda r: r.v("worst_hold_slack_ns"))
    fmax = min(records, key=lambda r: r.v("fmax_bisect_mhz"))
    return {
        "rows": [
            {
                "corner": r.corner,
                "setup_ns": r.v("worst_setup_slack_ns"),
                "hold_ns": r.v("worst_hold_slack_ns"),
                "tns_setup_ns": r.v("tns_setup_ns"),
                "skew_ns": r.v("clock_skew_setup_ns"),
                "fmax_mhz": r.v("fmax_bisect_mhz"),
                "fmax_linear_mhz": r.v("fmax_linear_mhz"),
                "min_period_ns": r.v("min_period_ns"),
            }
            for r in records
        ],
        "setup_binding": setup.corner,
        "setup_binding_slack_ns": setup.v("worst_setup_slack_ns"),
        "hold_binding": hold.corner,
        "hold_binding_slack_ns": hold.v("worst_hold_slack_ns"),
        "fmax_floor_corner": fmax.corner,
        "fmax_floor_mhz": fmax.v("fmax_bisect_mhz"),
        "constraint_ns": records[0].v("constraint_period_ns"),
        "constraint_mhz": records[0].v("constraint_freq_mhz"),
        "closes_everywhere": all(
            r.v("worst_setup_slack_ns") > 0 and r.v("worst_hold_slack_ns") > 0
            for r in records
        ),
        "bisect_vs_linear_max_rel": max(
            abs(r.v("fmax_bisect_mhz") - r.v("fmax_linear_mhz"))
            / r.v("fmax_bisect_mhz")
            for r in records
        ),
        "unconstrained_endpoints": records[0].v("unconstrained_endpoints"),
    }


def max_transition(records: list[Record]) -> dict:
    """The library's own max-transition check, across the family (#237).

    Records from the live family carry `max_slew_limit_ns` /
    `max_slew_slack_ns` / `max_slew_violations` (the library's
    `max_transition` constraint, asked for the first time by [#233]) and
    `interface_load_max_slew_violations` (how many of the six #233 trunk nets
    carry a violating pin). This aggregates them into the four numbers
    `sim/characterization-digital-sta-area-power.md` section 2a's verdict
    quotes, so the accepted residual risk is derived from the records rather
    than transcribed into prose and left to rot.

    Slack is `limit - slew`: negative means the design's worst transition is
    outside the range the library characterises its delay and internal-energy
    tables over, on the pins that check names.

    Records that predate the check are **skipped, not faulted**: the
    `2026-08-17` and `2026-08-18` families are still committed, still valid,
    and simply never asked OpenSTA the question, so demanding the metric of
    them would make this tool refuse to read evidence that is accurate about
    what it does contain. `records_with_check` says how many were read, and
    `check()` below is what fails when the *live* family stops carrying it.
    """
    checked = [r for r in records if "max_slew_slack_ns" in r.values]
    if not checked:
        return {
            "rows": [],
            "records_with_check": 0,
            "records_total": len(records),
            "violating_corners": None,
            "worst_corner": None,
            "worst_slack_ns": None,
            "worst_violating_pins": None,
            "on_trunk_nets_max": None,
        }
    worst = min(checked, key=lambda r: r.v("max_slew_slack_ns"))
    return {
        "rows": [
            {
                "corner": r.corner,
                "limit_ns": r.v("max_slew_limit_ns"),
                "slack_ns": r.v("max_slew_slack_ns"),
                "worst_slew_ns": r.v("max_slew_limit_ns") - r.v("max_slew_slack_ns"),
                "violations": int(r.v("max_slew_violations")),
                "on_trunk_nets": int(r.v("interface_load_max_slew_violations")),
            }
            for r in checked
        ],
        "records_with_check": len(checked),
        "records_total": len(records),
        "violating_corners": sum(
            1 for r in checked if r.v("max_slew_violations") > 0
        ),
        "worst_corner": worst.corner,
        "worst_slack_ns": worst.v("max_slew_slack_ns"),
        "worst_violating_pins": int(
            max(r.v("max_slew_violations") for r in checked)
        ),
        "on_trunk_nets_max": int(
            max(r.v("interface_load_max_slew_violations") for r in checked)
        ),
    }


def area(records: list[Record]) -> dict:
    """Measured placed cell area against the pre-synthesis inventory estimate.

    Both sides are *cell* area -- the sum of the standard cells' own
    footprints -- which is the only comparison the two artefacts support.
    Neither is a die area, and the die figure in the place-and-route report
    is this run's own 40 %-utilization input rather than a result, so it is
    reported here as context and never differenced against the row.
    """
    measured = {r.v("cell_area_um2") for r in records}
    if max(measured) - min(measured) > 1.0:
        raise RecordError(
            "the records disagree on placed cell area "
            f"({min(measured):.1f} .. {max(measured):.1f} um^2); cell area is "
            "corner-independent, so this means two different designs were "
            "measured and the family must not be aggregated"
        )
    cell_area = records[0].v("cell_area_um2")
    fp = json.loads(FLOORPLAN_AREA.read_text())
    digital = next(r for r in fp["regions"] if r["id"] == "digital")
    pnr = json.loads(PNR_REPORT.read_text())

    # Both sides must price the same design for the ratio to mean anything.
    # While the inventory is at a FIFO_DEPTH the measured netlist was not
    # synthesized at (#254), the estimate side is the figure the report
    # carried at the MEASURED depth; the live figures are reported alongside
    # rather than hidden, and a re-synthesis at the shipped depth makes the
    # depths agree and drops the pin without anyone having to remember it.
    est_depth = estimate_fifo_depth()
    depths_agree = est_depth == MEASURED_NETLIST_FIFO_DEPTH
    if depths_agree:
        est_cell_area = digital["cell_area_um2"]
        est_cells = digital["cell_count"]
        est_placed_60 = digital["placed_area_um2"]["60pct"]
    else:
        est_cell_area = ESTIMATE_CELL_AREA_AT_MEASURED_DEPTH_UM2
        est_cells = ESTIMATE_CELLS_AT_MEASURED_DEPTH
        est_placed_60 = ESTIMATE_PLACED_60PCT_AT_MEASURED_DEPTH_UM2

    return {
        "measured_cell_area_um2": cell_area,
        "measured_utilization_pct": records[0].v("utilization_pct"),
        "measured_instances": pnr["checks"]["components"]["placed"],
        "measured_library": "gf180mcu_fd_sc_mcu9t5v0 (9-track)",
        "measured_netlist_fifo_depth": MEASURED_NETLIST_FIFO_DEPTH,
        "estimate_fifo_depth": est_depth,
        "estimate_depths_agree": depths_agree,
        "estimate_cell_area_um2": est_cell_area,
        "estimate_cells": est_cells,
        "estimate_library": f"{fp['stdcell_library']} (7-track)",
        "estimate_placed_60pct_um2": est_placed_60,
        "estimate_guarded_um2": digital["guarded_area_um2"],
        "live_estimate_cell_area_um2": digital["cell_area_um2"],
        "live_estimate_cells": digital["cell_count"],
        "live_estimate_placed_60pct_um2": digital["placed_area_um2"]["60pct"],
        "ratio": cell_area / est_cell_area,
        "delta_um2": cell_area - est_cell_area,
        "die_area_um2": pnr["die_area_um2"],
        "die_utilization_target_pct": pnr["request"]["floorplan"]["utilization_pct"],
        "budget_um2": AREA_BUDGET_UM2,
        "share_of_budget_pct": cell_area / AREA_BUDGET_UM2 * 100.0,
        "implied_die_at_60pct_um2": cell_area / 0.60,
        "implied_die_at_80pct_um2": cell_area / 0.80,
    }


#: The as-built netlist, and the two standard-cell libraries the measured and
#: estimated area figures are priced in. Used only by ``area_crosscheck``,
#: which needs the PDK.
PNR_NETLIST = REPO_ROOT / "layout" / "digital" / "trng_top.pnr.v"
MEASURED_LIBRARY = "gf180mcu_fd_sc_mcu9t5v0"
ESTIMATE_LIBRARY = "gf180mcu_fd_sc_mcu7t5v0"
CROSSCHECK_CORNER = "tt_025C_3v30"

_INSTANCE = re.compile(rf"{MEASURED_LIBRARY}__(\w+)\s+\S+\s*\(")


def _library_cell_areas(library: str, pdk_root: Path) -> dict[str, float]:
    """``area :`` per cell, from a liberty deck. Cell *area* is a physical
    property and is identical at every corner of a library, so which deck is
    read does not matter -- ``CROSSCHECK_CORNER`` is named only so the read
    is reproducible."""
    path = (pdk_root / "libs.ref" / library / "lib"
            / f"{library}__{CROSSCHECK_CORNER}.lib")
    if not path.is_file():
        raise RecordError(f"liberty deck not found at {path}")
    text = path.read_text(errors="replace")
    pattern = re.compile(
        rf"cell\({library}__(\w+)\)\s*\{{\s*\n\s*area\s*:\s*([\d.]+)"
    )
    return {m.group(1): float(m.group(2)) for m in pattern.finditer(text)}


def area_crosscheck(measured_cell_area_um2: float, estimate_cell_area_um2: float,
                    estimate_cells: int, pdk_root: Path) -> dict:
    """Split the area miss into a cell-count term and a track-height term.

    The measured figure prices 2502 real 9-track instances; the inventory
    estimate prices 1655 assumed 7-track cells. Those differ on two axes at
    once, and quoting one ratio hides which axis carries it. Pricing the
    *same as-built netlist* against the 7-track library separates them:

        estimate (7t, inventory)  --cell count/mix-->  as-built (7t)
                                  --track height-->    as-built (9t) =/= measured

    Every cell in the as-built netlist has a same-named counterpart in the
    7-track library (both libraries ship the same 229 cells at different row
    heights), so the intermediate figure needs no substitution rules.

    The last equality is now approximate, not exact: since #171 the DEF also
    carries tapcell/endcap/filler instances (6136 of the 8638 DEF
    `COMPONENTS`) that OpenROAD's own `report_design_area` prices along with
    the 2502 logical instances above, but that never appear in
    `trng_top.pnr.v` (a functional netlist has no reason to instantiate a
    physical-only cell) and so are invisible to this function's liberty-sum
    crosscheck. `report()` prints the resulting gap under "liberty sum vs
    OpenROAD's own report_design_area"; before #171 the DEF carried no such
    cells and the two figures agreed to rounding.
    """
    text = PNR_NETLIST.read_text(errors="replace")
    histogram: dict[str, int] = {}
    for name in _INSTANCE.findall(text):
        histogram[name] = histogram.get(name, 0) + 1
    instances = sum(histogram.values())
    measured_areas = _library_cell_areas(MEASURED_LIBRARY, pdk_root)
    estimate_areas = _library_cell_areas(ESTIMATE_LIBRARY, pdk_root)
    missing = sorted(c for c in histogram if c not in estimate_areas)
    if missing:
        raise RecordError(
            f"{len(missing)} cell(s) in the as-built netlist have no "
            f"{ESTIMATE_LIBRARY} counterpart ({', '.join(missing[:5])}) -- the "
            "two libraries are no longer cell-for-cell comparable and this "
            "cross-check must not be presented as if they were"
        )
    as_built_9t = sum(n * measured_areas[c] for c, n in histogram.items())
    as_built_7t = sum(n * estimate_areas[c] for c, n in histogram.items())
    return {
        "instances": instances,
        "as_built_9t_um2": as_built_9t,
        "as_built_7t_um2": as_built_7t,
        "liberty_vs_openroad_rel": (
            abs(as_built_9t - measured_cell_area_um2) / measured_cell_area_um2
        ),
        "cell_count_term": as_built_7t / estimate_cell_area_um2,
        "track_height_term": as_built_9t / as_built_7t,
        "mean_cell_um2_measured_9t": as_built_9t / instances,
        "mean_cell_um2_measured_7t": as_built_7t / instances,
        "mean_cell_um2_estimate_7t": estimate_cell_area_um2 / estimate_cells,
    }


def power(records: list[Record]) -> dict:
    at_1mhz = max(records, key=lambda r: r.v("p_total_1mhz_w"))
    at_20mhz = max(records, key=lambda r: r.v("p_total_20mhz_w"))
    leaky = max(records, key=lambda r: r.v("p_leakage_w"))
    return {
        "rows": [
            {
                "corner": r.corner,
                "p_1mhz_w": r.v("p_total_1mhz_w"),
                "p_20mhz_w": r.v("p_total_20mhz_w"),
                "clock_1mhz_w": r.v("p_clock_1mhz_w"),
                "seq_1mhz_w": r.v("p_sequential_1mhz_w"),
                "comb_1mhz_w": r.v("p_combinational_1mhz_w"),
                "leakage_w": r.v("p_leakage_w"),
                "leakage_a": r.v("i_leakage_a"),
                "wire_cap_per_net_f": r.v("wire_cap_per_net_f"),
            }
            for r in records
        ],
        "max_1mhz_corner": at_1mhz.corner,
        "max_1mhz_w": at_1mhz.v("p_total_1mhz_w"),
        "max_20mhz_corner": at_20mhz.corner,
        "max_20mhz_w": at_20mhz.v("p_total_20mhz_w"),
        "max_leakage_corner": leaky.corner,
        "max_leakage_w": leaky.v("p_leakage_w"),
        "max_leakage_a": leaky.v("i_leakage_a"),
        "activity_note": "0.25 transitions/net/cycle, duty 0.5 (declared, uniform)",
    }


def estimate(corner: str) -> dict:
    """``design/digital_power_estimate.py`` at one liberty corner, as JSON.

    Needs the PDK's 7-track liberty libraries. Raises ``RecordError`` (not a
    bare exception) when it cannot run, so callers can degrade to the
    record-only legs the way ``sim/tools/power_rollup.py`` does.
    """
    proc = subprocess.run(
        [
            sys.executable, str(ESTIMATE_SCRIPT), "--corner", corner,
            "--raw-rate", repr(RATIFIED_RATE_HZ), "--json",
        ],
        capture_output=True, text=True, check=False,
    )
    if proc.returncode != 0:
        raise RecordError(
            f"design/digital_power_estimate.py failed at {corner} "
            f"({proc.returncode}) -- it needs the PDK's 7-track liberty "
            f"libraries:\n{proc.stderr.strip()}"
        )
    return json.loads(proc.stdout)


def estimate_comparison(records: list[Record]) -> list[dict]:
    """Measured vs estimated power at 1 MHz, per liberty corner.

    Two estimate columns, not one, because the synthesized netlist settles a
    question the estimate had to assume: it contains **no integrated clock
    gates at all** (the RTL's enables became feedback multiplexers), so the
    estimate's headline -- which credits the two output FIFOs with clock
    gating at 1/256 and 1/2048 duty -- is not a model of what was built. The
    estimate's own ungated variant (``interface_mux_feedback``) is the
    like-for-like row, and both are shown so the comparison cannot be read as
    turning on which one is picked.
    """
    out = []
    by_liberty: dict[str, Record] = {}
    for r in records:
        # `nom` interconnect: the middle parasitic corner, and the deck the
        # place-and-route run itself used.
        if r.rc == "nom":
            by_liberty[r.liberty] = r
    for liberty, rec in sorted(by_liberty.items()):
        est = estimate(liberty)
        shipped = est["shipped_total"]
        gated_w = shipped["active_w"]
        ungated = est["interface_mux_feedback"]
        interface = est["blocks"]["interface (#26)"]
        ungated_w = (
            shipped["active_w"]
            - interface["p_dynamic_w"] - interface["leak_default_w"]
            + ungated["p_dynamic_w"] + ungated["leak_default_w"]
        )
        measured = rec.v("p_total_1mhz_w")
        out.append({
            "corner": liberty,
            "measured_w": measured,
            "measured_leakage_w": rec.v("p_leakage_w"),
            "estimate_gated_w": gated_w,
            "estimate_ungated_w": ungated_w,
            "estimate_leakage_w": shipped["leakage_w"],
            "ratio_vs_gated": measured / gated_w,
            "ratio_vs_ungated": measured / ungated_w,
            "leakage_ratio": rec.v("p_leakage_w") / shipped["leakage_w"],
            "estimate_cells": shipped["cells"],
            "estimate_flops": shipped["flops"],
            "estimate_wire_cap_f": est["wire_cap_f"],
            "measured_wire_cap_per_net_f": rec.v("wire_cap_per_net_f"),
        })
    return out


# --------------------------------------------------------------------------- #
# Presentation
# --------------------------------------------------------------------------- #


def _si(x: float, unit: str) -> str:
    for prefix, scale in (("", 1.0), ("m", 1e-3), ("u", 1e-6), ("n", 1e-9)):
        if abs(x) >= scale:
            return f"{x / scale:.4g} {prefix}{unit}"
    return f"{x:.3g} {unit}"


def _w(x: float) -> str:
    return _si(x, "W")


def _a(x: float) -> str:
    return _si(x, "A")


def _print_header(records: list[Record], a: dict, *, historical: bool) -> None:
    if historical:
        print(HISTORICAL_BANNER)
    print(f"digital section, {len(records)} gate-level corners "
          f"(DR-0021), OpenROAD {records[0].fields['openroad']}")
    if historical:
        # A historical family may mix routed-DUT revisions, so no single SHA
        # can stand for it: say so up front and list every revision present.
        revisions = dut_revisions(records)
        print(f"DUT: layout/digital/trng_top.def, {len(revisions)} revision(s) "
              f"across these records -- {a['measured_instances']} placed "
              f"instances, {a['measured_library']}")
        for sha, corners in revisions.items():
            print(f"  @ {sha[:12]}  {len(corners):2d} corner(s): "
                  + ", ".join(corners))
    else:
        print(f"DUT: layout/digital/trng_top.def @ "
              f"{records[0].fields['netlist_sha'][:12]} "
              f"-- {a['measured_instances']} placed instances, "
              f"{a['measured_library']}")
    print()


def _print_timing(t: dict) -> None:
    print(f"== Timing (constraint {t['constraint_ns']:g} ns = "
          f"{t['constraint_mhz']:g} MHz, propagated clock, extracted parasitics) ==")
    print(f"{'corner':28s} {'setup':>9s} {'hold':>8s} {'skew':>7s} "
          f"{'Tmin':>8s} {'Fmax':>9s}")
    for row in t["rows"]:
        print(f"{row['corner']:28s} {row['setup_ns']:8.3f}n {row['hold_ns']:7.3f}n "
              f"{row['skew_ns']:6.3f}n {row['min_period_ns']:7.3f}n "
              f"{row['fmax_mhz']:8.2f}M")
    print(f"  setup binds at {t['setup_binding']}: {t['setup_binding_slack_ns']:.3f} ns")
    print(f"  hold  binds at {t['hold_binding']}: {t['hold_binding_slack_ns']:.3f} ns")
    print(f"  Fmax floor     {t['fmax_floor_corner']}: {t['fmax_floor_mhz']:.2f} MHz")
    print(f"  every corner closes at {t['constraint_mhz']:g} MHz: {t['closes_everywhere']}")
    print(f"  bisected vs 1/(T-WNS) Fmax agree to "
          f"{t['bisect_vs_linear_max_rel'] * 100:.4f} % worst case")
    print(f"  unconstrained endpoints (no set_input/output_delay): "
          f"{t['unconstrained_endpoints']:.0f}")
    print()


def _print_max_transition(m: dict) -> None:
    print("== The library's own max_transition check (section 2a, #237/#240) ==")
    if not m["rows"]:
        print("  no live record carries the check -- it postdates this family")
    else:
        print(f"{'corner':28s} {'limit':>8s} {'worst slew':>11s} {'slack':>9s} "
              f"{'pins':>6s} {'on trunk':>9s}")
        for row in m["rows"]:
            print(f"{row['corner']:28s} {row['limit_ns']:7.2f}n "
                  f"{row['worst_slew_ns']:10.4f}n {row['slack_ns']:8.4f}n "
                  f"{row['violations']:6d} {row['on_trunk_nets']:9d}")
        print(f"  {m['violating_corners']} of {m['records_with_check']} corners "
              f"violate; worst {m['worst_corner']} at {m['worst_slack_ns']:.4f} "
              f"ns ({m['worst_violating_pins']} pins)")
        print(f"  on a #233 trunk net, worst corner: {m['on_trunk_nets_max']} "
              "(pre-existing, not the interface load's)")
        if m["violating_corners"] == 0:
            print("  fixed, not merely bounded -- #240 stated max_transition_ns/")
            print("  max_capacitance_pf to layout/digital/build.py once")
            print("  klayout-tools#1860 landed; see section 2a and")
            print("  `python3 sim/tb/digital-sta-power/max_transition_probe.py --check`.")
        else:
            print("  accepted and bounded, not fixed -- see section 2a, and")
            print("  `python3 sim/tb/digital-sta-power/max_transition_probe.py` for")
            print("  the per-net decomposition this summary is the record-side half of.")
    print()


def _print_area(a: dict) -> None:
    print("== Area (standard-cell area; NOT die area) ==")
    print(f"  measured, placed  {a['measured_cell_area_um2']:10.1f} um^2  "
          f"({a['measured_instances']} instances, {a['measured_library']}, "
          f"{a['measured_utilization_pct']:.1f} % achieved utilization)")
    print(f"  inventory estimate{a['estimate_cell_area_um2']:10.1f} um^2  "
          f"({a['estimate_cells']} cells, {a['estimate_library']})")
    print(f"  delta             {a['delta_um2']:+10.1f} um^2  "
          f"= {a['ratio']:.3f}x the estimate")
    if not a["estimate_depths_agree"]:
        print(f"  both sides above are at FIFO_DEPTH = "
              f"{a['measured_netlist_fifo_depth']}, which is what the measured "
              "netlist was synthesized at.")
        print(f"  the inventory now prices FIFO_DEPTH = "
              f"{a['estimate_fifo_depth']} (DR-0020, issue #254): "
              f"{a['live_estimate_cell_area_um2']:.1f} um^2 in "
              f"{a['live_estimate_cells']} cells. Not divided into the "
              "measurement -- that")
        print("  would report a depth change as a library/cell-count gap. A "
              "re-synthesis at the shipped depth makes the two comparable "
              "again.")
    print(f"  vs the < 0.05 mm^2 README row: {a['share_of_budget_pct']:.1f} % on "
          f"cell area alone (row untouched -- #150/DR-0019)")
    print(f"  implied die at 60/80 % utilization: "
          f"{a['implied_die_at_60pct_um2']:.0f} / "
          f"{a['implied_die_at_80pct_um2']:.0f} um^2")
    print(f"  this run's own die {a['die_area_um2']:.0f} um^2 follows from its "
          f"{a['die_utilization_target_pct']:g} % utilization target -- an input, "
          "not a result")
    print()


def _print_power(p: dict) -> None:
    print(f"== Power ({p['activity_note']}) ==")
    print(f"{'corner':28s} {'@1MHz':>10s} {'@20MHz':>10s} {'clock':>9s} "
          f"{'leakage':>9s} {'I_leak':>9s}")
    for row in p["rows"]:
        print(f"{row['corner']:28s} {_w(row['p_1mhz_w']):>10s} "
              f"{_w(row['p_20mhz_w']):>10s} {_w(row['clock_1mhz_w']):>9s} "
              f"{_w(row['leakage_w']):>9s} {_a(row['leakage_a']):>9s}")
    print(f"  active power binds at {p['max_1mhz_corner']}: "
          f"{_w(p['max_1mhz_w'])} at 1 MHz, {_w(p['max_20mhz_w'])} at 20 MHz "
          f"({p['max_20mhz_corner']})")
    print(f"  leakage binds at {p['max_leakage_corner']}: "
          f"{_w(p['max_leakage_w'])} = {_a(p['max_leakage_a'])}")
    print()


def _print_area_crosscheck(a: dict) -> None:
    x = area_crosscheck(
        a["measured_cell_area_um2"], a["estimate_cell_area_um2"],
        a["estimate_cells"], resolve_pdk_root(),
    )
    print("== Area: where the 1.52x came from ==")
    print(f"  inventory estimate, 7-track      {a['estimate_cell_area_um2']:10.1f} um^2 "
          f"({a['estimate_cells']} cells, {x['mean_cell_um2_estimate_7t']:.2f} um^2/cell)")
    print(f"  as-built netlist priced 7-track  {x['as_built_7t_um2']:10.1f} um^2 "
          f"({x['instances']} instances, {x['mean_cell_um2_measured_7t']:.2f} um^2/cell)"
          f"  -> cell count/mix x{x['cell_count_term']:.3f}")
    print(f"  as-built netlist, 9-track (built){x['as_built_9t_um2']:10.1f} um^2 "
          f"({x['mean_cell_um2_measured_9t']:.2f} um^2/cell)"
          f"  -> track height x{x['track_height_term']:.3f}")
    print(f"  liberty sum vs OpenROAD's own report_design_area: "
          f"{x['liberty_vs_openroad_rel'] * 100:.4f} % apart")
    print()


def _print_estimate_comparison(records: list[Record], a: dict) -> None:
    print("== Measured vs design/digital_power_estimate.py, both at 1 MHz ==")
    print(f"{'corner':16s} {'measured':>10s} {'est(gated)':>11s} "
          f"{'est(ungated)':>13s} {'x gated':>8s} {'x ungated':>10s} "
          f"{'leak x':>7s}")
    for row in estimate_comparison(records):
        print(f"{row['corner']:16s} {_w(row['measured_w']):>10s} "
              f"{_w(row['estimate_gated_w']):>11s} "
              f"{_w(row['estimate_ungated_w']):>13s} "
              f"{row['ratio_vs_gated']:7.1f}x {row['ratio_vs_ungated']:9.1f}x "
              f"{row['leakage_ratio']:6.2f}x")
    print("  'gated' is the estimate's headline (it assumes clock gating on the")
    print("  two output FIFOs); 'ungated' is its own per-flop-feedback-mux")
    print("  variant, which is what synthesis actually built -- the netlist")
    print("  contains no integrated clock gates at all.")
    if not a["estimate_depths_agree"]:
        print(f"  NOTE: the estimate column prices FIFO_DEPTH = "
              f"{a['estimate_fifo_depth']} and the measured column a "
              f"FIFO_DEPTH = {a['measured_netlist_fifo_depth']} netlist "
              "(#254), so these")
        print("  ratios are smaller than the like-for-like ones this table "
              "recorded before; the ratios quoted in "
              "sim/characterization-digital-sta-area-power.md are the "
              "like-for-like ones.")


def report(records: list[Record], with_estimate: bool,
           historical: bool = False) -> None:
    t = timing(records)
    a = area(records)
    p = power(records)

    _print_header(records, a, historical=historical)
    _print_timing(t)
    _print_max_transition(max_transition(records))
    _print_area(a)
    _print_power(p)

    if not with_estimate:
        print("(--estimate adds the library-based estimate comparison; it needs "
              "the PDK's 7-track liberty libraries)")
        return

    _print_area_crosscheck(a)
    _print_estimate_comparison(records, a)


# --------------------------------------------------------------------------- #
# The gate
# --------------------------------------------------------------------------- #


def check(records: list[Record]) -> list[str]:
    """Return the list of failures; empty means the document is still true."""
    fails: list[str] = []
    t = timing(records)
    a = area(records)
    p = power(records)

    def close(name: str, got: float, want: float) -> None:
        if want == 0:
            ok = got == 0
        else:
            ok = abs(got - want) / abs(want) <= TOLERANCE
        if not ok:
            fails.append(
                f"{name}: records give {got:.6g}, "
                f"sim/characterization-digital-sta-area-power.md and RECORDED "
                f"say {want:.6g} (> {TOLERANCE * 100:g} % apart)"
            )

    def equal(name: str, got, want) -> None:
        if got != want:
            fails.append(f"{name}: records give {got!r}, RECORDED says {want!r}")

    # Provenance first: numbers that agree with RECORDED prove nothing if
    # they describe another routed-DUT revision.
    fails.extend(dut_provenance_failures(records, blob_sha(DUT_DEF)))
    equal("corner count", len(records), RECORDED["corner_count"])
    if not t["closes_everywhere"]:
        offenders = [
            r["corner"] for r in t["rows"]
            if r["setup_ns"] <= 0 or r["hold_ns"] <= 0
        ]
        fails.append(
            "the recorded finding is that every corner closes timing at "
            f"{t['constraint_mhz']:g} MHz with positive setup AND hold slack; "
            f"these do not: {', '.join(offenders)}"
        )
    equal("setup binding corner", t["setup_binding"], RECORDED["setup_binding_corner"])
    close("setup binding slack", t["setup_binding_slack_ns"],
          RECORDED["setup_binding_slack_ns"])
    equal("hold binding corner", t["hold_binding"], RECORDED["hold_binding_corner"])
    close("hold binding slack", t["hold_binding_slack_ns"],
          RECORDED["hold_binding_slack_ns"])
    equal("Fmax floor corner", t["fmax_floor_corner"], RECORDED["fmax_floor_corner"])
    close("Fmax floor", t["fmax_floor_mhz"], RECORDED["fmax_floor_mhz"])
    if t["fmax_floor_mhz"] <= t["constraint_mhz"]:
        fails.append(
            f"Fmax floor {t['fmax_floor_mhz']:.2f} MHz is at or below the "
            f"{t['constraint_mhz']:g} MHz the design was built to -- the "
            "document's margin statement no longer holds"
        )
    if t["bisect_vs_linear_max_rel"] > 0.01:
        fails.append(
            "the bisected Fmax and the 1/(T - WNS) extrapolation now differ by "
            f"{t['bisect_vs_linear_max_rel'] * 100:.2f} %; the document states "
            "they agree, which is what licenses quoting either one"
        )

    close("placed cell area", a["measured_cell_area_um2"], RECORDED["cell_area_um2"])
    close("area vs inventory estimate", a["ratio"], RECORDED["area_ratio_vs_inventory"])

    close("max power at 1 MHz", p["max_1mhz_w"], RECORDED["power_1mhz_max_w"])
    equal("max-power corner at 1 MHz", p["max_1mhz_corner"],
          RECORDED["power_1mhz_max_corner"])
    close("max leakage", p["max_leakage_w"], RECORDED["leakage_max_w"])
    close("max leakage current", p["max_leakage_a"], RECORDED["leakage_max_current_a"])
    if not p["max_leakage_corner"].startswith(RECORDED["leakage_max_corner"]):
        fails.append(
            f"leakage now binds at {p['max_leakage_corner']}, "
            f"RECORDED says the {RECORDED['leakage_max_corner']} liberty corner"
        )

    # Section 2a's max_transition/max_capacitance finding (#237, fixed by
    # #240). Gated in both directions on purpose: a violation count that
    # moves away from RECORDED in *either* direction means the document no
    # longer describes the committed records -- a document that understates
    # a regression is no more trustworthy than one that overstates a residual
    # that no longer exists.
    m = max_transition(records)
    if m["records_with_check"] != len(records):
        fails.append(
            f"{m['records_with_check']} of {len(records)} live records carry "
            "the library's max_transition check (`max_slew_slack_ns`); section "
            "2a's accepted residual is stated over the whole family, so a "
            "partial family cannot support it -- re-run "
            "`sim/tb/digital-sta-power/run_sta.py` for the missing corners"
        )
    else:
        equal("max-transition violating corners", m["violating_corners"],
              RECORDED["max_transition_violating_corners"])
        equal("max-transition worst corner", m["worst_corner"],
              RECORDED["max_transition_worst_corner"])
        close("max-transition worst slack", m["worst_slack_ns"],
              RECORDED["max_transition_worst_slack_ns"])
        equal("max-transition worst violating pin count",
              m["worst_violating_pins"],
              RECORDED["max_transition_worst_violating_pins"])
        equal("violating pins on a #233 trunk net", m["on_trunk_nets_max"],
              RECORDED["interface_load_max_slew_violations"])
    return fails


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true",
                    help="exit nonzero if the committed records stop supporting "
                         "the recorded findings (the gate CI runs)")
    ap.add_argument("--estimate", action="store_true",
                    help="add the library-based estimate comparison (needs the PDK)")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--historical", action="store_true",
                    help="record-only view: newest valid record per corner "
                         "whatever DUT revision it describes (may mix "
                         "revisions; not a current-layout claim; incompatible "
                         "with --check)")
    args = ap.parse_args(argv)
    if args.historical and args.check:
        print("error: --historical is not a current-layout validation and "
              "cannot be combined with --check", file=sys.stderr)
        return 2

    try:
        records = load_historical() if args.historical else load()
    except RecordError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        payload = {}
        if args.historical:
            # Present only in --historical mode, so the current-layout JSON
            # stays byte-identical.
            payload["historical"] = True
            payload["dut_revisions"] = dut_revisions(records)
        payload |= {
            "timing": timing(records),
            "max_transition": max_transition(records),
            "area": area(records),
            "power": power(records),
        }
        if args.estimate:
            payload["estimate_comparison"] = estimate_comparison(records)
            payload["area_crosscheck"] = area_crosscheck(
                payload["area"]["measured_cell_area_um2"],
                payload["area"]["estimate_cell_area_um2"],
                payload["area"]["estimate_cells"],
                resolve_pdk_root(),
            )
        print(json.dumps(payload, indent=2))
        return 0

    if not args.check:
        report(records, with_estimate=args.estimate,
               historical=args.historical)
        return 0

    fails = check(records)
    if fails:
        print("error: the committed gate-level records no longer support "
              "sim/characterization-digital-sta-area-power.md:", file=sys.stderr)
        for line in fails:
            print(f"  - {line}", file=sys.stderr)
        print(
            "\nOne of them is stale. Re-read the records, update the document, "
            "and move this script's RECORDED table with it -- never the other "
            "way round.",
            file=sys.stderr,
        )
        return 1
    t = timing(records)
    print(
        f"digital corner characterization: {len(records)} corners, setup binds "
        f"at {t['setup_binding']} (+{t['setup_binding_slack_ns']:.2f} ns), hold "
        f"at {t['hold_binding']} (+{t['hold_binding_slack_ns']:.2f} ns), Fmax "
        f"floor {t['fmax_floor_mhz']:.1f} MHz (issue #145) -- OK"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
