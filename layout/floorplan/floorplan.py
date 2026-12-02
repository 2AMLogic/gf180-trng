#!/usr/bin/env python3
"""Build and check the entropy-source floorplan abstract, and its area rollup.

    python3 layout/floorplan/floorplan.py                # build, check, report
    python3 layout/floorplan/floorplan.py --write        # ... and refresh reports/
    python3 layout/floorplan/floorplan.py --require-tools  # fail, don't skip
    python3 layout/floorplan/floorplan.py --list         # print the region table

This is the machine-checkable half of `layout/floorplan/README.md`, which is
the written isolation rationale issue #16 asks for. Every number that document
quotes is produced here, so a reader can re-derive it instead of trusting it --
the same arrangement `design/conditioner/area_estimate.py` has with DR-0008 and
`sim/tools/array_sizing.py` has with DR-0007 section 2.

What it produces, in order:

1. **A cell inventory per isolation region**, expanded from the *committed*
   netlists (`design/ro_array_core.spice`, `design/sampler_core.spice`) rather
   than typed in here, so an array-size or stage-count change moves this
   estimate. The digital side reuses the inventories
   `design/digital_power_estimate.py` already maintains (and that
   `sim/tests/test_power_rollups.py` already guards), so there is exactly one
   copy of that list in the repository.
2. **A cell-area estimate** for each region: standard-cell LEF areas out of the
   installed PDK for every gate-shaped cell, plus a measured footprint for the
   two long-channel starve devices per ring stage, which no standard cell
   represents. See `AREA MODEL` below for what that does and does not mean.
3. **A composed floorplan abstract**: one `klt gen guard_ring` per region,
   sized to that region's own committed assembly's bounding box (every
   region has one now: `ring1`/`ring2` since issue #119,
   `combiner_sampler` since #135, `digital` since #210; see
   `ASSEMBLED_RING_GDS` for the current list -- issue #1045 retired the
   area/utilisation-estimate square a region without an assembly used to
   be sized from) -- with each region's real assembled geometry and
   the inter-region wiring (issue #222) composed into a single stream by
   `klt gen-compose` with a declared isolation channel between neighbours,
   and run through `klt drc` with the same deck `layout/verify.py` uses.
   That DRC step makes no cleanliness claim about the composed stream:
   what this script enforces is `new_violations_from_composition`, the
   count of additional violations composition introduces beyond each
   assembled region's own standalone baseline. Raw and
   composition-introduced counts live in `reports/floorplan.drc.json` --
   read them there, not here, so a regenerated report can never stale a
   verdict copied into this docstring.
3b. **A ring-fit check** (issue #119) for every region sized from a real
   assembly: composes that region's own guard ring with the real ring GDS,
   aligned to the tightest legal placement, and runs `klt drc` over the pair
   (`check_ring_fit`) -- confirming the assembled geometry actually fits
   where the floorplan reserves it, which nothing checked before this.
4. **An area rollup against the README `Area` row** (< 0.05 mm^2).

AREA MODEL -- what this is and is not
-------------------------------------
It is a **bottom-up inventory estimate with a stated method**, not a
measurement of placed geometry. The two are deliberately kept distinct: each
region's `cell_area_um2`/`placed_area_um2` figures are this estimate, while a
region's guarded footprint comes from its committed assembly's real bounding
box and the composed abstract is real placed geometry. Specifically:

- Gate-shaped cells (`ro_stage`'s core inverter, `ro_nand2`, `xor2`,
  `sampler_dff`) are priced at their nearest `gf180mcu_fd_sc_mcu7t5v0`
  equivalent's LEF area. That library is 7-track and uses wider devices than
  these hand-drawn cells do, so this **over-estimates** the analog cells --
  the conservative direction for a budget.
- The series starve devices (`L = 2 um`) have no standard-cell analogue and are
  priced at a real generated footprint from `klt gen mos_array`, DRC-checked
  by this script at the same time as everything else.
- Placement utilisation is a **range**, not a number: 60 % and 80 % are both
  printed, matching DR-0008's convention.

The composed abstract is placed geometry, not an empty plan: every guard
ring encloses its region's real committed assembly, and the regions are
joined by real inter-region wiring (issue #222). Each assembled region
carries its own standalone DRC verdict; the composition DRC adds one
question on top of those -- whether putting the regions together
introduces additional violations against those standalone baselines. The
counts, raw and composition-introduced, are whatever
`reports/floorplan.drc.json` currently records; this docstring
deliberately quotes none.

Standard library only, and everything that touches KLayout goes through the
`klt` command line -- same rule as `layout/verify.py`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
LAYOUT_DIR = REPO_ROOT / "layout"
FLOORPLAN_DIR = LAYOUT_DIR / "floorplan"
REPORT_DIR = FLOORPLAN_DIR / "reports"

#: Scratch space, git-ignored, shared with layout/verify.py. Every tool that
#: writes a file writes it here in both modes, so a check run can never
#: overwrite a committed artefact.
WORK_DIR = LAYOUT_DIR / ".work"

sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "sim"))
sys.path.insert(0, str(REPO_ROOT / "design"))
sys.path.insert(0, str(REPO_ROOT / "design" / "conditioner"))

import area_estimate  # noqa: E402  (design/conditioner/area_estimate.py)
import digital_power_estimate as digital  # noqa: E402  (design/)
import floorplan_netlist  # noqa: E402  (design/floorplan_netlist.py, issue #221)
from spice_text import join_spice_continuations, subckt_pins  # noqa: E402  (design/spice_text.py)
from layout._klt import (  # noqa: E402
    FlowError,
    committed_pdk_provenance,
    klt_version,
    missing_tools,
    normalise_gds,
    report_missing,
    resolve_pdk,
)
from layout._klt import _run_klt as _shared_run_klt  # noqa: E402
from layout.floorplan import erc_supply  # noqa: E402  (issue #447)
from layout.floorplan import interregion  # noqa: E402  (issue #222, phase 2)

# The standard-cell glob `digital`'s own standalone LVS (`layout/digital/
# lvs.py`) abstracts every library cell behind -- reused rather than
# restated here so the two never drift apart. See `RING_LVS_ABSTRACT_CELLS`
# below for why `check_ring_fit` needs it too.
from layout.digital.lvs import CELL_GLOB as DIGITAL_ABSTRACT_CELL_GLOB  # noqa: E402

#: The DRC deck name `klt` knows this PDK family by -- per-family, not
#: per-variant. Same value layout/verify.py uses, for the same reason.
DECK = "gf180mcu"

#: Cell name of the one composed block that is not a region: the drawn
#: inter-region wiring (issue #222, phase 2 of #219). See
#: `layout/floorplan/interregion.py`.
INTERREGION_CELL = "trng_interregion"

#: The standard-cell glob every `digital` extraction in this repository
#: abstracts (`layout/digital/lvs.py`'s own `CELL_GLOB`, imported above as
#: `DIGITAL_ABSTRACT_CELL_GLOB`) -- the composed floorplan's own extraction
#: needs it for exactly the reason the standalone digital check does: the
#: composed LVS reference `.INCLUDE`s `trng_top.lvs_reference.spice`, whose
#: standard cells are empty pin-only black boxes, so the layout side has to
#: abstract the same cells or every one of them is an unmatched circuit.
#: Named separately here only so this module's own call site reads as what
#: it is.
COMPOSED_ABSTRACT_CELLS = DIGITAL_ABSTRACT_CELL_GLOB

EXIT_OK = 0
EXIT_FAIL = 1

#: The README `Area` row this block is budgeted against, in um^2.
AREA_BUDGET_UM2 = 0.05 * 1e6

#: Placement utilisation range. Both ends are reported; the floorplan geometry
#: is built at the conservative end. Same convention as DR-0008.
UTILISATION = (0.60, 0.80)
GEOMETRY_UTILISATION = 0.60

#: Width of the isolation channel left between neighbouring guarded regions,
#: in um. This is a **routing-derived floor, not a coupling-derived one**: it
#: is what each supply domain needs to reach its own region without sharing a
#: channel with another domain's straps. No substrate-coupling attenuation is
#: claimed for it -- see README.md, "What this floorplan does not establish".
ISOLATION_CHANNEL_UM = 20.0

#: Guard-ring tap thickness, um, and the target spacing between tap contacts
#: along a ring side. 2 um keeps the ring's series resistance low enough that
#: the ring behaves as one node at the frequencies here without spending area
#: on a solid contact row.
GUARD_RING_WIDTH_UM = 1.0
GUARD_CONTACT_PITCH_UM = 2.0

#: Committed, real assembled geometry that sizes a region's guarded
#: footprint below, instead of the area/utilisation estimate's sqrt(area)
#: square (issue #119, Option A for `ring1`/`ring2`; issue #135, Option A
#: for `combiner_sampler`). Every declared region must have an entry
#: (issue #1045): the square a region without one used to be sized from is
#: retired, and `build_regions` fails naming the region instead.
#: `ring1` and `ring2` share the same cell
#: inventory and the same row layout (`layout/rings/ro_ring11/build.py`), so
#: both bounding boxes happen to be identical, but each is read from its own
#: committed stream rather than assumed equal.
#:
#: Each assembled region carries its own standalone DRC verdict
#: (`ring_standalone` per region, `reports/ring_fit.json`); this build
#: enforces only that composition introduces nothing beyond those
#: baselines (`drc_new_violations_from_composition`,
#: `reports/floorplan.drc.json`).
#:
#: `combiner_sampler` (2x `ro_buf` + `xor2` + 4x `sampler_dff`, `layout/
#: blocks/combiner_sampler/combiner_sampler.gds`, issues #134 and #151) is
#: the same kind of size mismatch issue #119 found and resolved for
#: `ring1`/`ring2`: its own real bounding box (295.76 x 16.25 um, since
#: issue #151 added the two DR-0018 buffers this row was still missing --
#: 278.90 x 15.64 um beforehand, issue #134) was and remains roughly an
#: order of magnitude wider than the region's prior area/utilisation-
#: estimate square (25.27 x 25.27 um). Issue #135 resolved it by sizing this
#: region from the real assembled row instead of the estimate, which is
#: what reshapes the row layout in `reports/area.json`/`trng_floorplan.gds`
#: -- unchanged in mechanism by #151, since this table always reads the
#: assembled GDS's own bbox at run time rather than a cached value.
#: `digital` (issue #209/#210) is the same kind of size mismatch again, this
#: time against `layout/digital/trng_top.gds`, the routed digital section's
#: own real placed-and-routed GDS (#170/#171): 548.815 x 548.815 um against
#: the region's prior area/utilisation-estimate square (~354.3 x 354.3 um).
#: Composing it required an upstream fix first: `layout/digital/trng_top.gds`
#: is produced by `klt place-and-route`, which derives its working database
#: unit (dbu) from the resolved PDK's tech LEF (0.0005 um/unit for
#: gf180mcu's `DATABASE MICRONS 2000`), while `klt gen`/`gen-compose` -- how
#: every guard ring and every *other* region's own real content
#: (`ring1`/`ring2`/`combiner_sampler`, all `klt draw`/`klt gen`-descended)
#: is produced -- wrote at a hardcoded 0.001 dbu with no override, and
#: refused to compose two blocks at different dbus. Fixed upstream in two
#: passes: klayout-tools#1512 made `klt gen` PDK-aware (closing
#: klayout-tools#1496), which then regressed `ring1`/`ring2`/
#: `combiner_sampler`'s still-hardcoded-0.001 content against the
#: now-0.0005 guard rings; klayout-tools#1516 closed that second gap
#: (klayout-tools#1514) by having `gen-compose` resolve the finest dbu
#: among a request's blocks and losslessly rescale coarser ones onto it.
#: Full diagnosis and the `klt` re-pin this required: #210.
ASSEMBLED_RING_GDS: dict[str, Path] = {
    "ring1": LAYOUT_DIR / "rings" / "ro_ring11" / "ro_ring11.gds",
    "ring2": LAYOUT_DIR / "rings" / "ro_ring11_ring2" / "ro_ring11_ring2.gds",
    "combiner_sampler": (
        LAYOUT_DIR / "blocks" / "combiner_sampler" / "combiner_sampler.gds"
    ),
    "digital": LAYOUT_DIR / "digital" / "trng_top.gds",
}

#: Cells a region's inventory prices but its committed assembly
#: (`ASSEMBLED_RING_GDS`) does not yet contain -- so a reader can tell, from
#: the committed `reports/area.json` alone, that the region's *guarded*
#: footprint was measured from geometry that is missing those cells.
#:
#: Empty as of issue #151: `combiner_sampler`'s own gap (`ro_buf`, issue
#: #144) is closed -- both DR-0018 output buffers (`xb1`/`xb2`) are now
#: placed and wired inside `layout/blocks/combiner_sampler/
#: combiner_sampler.gds` itself (`layout/blocks/combiner_sampler/build.py`),
#: and that assembly's own reference netlist declares them, so they are no
#: longer `device.unmatched` candidates. Kept as an empty table rather than
#: removed outright, since `build()` below still reads
#: `ASSEMBLY_INVENTORY_GAP.get(rid, ())` unconditionally for every region in
#: `ASSEMBLED_RING_GDS`, and a future region could reintroduce a genuine gap
#: the same way this one existed from issue #144 to #151.
ASSEMBLY_INVENTORY_GAP: dict[str, tuple[str, ...]] = {}

#: The reference netlist (and its own `.SUBCKT` name) each `ASSEMBLED_RING_GDS`
#: entry's real placement is checked against -- the same reference
#: `layout/verify.py`'s own `ro_ring11`/`ro_ring11_ring2`/`combiner_sampler`
#: entries already use standalone. Issue #110's own placement LVS
#: (`check_ring_fit`, below) reuses it rather than inventing a second
#: reference: placement is a translation of already-verified geometry, not a
#: connectivity change, so nothing about the reference itself needs to
#: differ from the standalone check. Issue #135 extends the same reuse to
#: `combiner_sampler`.
#: `digital` reuses the digital section's own existing LVS reference/top
#: (`layout/digital/lvs.py` already generates
#: `layout/digital/trng_top.lvs_reference.spice`, top cell `trng_top`, for
#: the standalone digital LVS check, #187) rather than inventing a second
#: one -- placement is a translation of already-verified geometry, not a
#: connectivity change, the same reasoning the comment above already gives
#: for `ring1`/`ring2`/`combiner_sampler`.
#:
#: Sourced from `design/floorplan_netlist.py`'s own `REGION_REFERENCES`
#: (issue #221) rather than restated as a second literal dict here: that
#: module's own inter-region net declaration and this placement-check LVS
#: both need the same four (path, top-cell) pairs, and duplicating them
#: would let the two silently point at different files for the same region
#: id -- exactly the kind of drift this repository's own conventions
#: (`DIGITAL_ABSTRACT_CELL_GLOB`, `digital_power_estimate.BLOCKS`, ...)
#: already go out of their way to avoid.
RING_LVS_REFERENCE: dict[str, tuple[Path, str]] = floorplan_netlist.REGION_REFERENCES

#: Regions whose real content is standard-cell based (`klt place-and-route`,
#: issue #170/#171 -- not `klt draw`/`klt gen`, which every other region's
#: real content traces back to) and whose `RING_LVS_REFERENCE` entry is
#: therefore a *cell-instance-granularity* abstraction (`klt extract
#: --abstract-cells`, `layout/digital/lvs.py`'s own module docstring
#: explains why) rather than a flat transistor-level netlist.
#:
#: `check_ring_fit`'s LVS step needs to know this: pointed at `digital`
#: unmodified, its generic inline `klt lvs` extraction (`run_lvs`, the
#: `layout.file`/`layout.deck` shape) reports every one of the ~150
#: distinct `gf180mcu_fd_sc_mcu9t5v0__*` cell types the reference declares
#: as an unmatched circuit -- 87 mismatches, 86 of them errors -- because
#: the reference's `.SUBCKT <cell type>` headers are empty pin-only
#: black boxes and nothing on the layout side abstracts anything to match
#: them. Issue #210 found this the hard way, once the dbu blocker it was
#: filed for (klayout-tools#1496, then #1514) cleared far enough for
#: `digital`'s placement check to reach `klt lvs` for the first time.
#:
#: The value is the `--abstract-cells` glob `check_ring_fit` passes to
#: `run_extract_abstract` for that region -- reused from `layout/digital/
#: lvs.py`'s own `CELL_GLOB` (`DIGITAL_ABSTRACT_CELL_GLOB`, imported above)
#: rather than restated, so the two can never name a different library.
RING_LVS_ABSTRACT_CELLS: dict[str, str] = {
    "digital": DIGITAL_ABSTRACT_CELL_GLOB,
}

#: LVS mismatch categories a placement is still allowed to report -- the same
#: two deck-level disclosures every standalone cell/ring entry in
#: `layout/verify.py`'s own `EXPECTATIONS` already carries (`device.
#: body_unverified`: the curated deck has no distinct well-tap layer, so PMOS
#: body nets are left floating rather than tied to a real net; `topology`: an
#: empty device class reported on one side only, not a real mismatch -- see
#: `layout/verify.py`'s own `EXPECTATIONS` comment for both). Anything else
#: (a `device.unmatched`, `net.merged`, ...) is a real connectivity problem
#: this placement must not introduce.
ALLOWED_LVS_CATEGORIES = {"device.body_unverified", "topology"}

#: Clearance, in um, between an assembled region's own drawn bbox edge and
#: its guard ring's inner wall -- originally for `ring1`/`ring2` only
#: (issue #110's own placement step), and applied by `build()` below to
#: every region in `ASSEMBLED_RING_GDS` since (issue #135 extends it to
#: `combiner_sampler` for the same short-prevention reason described here).
#: **Not a stylistic choice**: issue #119 sized `ring1`/
#: `ring2`'s guarded-region inner cavity to *exactly* each ring's own real
#: bbox (Option A, zero margin by construction), and `check_ring_fit`'s own
#: DRC-only stress test deliberately places the ring flush against the guard
#: ring at that zero clearance. Extending that same check to `klt lvs`
#: (issue #110's own test-plan requirement) finds that zero clearance is not
#: merely a DRC corner case: `klt extract`'s own `merged_net_labels` reports
#: the ring's own metal1 chain-signal wiring (which runs right up to the
#: row's own bbox edge -- `layout/rings/ro_ring11/build.py`'s `WRAP_TRACK`)
#: shorting to `vss` once the guard ring's own p+ tap diffusion sits flush
#: against it with no gap: two conductors on the same layer with zero space
#: between them are one net, not two, to any polygon-based extractor. `klt
#: gen guard_ring`'s own response already names the fix: its `drc_hints.
#: min_spacing_um` is 0.4 um for this deck regardless of `ring_width_um` --
#: `build()` cross-checks that against this constant at run time rather than
#: trusting it silently, so a future deck/tool change that raises the
#: reported minimum fails loudly instead of shipping a short.
#:
#: This clearance is carved out of the guard ring's own band width, not
#: added on top of it: `ring1`/`ring2`'s *outer* guarded footprint --
#: `GUARD_RING_WIDTH_UM` in from the region's declared edge, same as every
#: other region -- is unchanged from issue #119's own committed
#: `reports/area.json` numbers (`guarded_w_um`/`guarded_h_um`), so this is a
#: placement refinement, not a re-derivation of the reserved area those
#: numbers already priced. The inner cavity grows by `2 *
#: RING_PLACEMENT_CLEARANCE_UM` and the guard band supplying it shrinks by
#: `RING_PLACEMENT_CLEARANCE_UM` on each side -- the two exactly cancel
#: (`ring_band_width_um + RING_PLACEMENT_CLEARANCE_UM == GUARD_RING_WIDTH_UM`
#: always), which is also why the ring content's own placement origin below
#: keeps using `GUARD_RING_WIDTH_UM` unmodified: the *absolute* position
#: where the content starts does not move, only how that same offset is
#: split between "guard ring material" and "clear silicon" does.
RING_PLACEMENT_CLEARANCE_UM = 0.4

#: `klt gen mos_array` refuses w_um below this. The gf180mcu 3.3 V core
#: devices go to 0.22 um, and the curated DRC deck's own Comp minimum is
#: 0.22 um -- `layout/testcells/build.py` says so and draws against it. So a
#: minimum-width device cannot be generated, and the starve devices below are
#: measured at this floor instead of at their drawn width. That makes their
#: footprint an over-estimate, which is the safe direction, and it is filed
#: upstream rather than worked around silently (README.md, "Tool friction").
GEN_MIN_W_UM = 0.42


# --------------------------------------------------------------------------- #
# The design cells, and what each is priced as
# --------------------------------------------------------------------------- #
#
# `stdcell` is the nearest gf180mcu_fd_sc_mcu7t5v0 equivalent, priced at its
# LEF area. `starve` counts the long-channel series devices the cell adds on
# top of that shape, which no standard cell has; each is measured with
# `klt gen mos_array`.
CELL_MODEL: dict[str, dict] = {
    "ro_stage": {
        "stdcell": "inv_1",
        "starve": ["nfet", "pfet"],
        "note": "minimum-width 3.3 V inverter + two always-on series starve devices",
    },
    "ro_nand2": {
        "stdcell": "nand2_1",
        "starve": ["nfet", "pfet"],
        "note": "the ring's stoppable stage: same cell with a second input",
    },
    "xor2": {
        "stdcell": "xor2_1",
        "starve": [],
        "note": "the combining gate -- static CMOS, minimum width",
    },
    "ro_buf": {
        "stdcell": "inv_1",
        "starve": [],
        "note": (
            "DR-0018's per-ring output buffer: one unstarved minimum-width "
            "inverter (pfet W=0.44u / nfet W=0.22u, both L=0.28u), "
            "instantiated twice (xb1/xb2) and run off the block supply vdd "
            "-- never off either ring's vddr, which is why it is inventoried "
            "with the vdd-supplied combiner_sampler region and not with the "
            "ring that feeds it"
        ),
    },
    "sampler_dff": {
        "stdcell": "dffrnq_1",
        "starve": [],
        "note": "transmission-gate master-slave DFF, async reset (DR-0014)",
    },
}

#: Isolation regions, in the order they are placed. `cells` is resolved from
#: the netlists at run time for the analog regions; the digital region reads
#: `design/digital_power_estimate.py`'s inventories.
#:
#: `supply` names the region's own supply node. Regions with different supply
#: names are separate branches of the star -- that is what "star routing" means
#: here, and the schematic already provides the pins (`vddr1`, `vddr2`).
REGIONS = [
    {
        "id": "ring1",
        "title": "Entropy ring 1",
        "source": ("netlist", "ro_array_core", "xr1"),
        "supply": "vddr1",
        "role": "entropy",
    },
    {
        "id": "ring2",
        "title": "Entropy ring 2",
        "source": ("netlist", "ro_array_core", "xr2"),
        "supply": "vddr2",
        "role": "entropy",
    },
    {
        # The two DR-0018 output buffers (`xb1`/`xb2`) are inventoried here
        # rather than with the ring each one buffers: DR-0018 runs both off
        # the block supply `vdd` -- deliberately, so that neither ring's own
        # `vddr1`/`vddr2` branch carries the buffer's switching current --
        # and this is the `vdd` region. The region's *guarded* footprint is
        # sized from the assembled `combiner_sampler` GDS (`build()`'s own
        # note), and, as of issue #151, that assembly places and wires both
        # buffers too -- see `ASSEMBLY_INVENTORY_GAP`'s own docstring for
        # the gap this closed.
        "id": "combiner_sampler",
        "title": "XOR combiner + buffers + samplers",
        "source": (
            "netlist+",
            ("ro_array_core", "xa1"),
            ("ro_array_core", "ro_buf"),
            ("sampler_core", "sampler_dff"),
        ),
        "supply": "vdd",
        "role": "boundary",
    },
    {
        "id": "digital",
        "title": "Conditioner + health tests + interface",
        "source": ("digital",),
        "supply": "vddd",
        "role": "deterministic",
    },
]


# --------------------------------------------------------------------------- #
# Netlist reading -- the analog inventory comes from the committed netlist
# --------------------------------------------------------------------------- #

_UNITS = {"t": 1e12, "g": 1e9, "meg": 1e6, "k": 1e3, "m": 1e-3, "u": 1e-6, "n": 1e-9,
          "p": 1e-12, "f": 1e-15, "a": 1e-18}


def _to_float(token: str, env: dict[str, float]) -> float:
    """Resolve a SPICE numeric token, following one level of parameter name."""
    token = token.strip()
    if token in env:
        return env[token]
    match = re.fullmatch(r"([+-]?[\d.]+(?:[eE][+-]?\d+)?)\s*([a-zA-Z]*)", token)
    if not match:
        raise FlowError(f"cannot read numeric token {token!r}")
    value = float(match.group(1))
    suffix = match.group(2).lower()
    if suffix:
        for name, scale in sorted(_UNITS.items(), key=lambda kv: -len(kv[0])):
            if suffix.startswith(name):
                return value * scale
        raise FlowError(f"unknown unit suffix in {token!r}")
    return value


def read_subckts(path: Path) -> dict[str, list[str]]:
    """Return {subckt name: body lines}, with `+` continuations joined."""
    text = join_spice_continuations(path.read_text())
    blocks: dict[str, list[str]] = {}
    for match in re.finditer(r"^\.subckt\s+(\S+)(.*?)^\.ends", text, re.M | re.S):
        name = match.group(1)
        body = [
            line.strip()
            for line in match.group(2).splitlines()
            if line.strip() and not line.strip().startswith("*")
        ]
        blocks[name] = body
    return blocks


def _params(tokens: list[str], env: dict[str, float]) -> dict[str, float]:
    out: dict[str, float] = {}
    for token in tokens:
        if "=" in token:
            key, _, value = token.partition("=")
            out[key.strip().lower()] = _to_float(value, env)
    return out


def expand_instance(
    subckts: dict[str, list[str]], name: str, env: dict[str, float]
) -> Counter:
    """Count `CELL_MODEL` leaf cells beneath one subcircuit instance."""
    if name in CELL_MODEL:
        return Counter({name: 1})
    counts: Counter = Counter()
    for line in subckts.get(name, []):
        tokens = line.split()
        if not tokens or not tokens[0].lower().startswith("x"):
            continue
        positional = [t for t in tokens[1:] if "=" not in t]
        if not positional:
            continue
        child = positional[-1]
        if child not in subckts and child not in CELL_MODEL:
            continue  # a primitive device card, not a subcircuit instance
        child_env = dict(env)
        child_env.update(_params(tokens[1:], env))
        counts.update(expand_instance(subckts, child, child_env))
    return counts


def instance_counts(subckts: dict[str, list[str]], parent: str, instance: str) -> Counter:
    """Expand exactly one named instance inside `parent` (e.g. `xr1`)."""
    for line in subckts.get(parent, []):
        tokens = line.split()
        if not tokens or tokens[0] != instance:
            continue
        positional = [t for t in tokens[1:] if "=" not in t]
        return expand_instance(subckts, positional[-1], _params(tokens[1:], {}))
    raise FlowError(f"instance {instance!r} not found in .subckt {parent}")


def all_instances_of(subckts: dict[str, list[str]], parent: str, child: str) -> Counter:
    """Expand every instance of `child` directly inside `parent`."""
    counts: Counter = Counter()
    found = False
    for line in subckts.get(parent, []):
        tokens = line.split()
        if not tokens or not tokens[0].lower().startswith("x"):
            continue
        positional = [t for t in tokens[1:] if "=" not in t]
        if positional and positional[-1] == child:
            found = True
            counts.update(expand_instance(subckts, child, _params(tokens[1:], {})))
    if not found:
        raise FlowError(f"no instance of {child!r} inside .subckt {parent}")
    return counts


def starve_geometry(subckts: dict[str, list[str]], parent: str, instance: str) -> dict:
    """The drawn W/L of the starve devices under one ring instance."""
    for line in subckts.get(parent, []):
        tokens = line.split()
        if not tokens or tokens[0] != instance:
            continue
        params = _params(tokens[1:], {})
        # Rounded because these come back through a float unit conversion
        # (0.220u -> 0.21999999999999997) and they end up in a committed
        # artefact; 1 nm is well under the PDK's 5 nm grid.
        return {
            "w_um": round(params["wstv"] * 1e6, 3),
            "l_um": round(params["lstv"] * 1e6, 3),
        }
    raise FlowError(f"instance {instance!r} not found in .subckt {parent}")


# --------------------------------------------------------------------------- #
# klt invocations
# --------------------------------------------------------------------------- #


def _run_klt(args: list[str]) -> dict:
    """`layout._klt._run_klt` at this module's own 2400s timeout.

    Every other `klt` caller under `layout/` uses the shared 600s default;
    this module's own `gen-compose` invocations run over more geometry than
    a single cell/block/ring build, so it keeps its longer, explicit budget
    (see `layout/_klt.py`'s own docstring). Raised from 900s to 2400s in
    gf180-trng#224: `run_extract_composed`'s own `klt extract` now traces
    net connectivity through the `vddd`/`vss` Metal5 PDN straps this issue
    adds to the composed stream's own `--pins` list, and those straps are
    large, near-full-block-width polygons (`digital_pdn_strap_bands`) that
    take materially longer for `klt`'s own net extraction to merge than the
    smaller nets this budget was originally sized for -- measured directly:
    the same extraction that completed within 900s before #224 timed out at
    exactly that limit once the PDN ties were added.
    """
    return _shared_run_klt(args, timeout_s=2400)


def read_gds_bbox(gds_path: Path) -> dict:
    """The real bounding box of a committed GDS's own top cell, in um.

    Reads it through `klt stats`, never `klayout.db` directly -- the same
    rule every other tool interaction in this module follows. Returns
    ``{"x0", "y0", "x1", "y1", "cell_name"}``; `klt stats`'s own
    `bbox_um` uses `left`/`bottom`/`right`/`top` keys, translated here to
    this module's `x0`/`y0`/`x1`/`y1` convention (the same one `klt gen`'s
    responses already use, which is what `gen_guard_ring` and `compose`
    below expect).
    """
    response = _run_klt(["stats", str(gds_path.relative_to(REPO_ROOT))])
    box = response["bbox_um"]
    return {
        "x0": box["left"],
        "y0": box["bottom"],
        "x1": box["right"],
        "y1": box["top"],
        "cell_name": response["top_cell"],
    }


def gen_mos(flavor: str, w_um: float, l_um: float, variant: str, stem: str) -> dict:
    """One isolated device, so its drawn footprint can be measured."""
    params = {
        "w_um": max(w_um, GEN_MIN_W_UM),
        "l_um": l_um,
        "rows": 1,
        "cols": 1,
        "dummy": 0,
        "flavor": flavor,
        "topology": "array",
    }
    return _run_klt([
        "gen", "mos_array",
        "--params", json.dumps(params),
        "--pdk", variant,
        "--cell-name", stem,
        "-o", f"layout/.work/{stem}.gds",
    ])


def gen_guard_ring(
    region_id: str,
    w_um: float,
    h_um: float,
    variant: str,
    ring_width_um: float = GUARD_RING_WIDTH_UM,
) -> dict:
    """A substrate-tap guard ring sized to enclose one region.

    `contacts_per_side` is derived from the region's *shorter* side, not the
    longer one. `klt gen guard_ring` applies one `contacts_per_side` count to
    every side, so deriving it from the longer side -- fine when every
    region was a square, which is all this ever priced before issue #119 --
    asks for more contacts than a short side can physically hold once a
    region is elongated, which `ring1`/`ring2`'s real assembled-row
    footprint (~78.9 x 4.75 um) now is. The generator refuses that request
    outright rather than drawing invalid geometry (`contacts_per_side=N does
    not fit along inner_height_um=...um without overlapping contacts`), so
    getting this wrong is a hard failure here, not a silent DRC surprise
    later.

    `ring_width_um` defaults to the module-wide `GUARD_RING_WIDTH_UM`, and is
    only ever overridden for `ring1`/`ring2` (issue #110's own
    `RING_PLACEMENT_CLEARANCE_UM`, see that constant's own docstring) --
    every other region keeps the uniform band width every prior run used.
    """
    per_side = max(4, int(round(min(w_um, h_um) / GUARD_CONTACT_PITCH_UM)))
    params = {
        "inner_width_um": round(w_um, 3),
        "inner_height_um": round(h_um, 3),
        "ring_width_um": ring_width_um,
        "contacts_per_side": per_side,
        # A p-substrate tap ring tied to the region's own vss. `add_well`
        # would make it an n-well tie instead, which is a different structure
        # for a different job.
        "add_well": False,
    }
    return _run_klt([
        "gen", "guard_ring",
        "--params", json.dumps(params),
        "--pdk", variant,
        "--cell-name", f"fp_guard_{region_id}",
        "-o", f"layout/.work/fp_guard_{region_id}.gds",
    ])


def write_ring_content_report(region: dict) -> tuple[str, dict]:
    """Write the hand-crafted `generator_report` describing one assembled
    ring's own real geometry, for `gen-compose`'s `strategy: "explicit"` --
    shared by `check_ring_fit` (the DRC/LVS placement check) and `compose`
    (the real floorplan's own placement), issue #110, so the two never
    describe the same geometry two different ways.

    Reuses `region["footprint_source"]`'s own `cell_name`/`bbox_um` (already
    read from the committed GDS via `read_gds_bbox` when the region's
    guarded footprint was sized, issue #119) rather than re-reading the GDS a
    second time.
    """
    rid = region["id"]
    source = region["footprint_source"]
    report = {
        "generator": "committed_ring_geometry",
        "cell_name": source["cell_name"],
        "gds_path": source["gds"],
        "bbox_um": source["bbox_um"],
    }
    name = f"fp_ring_content_{rid}.json"
    (WORK_DIR / name).write_text(json.dumps(report, indent=2) + "\n")
    return name, source["bbox_um"]


def _row_offsets(regions: list[dict]) -> dict[str, float]:
    """Left-to-right row offsets, `ISOLATION_CHANNEL_UM` apart -- the same
    arithmetic `klt gen-compose`'s own `placement.strategy: "row"` used here
    until issue #110 (and the same arithmetic `layout/rings/ro_ring11/
    build.py`'s own `row_offsets()` documents against `gen_compose.py`'s
    `compute_row_offsets`).

    Computed here, in plain Python, rather than read back from a `strategy:
    "row"` response, because `compose()` below now needs to place each
    guarded region's own real ring content at an explicit position relative
    to that region's row offset (issue #110) -- `strategy: "explicit"` needs
    every block's own absolute origin up front, guard rings and ring content
    alike, so the guard rings must be explicitly placed too, not just the
    content added on top of a `"row"` composition. Every guard-ring
    generator response's own bbox starts at `(0, 0)` (`gen_guard_ring`'s own
    contract, unchanged by issue #110), which is what makes this the same
    arithmetic `"row"` always used.
    """
    offsets: dict[str, float] = {}
    cursor_x1: float | None = None
    for region in regions:
        rid = region["id"]
        offset = 0.0 if cursor_x1 is None else cursor_x1 + ISOLATION_CHANNEL_UM
        offsets[rid] = offset
        cursor_x1 = offset + region["guarded_w_um"]
    return offsets


def _stack_origins(regions: list[dict]) -> dict[str, dict[str, float]]:
    """Guard-ring origins of the stacked arrangement (gf180-trng#803): the
    analog regions keep their left-to-right order as one strip at `y = 0`,
    `ISOLATION_CHANNEL_UM` apart (`_row_offsets`), and the `digital` region
    sits above the strip, one `ISOLATION_CHANNEL_UM` above the tallest analog
    region.

    `digital`'s x is not a free constant. Its east flank carries the top-pin
    wrap columns and the `vddd`/`vss` docking risers, which must stay clear
    of `combiner_sampler`'s own east-edge risers; `interregion.
    stack_digital_east_um` derives the least east edge that guarantees it from
    the riser tables themselves. The guard ring's own east edge is also kept
    at or beyond the strip's, so the stack never reads narrower than the
    strip.
    """
    analog = [r for r in regions if r["id"] != "digital"]
    digital = next(r for r in regions if r["id"] == "digital")
    offsets = _row_offsets(analog)
    origins = {rid: {"x": round(offset, 3), "y": 0.0} for rid, offset in offsets.items()}

    strip_east = max(offsets[r["id"]] + r["guarded_w_um"] for r in analog)
    cs = next(r for r in analog if r["id"] == "combiner_sampler")
    cs_east_abs = (offsets["combiner_sampler"] + GUARD_RING_WIDTH_UM
                   - cs["ring_content_bbox_um"]["x0"] + cs["ring_content_bbox_um"]["x1"])
    content = digital["ring_content_bbox_um"]
    # content east edge -> guarded east edge: the guard ring's own width,
    # minus whatever of the content bbox sits past its own x1 (none: guard
    # origin + width - x0 is where the content bbox starts).
    content_w = content["x1"] - content["x0"]
    min_east = interregion.stack_digital_east_um(cs_east_abs)
    guarded_east = max(strip_east, min_east + GUARD_RING_WIDTH_UM)
    x = math.ceil((guarded_east - digital["guarded_w_um"]) * 100) / 100
    assert x + GUARD_RING_WIDTH_UM + content_w <= x + digital["guarded_w_um"]
    y = max(r["guarded_h_um"] for r in analog) + ISOLATION_CHANNEL_UM
    origins["digital"] = {"x": round(x, 3), "y": round(y, 3)}
    return origins


def draw_interregion_wiring(
    regions: list[dict],
    content_origins: dict[str, dict[str, float]],
    dbu_um: float | None,
) -> tuple[dict, dict]:
    """Draw the inter-region wiring (issue #222, phase 2 of #219) with
    `klt draw`, and return `(generator report, wiring plan)`.

    The geometry itself is computed by `layout/floorplan/interregion.py`
    from `design/floorplan_netlist.py`'s own declared net list and from each
    region's own build module -- see that module's docstring for the routing
    plan and for what is deliberately *not* drawn. This function is only the
    `klt` call and the `blocks[].generator_report` wrapper around it, the
    same shape `layout/rings/ro_ring11/build.py` already uses for its own
    hand-drawn intra-ring wiring.

    `dbu_um` is passed through to `klt draw`'s own `params.dbu_um` at
    whatever database unit the guard-ring generator itself resolved from the
    PDK, rather than left at `klt draw`'s own 0.001 um default: `gen-compose`
    would otherwise have to rescale this block onto the finest dbu among the
    request's blocks (klayout-tools#1514/#1516, see `ASSEMBLED_RING_GDS`'s
    own note) -- lossless, but one more moving part between the numbers
    `interregion.py` computes and the geometry that lands in the stream.
    """
    content_bboxes = {
        region["id"]: region["ring_content_bbox_um"]
        for region in regions
        if "ring_content_bbox_um" in region
    }
    plan = interregion.wiring_plan(content_origins, content_bboxes)

    params: dict = {"shapes": plan["shapes"], "labels": plan["labels"]}
    if dbu_um is not None:
        params["dbu_um"] = dbu_um
    params_path = WORK_DIR / "fp_interregion_params.json"
    params_path.write_text(json.dumps(params, indent=2) + "\n")

    response = _run_klt([
        "draw",
        "--params", str(params_path.relative_to(REPO_ROOT)),
        "--cell-name", INTERREGION_CELL,
        "-o", f"layout/.work/{INTERREGION_CELL}.gds",
    ])
    report = {
        "generator": "layout.floorplan.interregion",
        "cell_name": INTERREGION_CELL,
        "gds_path": f"layout/.work/{INTERREGION_CELL}.gds",
        "bbox_um": response["bbox_um"],
        "ports": [],
    }
    (WORK_DIR / f"{INTERREGION_CELL}.json").write_text(json.dumps(report, indent=2) + "\n")
    plan["bbox_um"] = response["bbox_um"]
    return report, plan


def compose(regions: list[dict], variant: str,
            dbu_um: float | None = None) -> tuple[dict, dict, dict]:
    # `blocks[].generator_report` resolves against the *request file's own
    # directory* (klayout-tools#328), the same rule a `klt lvs` request
    # already followed -- so that path is written relative to wherever this
    # request document itself ends up, not to the repo root or the invoking
    # working directory. The request is always written to `WORK_DIR`,
    # alongside the `fp_guard_*.json`/`fp_ring_content_*.json` generator
    # reports it references, so plain filenames are correct and
    # self-consistent here.
    #
    # `options.output` is unaffected by `request_dir`: gen-compose resolves
    # it against the process's current working directory regardless of where
    # the request document lives (`gen_compose.compose`'s docstring says so
    # explicitly). This flow always runs `klt` with `cwd=REPO_ROOT`, so that
    # path stays repo-root-relative.
    #
    # `strategy: "explicit"` (issue #110), not `"row"`: every guard-ring
    # block is given the same absolute origin `"row"` would have computed
    # (`_row_offsets`, above) -- so every region and channel lands exactly
    # where the pre-#110 `"row"` composition put it, still checkable against
    # issue #119's own committed `reports/area.json` -- and every region
    # additionally gets one more block, its own real assembled geometry,
    # translated to
    # `(region's own row offset + GUARD_RING_WIDTH_UM - ring bbox x0/y0)`:
    # the same "flush against the guard ring's own declared inner corner"
    # placement `check_ring_fit` already verifies DRC/LVS-clean for
    # (`RING_PLACEMENT_CLEARANCE_UM`'s own docstring explains why that
    # constant, not zero clearance, is what keeps this placement LVS-clean).
    guard_origins = _stack_origins(regions)
    order = [region["id"] for region in regions]
    blocks = [
        {"id": rid, "generator_report": f"fp_guard_{rid}.json"} for rid in order
    ]
    origins = {rid: dict(guard_origins[rid]) for rid in order}

    content_ids: list[str] = []
    for region in regions:
        rid = region["id"]
        content_id = f"{rid}_ring"
        bbox = region["ring_content_bbox_um"]
        blocks.append({"id": content_id, "generator_report": region["ring_content_report"]})
        origins[content_id] = {
            "x": round(guard_origins[rid]["x"] + GUARD_RING_WIDTH_UM - bbox["x0"], 3),
            "y": round(guard_origins[rid]["y"] + GUARD_RING_WIDTH_UM - bbox["y0"], 3),
        }
        content_ids.append(content_id)

    # Issue #222 (phase 2 of #219): one more block, the real inter-region
    # routing geometry, drawn at absolute composed-frame coordinates from
    # each region's own content origin above -- so it is placed at the
    # origin, not offset like the guard rings and their content. This is
    # the only block in the request that is not a region; everything it
    # draws lives either in an isolation channel, under the row (`y < 0`,
    # where no region draws anything), or on a via stack landing on one
    # declared pin. See `layout/floorplan/interregion.py`.
    wiring_report, wiring_plan = draw_interregion_wiring(
        regions, {rid: origins[f"{rid}_ring"] for rid in ASSEMBLED_RING_GDS}, dbu_um,
    )
    blocks.append({"id": INTERREGION_CELL, "generator_report": f"{INTERREGION_CELL}.json"})
    origins[INTERREGION_CELL] = {"x": 0.0, "y": 0.0}
    content_ids.append(INTERREGION_CELL)

    path = WORK_DIR / "compose-request.json"
    request = {
        "_comment": (
            "Generated by layout/floorplan/floorplan.py. Re-run by hand with: "
            f"klt gen-compose {path.relative_to(REPO_ROOT)} (from the repo root, "
            "so options.output lands at layout/.work/trng_floorplan.gds)"
        ),
        "blocks": blocks,
        "placement": {
            "strategy": "explicit",
            "order": order + content_ids,
            "origins_um": origins,
        },
        "pdk": {"variant": variant},
        "options": {
            "cell_name": "trng_floorplan",
            "output": "layout/.work/trng_floorplan.gds",
        },
    }
    path.write_text(json.dumps(request, indent=2) + "\n")
    return request, _run_klt(["gen-compose", str(path.relative_to(REPO_ROOT))]), wiring_plan


def run_drc(gds: str) -> dict:
    return _run_klt(["drc", gds, "--deck", DECK])


def _drc_summary(response: dict) -> dict:
    return {
        "status": response.get("status"),
        "violation_count": response.get("violation_count"),
        "rule_counts": response.get("rule_counts"),
    }


def run_lvs(
    gds_relname: str | None,
    gds_top: str,
    reference: Path,
    reference_top: str,
    tag: str,
    *,
    layout_netlist: Path | None = None,
    options: dict | None = None,
) -> dict:
    """Run `klt lvs` for one placement check, writing its own request under
    `WORK_DIR` (issue #110). `gds_relname` is a filename already inside
    `WORK_DIR` (no directory component -- every composed check artefact this
    module writes lands there); `reference` is resolved relative to
    `WORK_DIR` too (klayout-tools#328's "resolves against the request file's
    own directory" rule, the same one every other request this module writes
    already follows).

    `layout_netlist`, when given, switches the layout side from `klt lvs`'s
    inline-extraction shape (`{"file": ..., "deck": ...}`, `gen-compose`'s
    output extracted fresh by `klt lvs` itself) to its pre-extracted-netlist
    shape (`{"netlist": ...}`, issue #210) -- `gds_relname` is unused in
    that case (pass `None`). See `RING_LVS_ABSTRACT_CELLS`/
    `run_extract_abstract` for why a region needs this: a standard-cell
    region's reference is a cell-instance-granularity abstraction, and only
    a `klt extract --abstract-cells` pre-extraction (not `klt lvs`'s own
    default flat extraction) produces a layout-side netlist shaped to
    match it.

    `options`, when given, is passed straight through as the request's own
    `options` block (`klt lvs`'s documented request shape). The composed
    floorplan check (`check_interregion`, issue #222) is the one caller that
    needs it, for `flatten_layout`/`flatten_reference`: an abstracted layout
    netlist is flat by construction while the composed reference is four
    `.SUBCKT` instantiations, so the two can only be compared once both
    sides are flattened.
    """
    if layout_netlist is not None:
        layout = {
            "netlist": os.path.relpath(layout_netlist, WORK_DIR),
            "top": gds_top,
        }
    else:
        assert gds_relname is not None
        layout = {"file": gds_relname, "deck": DECK, "top": gds_top}
    request = {
        "layout": layout,
        "reference": {
            "netlist": os.path.relpath(reference, WORK_DIR),
            "top": reference_top,
        },
    }
    if options:
        request["options"] = options
    request_path = WORK_DIR / f"{tag}-lvs-request.json"
    request_path.write_text(json.dumps(request, indent=2) + "\n")
    return _run_klt(["lvs", str(request_path.relative_to(REPO_ROOT))])


def _reference_top_pins(reference: Path, top: str) -> list[str]:
    """The declared pin list off `reference`'s own `.SUBCKT <top> ...`
    header (continuations joined), via `design/spice_text.py`."""
    pins = subckt_pins(reference.read_text(errors="replace"), top)
    if pins is None:
        raise FlowError(
            f"{reference.relative_to(REPO_ROOT)} has no `.SUBCKT {top}` header -- "
            "cannot derive its declared pin list for an abstract-cell placement "
            "check"
        )
    return pins


def run_extract_abstract(gds_path: str, top: str, abstract_cells: str, pins: list[str], tag: str) -> dict:
    """`klt extract --abstract-cells ...` for a placement whose real content
    is standard-cell based (`RING_LVS_ABSTRACT_CELLS`) -- the layout-side
    half of `check_ring_fit`'s LVS step for such a region, mirroring
    `layout/digital/lvs.py`'s own `run_extract`, pointed at `gds_path`'s
    `top` cell and `--pins` (the reference's own declared top-level pins,
    `_reference_top_pins`) the same way.

    `top` here is deliberately the region's own real-content sub-cell
    (`check_ring_fit`'s composed request always names it `f"ring__
    {cell_name}"`, `gen-compose`'s own documented `"<block id>__<cell
    name>"` sub-cell-naming convention, `docs/cli/gen-compose.md`) --
    **not** the composed pair's own top cell (guard ring included).
    `--top-cell-pins` therefore still applies unmodified here (this
    sub-cell's own pin-name labels are drawn directly in it, exactly as
    they were in the original standalone GDS `check_ring_fit` composed
    from), unlike targeting the composed top, where they are not (verified
    directly: `--top-cell-pins` against the composed top promotes zero
    pins -- issue #210).

    Extracting (and comparing) the content sub-cell alone, rather than the
    full composed pair `run_lvs`'s inline-extraction path uses for every
    other region, is a deliberate scope decision, not an oversight: composing
    ~2500 abstracted standard-cell instances into the *same* top-level
    netlist as a guard ring's own small, unrelated body-tie net was found
    (issue #210) to destabilise `klt lvs`'s own ambiguous-net-pairing
    heuristic -- a single-instance, genuinely-dangling-by-construction cell
    (`clkload13`, a CTS clock-load dummy documented in
    `layout/digital/README.md#clock-load-pin-history`) that resolves cleanly
    on its own flips to a hard, unrecoverable `net.split` once the guard ring's one
    extra candidate net is added to the same comparison -- with the
    underlying digital geometry itself unchanged either way (confirmed by
    extracting this same sub-cell back out of the composed GDS and getting
    a byte-for-byte identical verdict to the standalone check). Filed
    generically upstream as klayout-tools#1533. Composed DRC (`check_ring_
    fit`'s own `composed`/`ring_standalone` comparison, run unconditionally
    for every region including `digital`, above) is what actually verifies
    the guard ring's adjacency introduces no new violation -- LVS's own job
    here is confirming placement did not corrupt the content's own
    connectivity, which comparing its sub-cell alone against its own
    reference already answers.
    """
    output = WORK_DIR / f"{tag}.extracted.spice"
    return _run_klt([
        "extract", gds_path,
        "--deck", DECK,
        "--top", top,
        "--abstract-cells", abstract_cells,
        "--top-cell-pins",
        "--pins", ",".join(pins),
        "--def-net-names",
        "-o", str(output.relative_to(REPO_ROOT)),
    ])


def _lvs_summary(response: dict) -> dict:
    return {
        "status": response.get("status"),
        "mismatch_count": response.get("mismatch_count"),
        "category_counts": response.get("category_counts"),
        "counts": response.get("counts"),
    }


def check_ring_fit(region: dict, gds_path: Path, variant: str) -> dict:
    """Compose one region's own guard ring with its real assembled ring GDS,
    aligned so the ring's own bbox fills the guard ring's declared inner
    cavity (with `RING_PLACEMENT_CLEARANCE_UM` of clearance -- see that
    constant's own docstring), and run `klt drc` **and** `klt lvs` over the
    pair -- `klt drc` is the check issue #119 itself named as missing
    (nothing before it confirmed the assembled geometry a region reserves
    space for actually *fits* inside it); `klt lvs` is issue #110's own
    test-plan requirement, added once `klt drc`-clean alone turned out not
    to be sufficient (a DRC-clean placement can still short two nets if
    they're closer than `klt drc`'s curated deck happens to check for, see
    `RING_PLACEMENT_CLEARANCE_UM`'s own docstring for what this project
    found).

    `klt drc` is run twice: once on the composed pair, once on the ring GDS
    alone. A rule violated in both is already present in the committed ring
    geometry on its own and has nothing to do with this region's sizing or
    placement; a rule violated only in the composed run is new, introduced
    by the fit itself, and is what this check exists to catch. Only the
    latter is treated as this function's own DRC pass/fail signal -- the
    former is reported for visibility but is a different question (whether
    `ring_gds` is DRC-clean by itself), out of this issue's scope.

    `klt lvs` compares the composed pair's own top cell (guard ring *and*
    ring content together, so a short introduced by their adjacency is
    something this run can actually see) against the ring's own reference
    netlist (`RING_LVS_REFERENCE`) -- the same reference `layout/verify.py`
    already uses for this ring standalone, since placement only translates
    already-verified geometry and does not change what it should match. A
    mismatch category outside `ALLOWED_LVS_CATEGORIES` fails this check.

    Placement uses `placement.strategy: "explicit"` (#321) with the ring's
    own reported bbox translated so its low corner lands at
    `(GUARD_RING_WIDTH_UM, GUARD_RING_WIDTH_UM)` -- the guard ring's own
    declared inner-cavity corner *before* this region's own band-width/
    clearance split (`RING_PLACEMENT_CLEARANCE_UM`), since `gen_guard_ring`'s
    bbox always starts at `(0, 0)` and that split cancels back to
    `GUARD_RING_WIDTH_UM` exactly (see that constant's own docstring).
    """
    rid = region["id"]
    bbox = region["ring_content_bbox_um"]

    origin_x = round(GUARD_RING_WIDTH_UM - bbox["x0"], 3)
    origin_y = round(GUARD_RING_WIDTH_UM - bbox["y0"], 3)
    request = {
        "_comment": (
            "Generated by layout/floorplan/floorplan.py's ring-fit check "
            f"(issue #119, extended by #110 to also run klt lvs) for region "
            f"'{rid}'. Re-run by hand with: klt gen-compose <this file's "
            "path> (from the repo root)."
        ),
        "blocks": [
            {"id": "guard", "generator_report": f"fp_guard_{rid}.json"},
            {"id": "ring", "generator_report": region["ring_content_report"]},
        ],
        "placement": {
            "strategy": "explicit",
            "order": ["guard", "ring"],
            "origins_um": {
                "guard": {"x": 0.0, "y": 0.0},
                "ring": {"x": origin_x, "y": origin_y},
            },
        },
        "pdk": {"variant": variant},
        "options": {
            "cell_name": f"fp_ring_fit_{rid}",
            "output": f"layout/.work/fp_ring_fit_{rid}.gds",
        },
    }
    request_path = WORK_DIR / f"fp_ring_fit_{rid}_request.json"
    request_path.write_text(json.dumps(request, indent=2) + "\n")

    _run_klt(["gen-compose", str(request_path.relative_to(REPO_ROOT))])
    composed_drc = run_drc(f"layout/.work/fp_ring_fit_{rid}.gds")
    ring_drc = run_drc(str(gds_path.relative_to(REPO_ROOT)))

    composed_rules = Counter(composed_drc.get("rule_counts") or {})
    ring_rules = Counter(ring_drc.get("rule_counts") or {})
    new_rules = {rule: count for rule, count in (composed_rules - ring_rules).items()}

    ref_path, ref_top = RING_LVS_REFERENCE[rid]
    abstract_cells = RING_LVS_ABSTRACT_CELLS.get(rid)
    if abstract_cells is not None:
        # Standard-cell region (`digital`): extract and compare its own
        # real-content sub-cell alone -- see `run_extract_abstract`'s own
        # docstring for why the composed pair (guard ring included) is not
        # what gets extracted/compared here.
        content_cell = f"ring__{region['footprint_source']['cell_name']}"
        run_extract_abstract(
            f"layout/.work/fp_ring_fit_{rid}.gds",
            content_cell,
            abstract_cells,
            _reference_top_pins(ref_path, ref_top),
            f"fp_ring_fit_{rid}",
        )
        lvs = run_lvs(
            None, content_cell, ref_path, ref_top, f"fp_ring_fit_{rid}",
            layout_netlist=WORK_DIR / f"fp_ring_fit_{rid}.extracted.spice",
        )
    else:
        lvs = run_lvs(
            f"fp_ring_fit_{rid}.gds", f"fp_ring_fit_{rid}", ref_path, ref_top,
            f"fp_ring_fit_{rid}",
        )
    lvs_categories = set((lvs.get("category_counts") or {}).keys())
    lvs_bad_categories = sorted(lvs_categories - ALLOWED_LVS_CATEGORIES)

    return {
        "region": rid,
        "ring_gds": str(gds_path.relative_to(REPO_ROOT)),
        "ring_bbox_um": bbox,
        "guard_inner_um": {"w_um": region["inner_w_um"], "h_um": region["inner_h_um"]},
        "ring_placement_clearance_um": region.get("ring_placement_clearance_um"),
        "fit_offset_um": {"x": origin_x, "y": origin_y},
        "composed": _drc_summary(composed_drc),
        "ring_standalone": _drc_summary(ring_drc),
        "new_violation_rule_counts_from_fit": new_rules,
        "new_violations_from_fit": sum(new_rules.values()),
        "lvs": _lvs_summary(lvs),
        "lvs_unexpected_categories": lvs_bad_categories,
    }


# --------------------------------------------------------------------------- #
# Inter-region connectivity -- issue #222 (phase 2 of #219)
# --------------------------------------------------------------------------- #

#: Top-level pin names the composed layout ends up carrying **twice**, once
#: per net, because two electrically separate nets legitimately share a
#: label. Empty since gf180-trng#224: through issue #222, `vss` was the one
#: entry here -- the composed reference wired a top-level `vss` to `ring1`/
#: `ring2`/`combiner_sampler`'s own `vss` pins and left `digital`'s own PDN
#: ground a *separate* internal net that happened to carry the same label
#: (phase 1's own `implicit_regions` gap; see `layout/floorplan/interregion.
#: py`'s own module docstring). #224 closed that gap -- `digital`'s own
#: `vss` is now electrically joined to the same composed net, so there is
#: only one `vss`-labelled net left to promote, not two. Kept as an empty
#: tuple, not removed outright, the same way `ASSEMBLY_INVENTORY_GAP` above
#: stays an empty table: `check_interregion` below still reads this
#: unconditionally, and a future net could reintroduce a genuine multi-label
#: promotion the same way this one existed from #222 to #224.
#:
#: Not a place to absorb an observed extra pin (gf180-trng#309): under klt
#: 0.6.0 the composed stream reported two more pins than the declared
#: interface, a second `clk` and a second `rst_n`. Those are `digital`'s own
#: clock-tree and reset nets, labelled by its pin text at the far edge of the
#: block and *not joined* to the drawn trunk -- the unjoined-endpoint signature
#: this check exists to fail on, so they are reported as problems, never
#: listed here.
DUPLICATE_PIN_NAME_PROMOTIONS: tuple[str, ...] = ()

#: The four supply branches that must never merge (phase 1's own "DO NOT
#: MERGE" invariant, README Mechanism 2). `check_interregion` asserts they
#: are four distinct extracted nets and that no single extracted net name
#: carries two of these tokens -- which is what a shared strap would look
#: like in `klt extract`'s own multi-label net naming.
SUPPLY_NETS = ("vddr1", "vddr2", "vdd", "vddd")


def run_extract_composed(pins: list[str]) -> dict:
    """`klt extract` over the composed, routed floorplan.

    Same shape as `layout/digital/lvs.py`'s own `run_extract`, for the same
    reasons: `--abstract-cells` because the composed reference `.INCLUDE`s
    `digital`'s cell-instance-granularity reference, and `--pins` because
    this layout is otherwise labelled all the way down -- `digital`'s own
    DEF->GDS merge draws a text for essentially every routed net, and each
    analog cell labels its own pins, so without a declared interface `klt
    extract` promotes thousands of internal nodes to top-level pins (2588 of
    them, measured on the unrouted floorplan this issue started from).

    `--pins` is given the composed reference's own `.SUBCKT trng_floorplan`
    header verbatim, so the layout is held to exactly the interface the
    reference declares rather than to a list restated here. From klt 0.6.0
    (klayout-tools#1687) a declared name matches a net carrying it as any
    one component of a `'|'`-joined label set, so `en1` is promoted as
    `en|en1`, `vdd` as `d|vdd`, and so on (`expected_interface`); the
    superseded producers could not name those five and left them internal.
    """
    output = WORK_DIR / "trng_floorplan.extracted.spice"
    return _run_klt([
        "extract", "layout/.work/trng_floorplan.gds",
        "--deck", DECK,
        "--top", "trng_floorplan",
        "--abstract-cells", COMPOSED_ABSTRACT_CELLS,
        "--pins", ",".join(pins),
        "--def-net-names",
        "-o", str(output.relative_to(REPO_ROOT)),
    ])


def expected_interface(
    declared: list[str],
    promotions: tuple[str, ...] | None = None,
) -> tuple[Counter, dict[str, str], list[str]]:
    """The top-level pins `klt extract --pins <declared>` should promote on
    the composed, routed floorplan, derived from the declaration alone.

    Returns `(expected_names, joined_pins, problems)`:

    * `expected_names` -- `Counter` of promoted pin names. Each declared pin
      is one net, named by `interregion.extracted_net_name` (its predicted
      label set, `'|'`-joined and sorted; a pin whose net carries no other
      label keeps its own name), because klt 0.6.0 matches `--pins` against
      any one component label of a joined net (klayout-tools#1687) and
      reports that net under the *joined* name. Each `promotions` entry (a
      drawn net two electrically separate nets legitimately carry, default
      `DUPLICATE_PIN_NAME_PROMOTIONS`) adds one more net of that name.
    * `joined_pins` -- `{declared pin: joined extracted name}` for the pins
      whose net is reported under a name other than their own.
    * `problems` -- the declaration contradicting itself: two declared pins
      predicted onto the same net would be promoted once, not twice, so the
      derivation above would over-count.
    """
    if promotions is None:
        promotions = DUPLICATE_PIN_NAME_PROMOTIONS
    names: Counter = Counter()
    joined: dict[str, str] = {}
    owner: dict[str, str] = {}
    problems: list[str] = []
    for pin in declared:
        extracted_name = interregion.extracted_net_name(pin)
        names[extracted_name] += 1
        if extracted_name != pin:
            joined[pin] = extracted_name
        for label in interregion.extracted_label_set(pin) & set(declared):
            if label in owner and owner[label] != pin:
                problems.append(
                    f"declared pins {owner[label]!r} and {pin!r} are predicted onto "
                    f"the same net (shared label {label!r}); the interface "
                    "derivation would count one promoted net twice"
                )
            owner.setdefault(label, pin)
    for pin in promotions:
        names[interregion.extracted_net_name(pin)] += 1
    return names, dict(sorted(joined.items())), problems


def compare_interface(extracted: dict, expected_names: Counter, pin_count) -> list[str]:
    """Hold an extraction report to the derived interface, exactly: the
    reported `pin_count`, and the multiset of promoted net names (every net
    flagged `pin`) against `expected_names`. An unexpected extra pin or an
    omitted one is reported by name, never absorbed into a count."""
    problems: list[str] = []
    expected_total = sum(expected_names.values())
    nets = extracted.get("nets")
    if nets is not None:
        actual = Counter(net.get("name") or "" for net in nets if net.get("pin"))
        extra = actual - expected_names
        missing = expected_names - actual
        if extra:
            problems.append(
                "klt extract promoted top-level pin(s) the declared interface "
                f"does not predict: {dict(sorted(extra.items()))} -- a name "
                "appearing more often than predicted is a second net carrying "
                "the same label (its endpoints are not electrically joined), "
                "not a legitimate promotion unless it is listed in "
                "DUPLICATE_PIN_NAME_PROMOTIONS"
            )
        if missing:
            problems.append(
                "klt extract did not promote declared pin(s) "
                f"{dict(sorted(missing.items()))} (a declared name that is "
                "absent from the layout, or carried under a different joined "
                "label set than interregion.REGION_CELL_LABELS predicts)"
            )
    if pin_count != expected_total:
        problems.append(
            f"klt extract --top trng_floorplan reports {pin_count} top-level "
            f"pin(s); the declared interface predicts {expected_total} "
            "(one per declared pin, plus DUPLICATE_PIN_NAME_PROMOTIONS)"
        )
    return problems


def check_interregion(wiring_plan: dict) -> dict:
    """Hold the composed, routed floorplan to phase 1's own declaration:
    the nets it says cross a region boundary are electrically joined, the
    four supply branches are not, the top-level interface is the one the
    composed reference declares, and the whole thing LVS-matches that
    reference.

    Four verdicts come out of one extraction plus one `klt lvs` run:

    1. **Connectivity.** `interregion.py` labels every drawn net on its own
       trunk, so exactly one extracted net must carry that label. Two nets
       carrying it means the net's declared endpoints never joined -- which
       is precisely the unrouted floorplan's own measured signature (two
       nets named `clk`, two named `rst_n`, four named `vss`).
    2. **The chip-pin label table.** Each chip-pin net's predicted label set
       (`interregion.REGION_CELL_LABELS`, which the expected pin count below
       is derived from) is compared against the one the extraction reports,
       so that derivation is checked rather than assumed.
    3. **Supply separation.** `vddr1`/`vddr2`/`vdd`/`vddd` must resolve to
       four distinct extracted nets, and no extracted net may carry two of
       those names at once.
    4. **LVS.** The extracted netlist against
       `trng_floorplan.lvs_reference.spice`, both sides flattened
       (`options.flatten_layout`/`flatten_reference`): the layout side is
       flat by construction once the standard cells are abstracted, while
       the reference is four `.SUBCKT` instantiations, so neither can pair
       against the other hierarchically.

    The expected top-level interface is *derived*, not asserted from a
    remembered or observed number (`expected_interface`): each declared pin
    is one promoted net, named by its predicted label set
    (`interregion.extracted_net_name`, KLayout's `'|'`-joined, sorted
    convention -- `en1` -> `en|en1`, `vdd` -> `d|vdd`), plus one extra net
    per `DUPLICATE_PIN_NAME_PROMOTIONS` entry. Since klayout-tools#1687
    (shipped in the DR-0026 producer, klt 0.6.0), `--pins` matches a declared
    name against any one component label of a joined net, so those five
    joined nets are promoted and *counted*; before it they could not be
    named and were subtracted (112 - 5 = 107). Both the count and the
    promoted pin *names* are compared exactly, so an unexpected extra pin
    (for instance a second net carrying the label `clk`) or a missing one
    fails with its identity rather than as a bare count.
    """
    ref_path = floorplan_netlist.LVS_REFERENCE_PATH
    ref_top = floorplan_netlist.TOP_CELL
    declared = _reference_top_pins(ref_path, ref_top)

    expected_names, joined_pins, interface_problems = expected_interface(declared)
    expected_pins = sum(expected_names.values())

    extracted = run_extract_composed(declared)
    net_names = [net.get("name") or "" for net in extracted.get("nets") or ()]

    # `{label: [every extracted net name carrying that label]}`. KLayout
    # joins the labels found on one electrical net into a single `'|'`-
    # separated name, so splitting that name back apart recovers the label
    # set -- which is what the two checks below are actually about.
    nets_by_label: dict[str, list[str]] = {}
    for name in net_names:
        for label in name.split("|"):
            nets_by_label.setdefault(label, []).append(name)

    problems: list[str] = []

    # 1. Connectivity. Every drawn net carries its own label on its trunk,
    # so exactly one extracted net must carry that label. Two nets carrying
    # it means an endpoint pair never joined (the unrouted floorplan's own
    # signature: two nets named `clk`, two named `rst_n`, four named `vss`);
    # zero means the label landed on no conductor at all.
    #
    # A drawn net that reaches `digital` may come back under `digital`'s DEF
    # net name instead of its trunk label (`--def-net-names`; measured under
    # klt 0.6.0, gf180-trng#315: the joined `ring_bit1` net is reported as
    # `ring_bit[0]`), so the carriers are the extracted nets carrying *any*
    # label in `interregion.route_net_labels`. Counting the trunk label alone
    # read a joined `ring_bit*` net as zero carriers and an unjoined one
    # (`ring_bit[1]` plus `q|ring_bit2`) as one -- inverted. This is still a
    # label check; per-endpoint conductor membership is evidenced separately
    # (layout/floorplan/README.md, gf180-trng#315).
    for route in wiring_plan["routes"]:
        accepted = interregion.route_net_labels(
            {"name": route["net"], "endpoints": route["endpoints"]})
        carriers = [name for name in net_names if accepted & set(name.split("|"))]
        # One carrier each, except the one label two electrically separate
        # nets legitimately share -- see `DUPLICATE_PIN_NAME_PROMOTIONS`.
        # Even then the count is exact, so `vss`'s own three region returns
        # failing to join (four carriers, the unrouted floorplan's measured
        # signature) is still caught.
        expected_carriers = 2 if route["net"] in DUPLICATE_PIN_NAME_PROMOTIONS else 1
        if len(carriers) != expected_carriers:
            problems.append(
                f"drawn net {route['net']!r} is carried by {len(carriers)} "
                f"extracted net(s) {carriers} -- expected {expected_carriers}; "
                "more than that means its declared endpoints are not "
                "electrically joined"
            )

    # 2. The chip-pin label table itself (`interregion.REGION_CELL_LABELS`),
    # which the expected pin count above is derived from. Checked against
    # what the extraction actually reports rather than assumed, so a cell
    # that gains or loses a pin label fails here instead of quietly moving
    # the expected count.
    for route in wiring_plan["routes"]:
        if not route["chip_pin"]:
            continue
        expected = interregion.extracted_label_set(route["net"])
        for carrier in nets_by_label.get(route["net"], []):
            found = set(carrier.split("|"))
            if found != expected:
                problems.append(
                    f"chip-pin net {route['net']!r} came back labelled "
                    f"{sorted(found)}; interregion.REGION_CELL_LABELS predicts "
                    f"{sorted(expected)} -- the predicted set is what the "
                    "expected pin count is derived from, so it has to be "
                    "corrected rather than ignored"
                )

    # 3. Supply separation (phase 1's DO-NOT-MERGE invariant). A shared
    # strap would show up as one extracted net carrying two supply labels.
    merged_supplies = sorted(
        name for name in net_names
        if sum(token in name.split("|") for token in SUPPLY_NETS) > 1
    )
    if merged_supplies:
        problems.append(
            "extracted net(s) carrying two supply-branch labels at once (a "
            f"shared strap before the star point): {merged_supplies}"
        )
    supply_names = {
        name: (nets_by_label.get(name) or [None])[0] for name in SUPPLY_NETS
    }
    resolved = [name for name, found in supply_names.items() if found is not None]
    if len(set(supply_names[name] for name in resolved)) != len(resolved):
        problems.append(
            f"two supply branches resolve to the same extracted net: {supply_names}"
        )

    pin_count = extracted.get("pin_count")
    problems.extend(interface_problems)
    problems.extend(compare_interface(extracted, expected_names, pin_count))

    lvs = run_lvs(
        None, "trng_floorplan", ref_path, ref_top, "trng_floorplan",
        layout_netlist=WORK_DIR / "trng_floorplan.extracted.spice",
        options={"flatten_layout": True, "flatten_reference": True},
    )
    lvs_categories = set((lvs.get("category_counts") or {}).keys())
    lvs_bad = sorted(lvs_categories - ALLOWED_LVS_CATEGORIES - {"topology.flattened"})
    if lvs["status"] != "match" or lvs_bad:
        problems.append(
            f"composed LVS is {lvs['status']} with "
            f"{lvs.get('mismatch_count')} mismatch(es); unexpected categories "
            f"{lvs_bad}"
        )

    return {
        "declared_pins": len(declared),
        "joined_name_pins": joined_pins,
        "duplicate_pin_name_promotions": list(DUPLICATE_PIN_NAME_PROMOTIONS),
        "expected_pin_count": expected_pins,
        "extract": {
            "status": extracted.get("status"),
            "device_count": extracted.get("device_count"),
            "net_count": extracted.get("net_count"),
            "pin_count": pin_count,
            "abstracted_cell_types": len(extracted.get("abstracted_cells") or ()),
        },
        "drawn_nets": [route["net"] for route in wiring_plan["routes"]],
        "supply_branch_nets": supply_names,
        "lvs": _lvs_summary(lvs),
        "lvs_unexpected_categories": lvs_bad,
        "problems": problems,
    }


# --------------------------------------------------------------------------- #
# Area model
# --------------------------------------------------------------------------- #


def load_stdcell_areas(pdk) -> tuple[dict[str, float], Path]:
    lef = (
        pdk.path
        / "libs.ref"
        / area_estimate.STDCELL_LIB
        / "lef"
        / f"{area_estimate.STDCELL_LIB}.lef"
    )
    if not lef.is_file():
        raise FlowError(f"standard-cell LEF not found at {lef}")
    return area_estimate.load_cell_areas(lef), lef


def stdcell_area(areas: dict[str, float], suffix: str) -> float:
    key = f"{area_estimate.STDCELL_LIB}__{suffix}"
    if key not in areas:
        raise FlowError(f"{key} not found in the LEF")
    return areas[key]


def digital_inventory() -> tuple[Counter, list[tuple[str, Counter, bool]]]:
    """The three digital blocks' cell inventories, from the one copy of them."""
    per_block: list[tuple[str, Counter, bool]] = []
    shipped: Counter = Counter()
    for name, inventory, is_shipped in digital.BLOCKS:
        counts: Counter = Counter()
        for entry in inventory:
            counts.update(entry[1])
        per_block.append((name, counts, is_shipped))
        if is_shipped:
            shipped.update(counts)
    return shipped, per_block


# --------------------------------------------------------------------------- #
# The flow, stage by stage
#
# `build()` at the end of this section is the sequence of these, and nothing
# else. Each function below is one of the numbered stages that function used
# to carry inline, taking and returning exactly the values the later stages
# read. Stages 1 and 5 -- the inventories and the area rollup -- shell out to
# no tool, so they are exercised on every push by
# `layout/tests/test_floorplan_stages.py`; every other stage needs `klt` and
# an installed PDK and is covered by the whole-report comparison this script
# performs in its default mode.
# --------------------------------------------------------------------------- #


def region_inventories(
    core: dict[str, list[str]], sampler: dict[str, list[str]]
) -> dict[str, Counter]:
    """Stage 1: each isolation region's cell inventory, expanded from the
    committed netlists rather than typed in here. Tool-free."""
    inventories: dict[str, Counter] = {
        "ring1": instance_counts(core, "ro_array_core", "xr1"),
        "ring2": instance_counts(core, "ro_array_core", "xr2"),
        # `ro_buf` (issue #144): `design/ro_array_core.spice`'s `xb1`/`xb2`
        # are `vdd`-supplied per DR-0018, so they are inventoried in this
        # region and not in `ring1`/`ring2`. Read from the netlist by cell
        # name -- `all_instances_of` -- rather than by instance name, so a
        # third buffer appearing in a future export is counted without an
        # edit here.
        "combiner_sampler": (
            instance_counts(core, "ro_array_core", "xa1")
            + all_instances_of(core, "ro_array_core", "ro_buf")
            + all_instances_of(sampler, "sampler_core", "sampler_dff")
        ),
    }
    return inventories


def starve_geometries(core: dict[str, list[str]]) -> dict[str, dict]:
    """Stage 1: the two rings' series starve-device geometry, from the same
    netlist. Tool-free -- stage 2 is what measures a footprint for it."""
    return {
        "ring1": starve_geometry(core, "ro_array_core", "xr1"),
        "ring2": starve_geometry(core, "ro_array_core", "xr2"),
    }


def measure_starve_devices(starve: dict[str, dict], variant: str) -> dict[str, dict]:
    """Stage 2: generate and DRC each distinct starve device once, keyed by
    flavour and drawn geometry, and return its measured footprint. No
    standard cell represents these, so they are priced from real geometry."""
    print("== starve devices ==")
    device_footprints: dict[str, dict] = {}
    for region_id, geometry in starve.items():
        for flavor in ("nfet", "pfet"):
            key = f"{flavor}_w{geometry['w_um']:.3f}_l{geometry['l_um']:.3f}"
            if key in device_footprints:
                continue
            stem = f"fp_dev_{key}".replace(".", "p")
            response = gen_mos(flavor, geometry["w_um"], geometry["l_um"], variant, stem)
            box = response["bbox_um"]
            area = (box["x1"] - box["x0"]) * (box["y1"] - box["y0"])
            drc = run_drc(f"layout/.work/{stem}.gds")
            device_footprints[key] = {
                "flavor": flavor,
                "drawn_w_um": geometry["w_um"],
                "generated_w_um": max(geometry["w_um"], GEN_MIN_W_UM),
                "l_um": geometry["l_um"],
                "footprint_um2": round(area, 4),
                "drc_status": drc.get("status"),
                "drc_rule_counts": drc.get("rule_counts"),
            }
            print(
                f"  {flavor} W={geometry['w_um']:.3f} (generated at "
                f"{max(geometry['w_um'], GEN_MIN_W_UM):.2f}) L={geometry['l_um']:.2f}"
                f" -> {area:8.3f} um^2   drc {drc.get('status')}"
            )
    print()
    return device_footprints


def starve_area(
    starve: dict[str, dict],
    device_footprints: dict[str, dict],
    region_id: str,
    flavor: str,
) -> float:
    """One starve device's measured footprint, as stage 3 prices it."""
    geometry = starve[region_id]
    key = f"{flavor}_w{geometry['w_um']:.3f}_l{geometry['l_um']:.3f}"
    return device_footprints[key]["footprint_um2"]


def build_regions(
    inventories: dict[str, Counter],
    digital_cells: Counter,
    digital_blocks: list[tuple[str, Counter, bool]],
    stdcells: dict[str, float],
    starve: dict[str, dict],
    device_footprints: dict[str, dict],
) -> list[dict]:
    """Stage 3: per-region cell area, placed area and the guarded footprint
    each region's guard ring will be sized to -- the region's own committed
    assembled geometry's bounding box, which every declared region must
    have mapped in `ASSEMBLED_RING_GDS` (issue #1045 retired the
    area/utilisation estimate's square fallback for a region without
    one)."""
    unmapped = [
        spec["id"] for spec in REGIONS if spec["id"] not in ASSEMBLED_RING_GDS
    ]
    if unmapped:
        raise FlowError(
            "no assembled GDS mapped in ASSEMBLED_RING_GDS for region(s) "
            + ", ".join(f"'{rid}'" for rid in unmapped)
            + " -- since issue #1045 retired the sqrt(cell_area_um2 / "
            "geometry_utilisation) square fallback, every declared region "
            "needs a committed assembly to be sized from"
        )
    regions: list[dict] = []
    for spec in REGIONS:
        rid = spec["id"]
        if rid == "digital":
            cell_area = sum(stdcell_area(stdcells, k) * v for k, v in digital_cells.items())
            breakdown = [
                {
                    "cell": name,
                    "count": sum(counts.values()),
                    "area_um2": round(
                        sum(stdcell_area(stdcells, k) * v for k, v in counts.items()), 2
                    ),
                    "shipped": is_shipped,
                }
                for name, counts, is_shipped in digital_blocks
            ]
            contents = f"{sum(digital_cells.values())} standard cells"
            cell_count = sum(digital_cells.values())
        else:
            cell_area = 0.0
            breakdown = []
            for cell, count in sorted(inventories[rid].items()):
                model = CELL_MODEL[cell]
                unit = stdcell_area(stdcells, model["stdcell"])
                for flavor in model["starve"]:
                    unit += starve_area(
                        starve,
                        device_footprints,
                        rid if rid.startswith("ring") else "ring1",
                        flavor,
                    )
                cell_area += unit * count
                breakdown.append({
                    "cell": cell,
                    "count": count,
                    "priced_as": model["stdcell"]
                    + ("".join(f" + {f} starve" for f in model["starve"])),
                    "unit_um2": round(unit, 3),
                    "area_um2": round(unit * count, 2),
                    "shipped": True,
                })
            contents = " + ".join(
                f"{c}x {n}" for n, c in sorted(inventories[rid].items())
            )
            cell_count = sum(inventories[rid].values())

        placed = {f"{int(u * 100)}pct": cell_area / u for u in UTILISATION}
        side = round(math.sqrt(cell_area / GEOMETRY_UTILISATION), 2)

        # The guarded-region footprint below: the region's own real
        # assembled geometry (`ASSEMBLED_RING_GDS` -- issue #119, Option A
        # for `ring1`/`ring2`; issue #135, Option A for
        # `combiner_sampler`; #209/#210 for `digital`). This is what
        # `gen_guard_ring` below actually encloses -- `footprint_source`
        # records where it came from and what the area/utilisation
        # estimate alone would have given.
        gds_path = ASSEMBLED_RING_GDS[rid]
        bbox = read_gds_bbox(gds_path)
        inner_w_um = round(bbox["x1"] - bbox["x0"], 3)
        inner_h_um = round(bbox["y1"] - bbox["y0"], 3)
        footprint_source = {
            "kind": "assembled_gds",
            "note": (
                "sized from the committed, DRC/LVS-clean assembled "
                "row's own bounding box (issue #119), not from the "
                "area/utilisation estimate's sqrt(cell_area_um2 / "
                "geometry_utilisation) square -- see this region's own "
                "cell_area_um2/placed_area_um2 above for what that "
                f"estimate alone would have given ({side:.2f} x "
                f"{side:.2f} um)"
            ),
            "gds": str(gds_path.relative_to(REPO_ROOT)),
            "cell_name": bbox["cell_name"],
            "bbox_um": {
                "x0": bbox["x0"], "y0": bbox["y0"],
                "x1": bbox["x1"], "y1": bbox["y1"],
            },
        }
        # Disclose, in the committed artefact itself, any cell this
        # region's inventory prices that the assembly the footprint was
        # measured from does not contain (issue #144) -- see
        # `ASSEMBLY_INVENTORY_GAP`'s own docstring.
        missing = tuple(
            cell
            for cell in ASSEMBLY_INVENTORY_GAP.get(rid, ())
            if cell in inventories[rid]
        )
        if missing:
            footprint_source["inventoried_but_not_in_assembly"] = {
                "cells": {cell: inventories[rid][cell] for cell in missing},
                "note": (
                    "these cells are counted in this region's cell/placed "
                    "area above and are drawn and verified standalone "
                    "under layout/cells/, but they are NOT present in the "
                    "assembled GDS this region's guarded footprint was "
                    "measured from -- so the region is budgeted for them, "
                    "not yet drawn with them. See layout/floorplan/"
                    "floorplan.py's ASSEMBLY_INVENTORY_GAP for why, and "
                    "layout/README.md for the standing inventory."
                ),
            }

        regions.append({
            **{k: v for k, v in spec.items() if k != "source"},
            "contents": contents,
            "cell_count": cell_count,
            "breakdown": breakdown,
            "cell_area_um2": round(cell_area, 2),
            "placed_area_um2": {k: round(v, 2) for k, v in placed.items()},
            "footprint_source": footprint_source,
            "inner_w_um": inner_w_um,
            "inner_h_um": inner_h_um,
        })
    return regions


def generate_guard_rings(regions: list[dict], variant: str) -> float | None:
    """Stage 4: one `klt gen guard_ring` per region, sized to that region's
    footprint. Fills each region's guarded dimensions in place and returns
    the database unit `klt gen` resolved from this PDK, which the composition
    below reuses rather than restating."""
    print("== guard rings ==")
    #: The database unit `klt gen` resolved from this PDK for the guard
    #: rings -- reused for the hand-drawn inter-region wiring below rather
    #: than restated, so both halves of the composition are written at the
    #: same dbu and `gen-compose` never has to rescale one onto the other
    #: (klayout-tools#1514/#1516).
    guard_dbu_um: float | None = None
    for region in regions:
        rid = region["id"]
        # Every region reserves `RING_PLACEMENT_CLEARANCE_UM` of clearance
        # between the guard ring's own inner wall and the real ring content
        # placed inside it (below) by growing the guard ring's *inner*
        # cavity and shrinking its own band width by the same amount -- the
        # two cancel, so the *outer* (guarded) footprint stays exactly what
        # issue #119 already committed (see that constant's own docstring).
        clearance = RING_PLACEMENT_CLEARANCE_UM
        ring_band_um = round(GUARD_RING_WIDTH_UM - clearance, 3)
        gen_inner_w = round(region["inner_w_um"] + 2 * clearance, 3)
        gen_inner_h = round(region["inner_h_um"] + 2 * clearance, 3)

        response = gen_guard_ring(rid, gen_inner_w, gen_inner_h, variant, ring_band_um)

        reported_min = (response.get("drc_hints") or {}).get("min_spacing_um")
        if reported_min is not None and reported_min > clearance:
            raise FlowError(
                f"region '{rid}': klt gen guard_ring's own "
                f"drc_hints.min_spacing_um ({reported_min} um) exceeds "
                f"this module's RING_PLACEMENT_CLEARANCE_UM "
                f"({clearance} um) -- see that constant's own docstring "
                "for why this must not be silently ignored"
            )
        region["ring_placement_clearance_um"] = clearance
        region["ring_band_width_um"] = ring_band_um
        region["inner_w_um"] = gen_inner_w
        region["inner_h_um"] = gen_inner_h

        if guard_dbu_um is None:
            guard_dbu_um = response.get("dbu_um")

        box = response["bbox_um"]
        region["guarded_w_um"] = round(box["x1"] - box["x0"], 3)
        region["guarded_h_um"] = round(box["y1"] - box["y0"], 3)
        region["guarded_area_um2"] = round(
            region["guarded_w_um"] * region["guarded_h_um"], 2
        )
        region["guard_taps"] = response.get("device_count")
        (WORK_DIR / f"fp_guard_{region['id']}.json").write_text(
            json.dumps(response, indent=2) + "\n"
        )

        report_name, content_bbox = write_ring_content_report(region)
        region["ring_content_report"] = report_name
        region["ring_content_bbox_um"] = content_bbox

        print(
            f"  {region['id']:<18} inner {region['inner_w_um']:8.2f} x "
            f"{region['inner_h_um']:8.2f} -> guarded {region['guarded_w_um']:8.2f} x "
            f"{region['guarded_h_um']:8.2f} um ({region['guard_taps']} taps)"
        )
    print()
    return guard_dbu_um


def measure_ring_fit(regions: list[dict], variant: str) -> dict[str, dict]:
    """Stage 4b: does the real geometry fit where it's reserved, DRC- and
    LVS-clean?

    The area/utilisation estimate never checked that
    the geometry it priced actually fits where the floorplan reserves it
    for -- that gap is what issue #119 opened (DRC only); issue #110 (the
    actual placement) extends the same check to `klt lvs`, since a
    DRC-clean fit turned out not to be a connectivity-clean one at zero
    clearance (`RING_PLACEMENT_CLEARANCE_UM`'s own docstring). For every
    region, compose that region's own guard ring with its real assembled
    geometry (`ASSEMBLED_RING_GDS`) and run both (`check_ring_fit`).
    """
    print("== ring fit (issue #119, DRC; issue #110, + LVS) ==")
    ring_fit: dict[str, dict] = {}
    for region in regions:
        rid = region["id"]
        fit = check_ring_fit(region, ASSEMBLED_RING_GDS[rid], variant)
        ring_fit[rid] = fit
        print(
            f"  {rid:<10} composed drc {fit['composed']['status']} "
            f"({fit['composed']['violation_count']} violations), "
            f"{fit['new_violations_from_fit']} introduced by the fit "
            f"(ring alone: {fit['ring_standalone']['status']}, "
            f"{fit['ring_standalone']['violation_count']}); "
            f"lvs {fit['lvs']['status']} "
            f"({fit['lvs']['mismatch_count']} mismatches, "
            f"unexpected categories: {fit['lvs_unexpected_categories'] or 'none'})"
        )
    print()
    return ring_fit


def compose_and_check(
    regions: list[dict],
    variant: str,
    guard_dbu_um: float | None,
    ring_fit: dict[str, dict],
) -> dict:
    """Stage 4c: place every region's guard ring, and (for a region with one)
    its own real assembled content, into one stream (issue #110: the
    "place ... inside the guarded regions" half of that issue's own scope;
    issue #16's floorplan abstract only ever placed empty guard rings before
    it), then DRC the result against each assembled region's own standalone
    baseline."""
    print("== composition ==")
    request, composed, wiring = compose(regions, variant, guard_dbu_um)
    box = composed["bbox_um"]
    print(
        f"  row bbox {box['x1'] - box['x0']:.2f} x {box['y1'] - box['y0']:.2f} um, "
        f"{ISOLATION_CHANNEL_UM:.0f} um channels"
    )
    print(
        f"  inter-region wiring: {len(wiring['routes'])} net(s), "
        f"{len(wiring['shapes'])} shape(s), {len(wiring['labels'])} net "
        f"label(s), bbox {wiring['bbox_um']['x0']:.2f} .. "
        f"{wiring['bbox_um']['x1']:.2f} x {wiring['bbox_um']['y0']:.2f} .. "
        f"{wiring['bbox_um']['y1']:.2f} um"
    )

    drc = run_drc("layout/.work/trng_floorplan.gds")

    # Composition baseline: the composed abstract's DRC also reports whatever
    # each assembled region's own standalone DRC already reports. The
    # baseline sums those standalone per-rule counts
    # (`ring_fit[rid]["ring_standalone"]["rule_counts"]`, from
    # `check_ring_fit`) across every assembled region; the composed layout
    # is then held to "new violations only" -- the positive per-rule
    # increase of its own counts over that baseline (the same principle
    # issue #119's `check_ring_fit` established for the pairwise fit). The
    # values live in `layout/floorplan/reports/ring_fit.json` and
    # `layout/floorplan/reports/floorplan.drc.json`, not in this comment.
    #
    # `new_violations_from_composition.note` in the committed report
    # says "the comment above where this is computed in build()" -- this
    # comment, which moved out of `build()` into this stage function with
    # the code it explains. That sentence is a committed report *value*,
    # compared field-for-field against `reports/floorplan.drc.json`, so it
    # is left exactly as it was rather than reworded here.
    baseline_rules: Counter = Counter()
    for rid in ASSEMBLED_RING_GDS:
        baseline_rules.update(Counter(ring_fit[rid]["ring_standalone"]["rule_counts"] or {}))
    composed_rules = Counter(drc.get("rule_counts") or {})
    new_from_composition = {
        rule: count for rule, count in (composed_rules - baseline_rules).items()
    }

    print(
        f"  drc {drc.get('status')} ({drc.get('violation_count')} violations, "
        f"{sum(new_from_composition.values())} not already present in each "
        "assembled region's own standalone DRC)"
    )
    print()
    return {
        "request": request,
        "composed": composed,
        "wiring": wiring,
        "drc": drc,
        "baseline_rules": baseline_rules,
        "new_from_composition": new_from_composition,
    }


def report_interregion(wiring: dict) -> dict:
    """Stage 4d: inter-region connectivity (issue #222). Extract the composed,
    routed stream and hold it to phase 1's own declaration -- the declared
    nets joined, the four supply branches not, the top-level interface the
    composed reference declares, and `klt lvs` against that reference."""
    print("== inter-region connectivity (issue #222) ==")
    interregion_check = check_interregion(wiring)
    print(
        f"  extract pin_count {interregion_check['extract']['pin_count']} "
        f"(expected {interregion_check['expected_pin_count']}), "
        f"{interregion_check['extract']['net_count']} nets, "
        f"{interregion_check['extract']['device_count']} devices"
    )
    print(
        f"  lvs {interregion_check['lvs']['status']} "
        f"({interregion_check['lvs']['mismatch_count']} mismatches, "
        f"unexpected categories: "
        f"{interregion_check['lvs_unexpected_categories'] or 'none'})"
    )
    print()
    return interregion_check


def isolation_channels(regions: list[dict]) -> list[dict]:
    """Stage 5: the isolation channel between each pair of neighbours.

    A channel is charged at its declared width times the height of the taller
    of the two regions it separates. Charging every channel the full row
    height instead would bill the two 17 um rings for the digital block's
    354 um -- an artefact of the 1-D row the composer supports, not a
    property of the floorplan. Tool-free.
    """
    channels = []
    for left, right in zip(regions, regions[1:]):
        span = max(left["guarded_h_um"], right["guarded_h_um"])
        channels.append({
            "between": [left["id"], right["id"]],
            "width_um": ISOLATION_CHANNEL_UM,
            "span_um": span,
            "area_um2": round(ISOLATION_CHANNEL_UM * span, 2),
        })
    return channels


def _subtotal(regions: list[dict], channels: list[dict], predicate) -> dict:
    """One `rollup.subtotals` entry: the regions `predicate` picks, plus only
    the channels that lie wholly between two of them."""
    picked = [r for r in regions if predicate(r)]
    ids = {r["id"] for r in picked}
    channel_area = sum(
        c["area_um2"] for c in channels if set(c["between"]) <= ids
    )
    guarded = sum(r["guarded_area_um2"] for r in picked)
    return {
        "regions": sorted(ids),
        "cell_area_um2": round(sum(r["cell_area_um2"] for r in picked), 2),
        "guarded_area_um2": round(guarded, 2),
        "isolation_channel_area_um2": round(channel_area, 2),
        "area_um2": round(guarded + channel_area, 2),
        "share_of_budget_pct": round(
            100.0 * (guarded + channel_area) / AREA_BUDGET_UM2, 2
        ),
    }


def build_rollup(
    regions: list[dict],
    channels: list[dict],
    row_bbox: dict,
    digital_blocks: list[tuple[str, Counter, bool]],
    stdcells: dict[str, float],
) -> dict:
    """Stage 5: the area rollup against the README `Area` row. Tool-free --
    every input is already measured by the stages above."""
    guarded_total = sum(region["guarded_area_um2"] for region in regions)
    channel_total = sum(channel["area_um2"] for channel in channels)
    cell_total = sum(region["cell_area_um2"] for region in regions)

    rollup = {
        "budget_um2": AREA_BUDGET_UM2,
        "cell_area_um2": round(cell_total, 2),
        "isolation_channel_um": ISOLATION_CHANNEL_UM,
        "channels": channels,
        "guarded_region_area_um2": round(guarded_total, 2),
        "isolation_channel_area_um2": round(channel_total, 2),
        "floorplan_area_um2": round(guarded_total + channel_total, 2),
        "row_bbox_um": {
            "w": round(row_bbox["x1"] - row_bbox["x0"], 3),
            "h": round(row_bbox["y1"] - row_bbox["y0"], 3),
        },
        "placed_area_um2": {
            f"{int(u * 100)}pct": round(sum(r["placed_area_um2"][f"{int(u*100)}pct"] for r in regions), 2)
            for u in UTILISATION
        },
        "subtotals": {
            "analog": _subtotal(regions, channels, lambda r: r["role"] in ("entropy", "boundary")),
            "digital": _subtotal(regions, channels, lambda r: r["role"] == "deterministic"),
        },
    }
    rollup["share_of_budget_pct"] = round(
        100.0 * rollup["floorplan_area_um2"] / AREA_BUDGET_UM2, 1
    )

    # The DR-0016 per-ring liveness monitor is shipped RTL (#71) but
    # `digital_power_estimate.BLOCKS` still carries it as not-shipped, so it
    # is not in the totals above. Priced separately rather than either
    # silently included or silently dropped.
    liveness = next(
        (counts for name, counts, shipped in digital_blocks if not shipped), Counter()
    )
    liveness_area = sum(stdcell_area(stdcells, k) * v for k, v in liveness.items())
    rollup["excluded"] = {
        "ring_liveness_monitor_DR0016": {
            "cells": sum(liveness.values()),
            "cell_area_um2": round(liveness_area, 2),
            "note": (
                "shipped by #71 but flagged shipped=False in "
                "design/digital_power_estimate.BLOCKS; excluded from the "
                "totals above so this script reports exactly what that "
                "inventory declares"
            ),
        }
    }
    return rollup


def write_normalised_gds() -> str:
    """Timestamp-normalise the composed stream, keep the normalised copy
    beside it, and return the sha256 the report commits."""
    gds = normalise_gds((WORK_DIR / "trng_floorplan.gds").read_bytes())
    (WORK_DIR / "trng_floorplan.norm.gds").write_bytes(gds)
    return hashlib.sha256(gds).hexdigest()


def build(pdk) -> dict:
    """Run every stage, in order, and return the report that gets
    committed/compared. Each stage is one function above, named for the
    numbered banner it used to be introduced by."""
    variant = pdk.variant
    stdcells, lef = load_stdcell_areas(pdk)

    core = read_subckts(REPO_ROOT / "design" / "ro_array_core.spice")
    sampler = read_subckts(REPO_ROOT / "design" / "sampler_core.spice")

    inventories = region_inventories(core, sampler)
    digital_cells, digital_blocks = digital_inventory()
    starve = starve_geometries(core)

    device_footprints = measure_starve_devices(starve, variant)
    regions = build_regions(
        inventories, digital_cells, digital_blocks, stdcells, starve, device_footprints
    )
    guard_dbu_um = generate_guard_rings(regions, variant)
    ring_fit = measure_ring_fit(regions, variant)
    composition = compose_and_check(regions, variant, guard_dbu_um, ring_fit)
    wiring = composition["wiring"]
    interregion_check = report_interregion(wiring)

    channels = isolation_channels(regions)
    rollup = build_rollup(
        regions,
        channels,
        composition["composed"]["bbox_um"],
        digital_blocks,
        stdcells,
    )

    gds_sha256 = write_normalised_gds()

    return {
        "_comment": (
            "Generated by layout/floorplan/floorplan.py -- re-run it to reproduce. "
            "This is an inventory estimate with a stated method, not a synthesis "
            "or a layout result; see that script's module docstring and "
            "layout/floorplan/README.md."
        ),
        "deck": DECK,
        "stdcell_library": area_estimate.STDCELL_LIB,
        "stdcell_lef": str(lef.relative_to(pdk.path)),
        "utilisation": list(UTILISATION),
        "geometry_utilisation": GEOMETRY_UTILISATION,
        "device_footprints": device_footprints,
        "regions": regions,
        "rollup": rollup,
        "composition": {
            "request": composition["request"],
            "response": composition["composed"],
            "gds_sha256_timestamp_normalised": gds_sha256,
        },
        "drc": composition["drc"],
        "drc_new_violations_from_composition": {
            "rule_counts": composition["new_from_composition"],
            "count": sum(composition["new_from_composition"].values()),
            "baseline_rule_counts": dict(composition["baseline_rules"]),
            "note": (
                "the composed abstract's own DRC minus each assembled "
                "ring's own standalone DRC (issue #110) -- see the comment "
                "above where this is computed in build()"
            ),
        },
        "ring_fit": ring_fit,
        "interregion": {
            "routes": wiring["routes"],
            "wiring_bbox_um": wiring["bbox_um"],
            "shape_count": len(wiring["shapes"]),
            "net_labels": [label["text"] for label in wiring["labels"]],
            "check": interregion_check,
        },
    }


# --------------------------------------------------------------------------- #
# Reporting
# --------------------------------------------------------------------------- #


def print_report(report: dict) -> None:
    print("== area ==")
    header = (
        f"| {'region':<24} | {'cells':>7} | {'cell um^2':>10} | "
        f"{'placed 60%':>11} | {'guarded':>10} |"
    )
    print(header)
    print("|" + "-" * (len(header) - 2) + "|")
    for region in report["regions"]:
        cells = region["cell_count"]
        print(
            f"| {region['title'][:24]:<24} | {cells:>7} | {region['cell_area_um2']:>10.1f} | "
            f"{region['placed_area_um2']['60pct']:>11.1f} | "
            f"{region['guarded_area_um2']:>10.1f} |"
        )
    print("|" + "-" * (len(header) - 2) + "|")
    rollup = report["rollup"]
    print(
        f"| {'TOTAL':<24} | {'':>7} | {rollup['cell_area_um2']:>10.1f} | "
        f"{rollup['placed_area_um2']['60pct']:>11.1f} | "
        f"{rollup['guarded_region_area_um2']:>10.1f} |"
    )
    print()
    for channel in rollup["channels"]:
        left, right = channel["between"]
        print(f"  channel {left} | {right}: {channel['width_um']:.0f} um x "
              f"{channel['span_um']:.1f} um = {channel['area_um2']:.1f} um^2")
    print()
    analog = rollup["subtotals"]["analog"]
    dig = rollup["subtotals"]["digital"]
    print(f"  entropy source + isolation : {analog['area_um2']:>9.1f} um^2 "
          f"= {analog['share_of_budget_pct']:>6.2f}% of the Area row")
    print(f"  digital section            : {dig['area_um2']:>9.1f} um^2 "
          f"= {dig['share_of_budget_pct']:>6.2f}% of the Area row")
    print(f"  floorplan area             : {rollup['floorplan_area_um2']:>9.1f} um^2 "
          f"= {rollup['floorplan_area_um2'] / 1e6:.5f} mm^2 "
          f"= {rollup['share_of_budget_pct']:.1f}% of the "
          f"{rollup['budget_um2'] / 1e6:.3f} mm^2 row")
    new_drc = report["drc_new_violations_from_composition"]
    print(f"  composed row bbox          : {rollup['row_bbox_um']['w']:.1f} x "
          f"{rollup['row_bbox_um']['h']:.1f} um (DRC {report['drc'].get('status')}, "
          f"{new_drc['count']} new vs. each assembled region's own "
          "standalone DRC)")
    excluded = rollup["excluded"]["ring_liveness_monitor_DR0016"]
    print(f"  excluded: DR-0016 ring-liveness monitor, {excluded['cells']} cells, "
          f"{excluded['cell_area_um2']:.1f} um^2 cell area")
    print()
    for rid, fit in report.get("ring_fit", {}).items():
        print(
            f"  ring fit {rid:<10}: composed drc {fit['composed']['status']}, "
            f"{fit['new_violations_from_fit']} new violation(s) from the fit "
            f"(ring alone: {fit['ring_standalone']['status']}, "
            f"{fit['ring_standalone']['violation_count']} pre-existing); "
            f"lvs {fit['lvs']['status']} ({fit['lvs']['mismatch_count']} "
            f"mismatches, unexpected categories: "
            f"{fit['lvs_unexpected_categories'] or 'none'})"
        )
    if report.get("ring_fit"):
        print()

    interregion_report = report.get("interregion")
    if interregion_report:
        check = interregion_report["check"]
        print(
            f"  inter-region     : {len(interregion_report['routes'])} net(s) "
            f"drawn across the isolation channels, "
            f"{interregion_report['shape_count']} shapes; extract "
            f"{check['extract']['pin_count']} top-level pin(s) "
            f"(expected {check['expected_pin_count']}), lvs "
            f"{check['lvs']['status']} ({check['lvs']['mismatch_count']} "
            f"mismatches, unexpected categories: "
            f"{check['lvs_unexpected_categories'] or 'none'})"
        )
        print()


def print_table() -> None:
    print(f"{'region':<20} {'supply':<8} {'role':<14} contents")
    print("-" * 78)
    for spec in REGIONS:
        source = spec["source"][0]
        print(f"{spec['id']:<20} {spec['supply']:<8} {spec['role']:<14} from {source}")
    print()
    print(f"isolation channel between neighbouring regions: {ISOLATION_CHANNEL_UM:.0f} um")
    print(f"guard ring: {GUARD_RING_WIDTH_UM:.1f} um tap, contacts every "
          f"{GUARD_CONTACT_PITCH_UM:.0f} um, p-substrate tie (no well)")


# --------------------------------------------------------------------------- #
# Committed artefacts
# --------------------------------------------------------------------------- #

#: `klt` echoes absolute or scratch paths back into its own responses, and the
#: PDK path is machine state. Both are dropped before a report is committed or
#: compared -- nothing else is.
_VOLATILE_KEYS = ("gds_path", "file", "generated_at", "path")


def _stable(payload):
    if isinstance(payload, dict):
        return {
            key: _stable(value)
            for key, value in payload.items()
            if key not in _VOLATILE_KEYS
        }
    if isinstance(payload, list):
        return [_stable(item) for item in payload]
    return payload


ARTEFACTS = {
    "area.json": lambda report: {
        key: report[key]
        for key in ("_comment", "stdcell_library", "stdcell_lef", "utilisation",
                    "geometry_utilisation", "device_footprints", "regions", "rollup")
    },
    # `response` is the `klt gen-compose` envelope; its machine-local PDK
    # discovery provenance is stripped by the shared helper (issue #897), not
    # by adding `source` to the recursive `_VOLATILE_KEYS` filter.
    "compose.json": lambda report: {
        **report["composition"],
        "response": committed_pdk_provenance(report["composition"]["response"]),
    },
    "floorplan.drc.json": lambda report: {
        "drc": report["drc"],
        "new_violations_from_composition": report["drc_new_violations_from_composition"],
    },
    # Issue #119's own check: does the real, committed ring geometry
    # actually fit inside the region its own guarded footprint reserves,
    # DRC-clean? Issue #110 extends it to `klt lvs` too. One entry per
    # region in `ASSEMBLED_RING_GDS`.
    "ring_fit.json": lambda report: report["ring_fit"],
    # Issue #222's own check: what was actually drawn across the isolation
    # channels for each of phase 1's declared nets, and the extraction /
    # pin-count / LVS verdict over the composed, routed result.
    "interregion.json": lambda report: report["interregion"],
}

_REGENERATE = "-- re-run `python3 layout/floorplan/floorplan.py --write`"


def write_artefacts(report: dict) -> list[Path]:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    written = []
    for name, project in ARTEFACTS.items():
        path = REPORT_DIR / name
        path.write_text(json.dumps(_stable(project(report)), indent=2) + "\n")
        written.append(path)
    gds = FLOORPLAN_DIR / "trng_floorplan.gds"
    gds.write_bytes((WORK_DIR / "trng_floorplan.norm.gds").read_bytes())
    written.append(gds)
    return written


def compare_artefacts(report: dict) -> list[str]:
    drift: list[str] = []
    for name, project in ARTEFACTS.items():
        path = REPORT_DIR / name
        if not path.exists():
            drift.append(f"{path.relative_to(REPO_ROOT)} is missing {_REGENERATE}")
            continue
        if json.loads(path.read_text()) != json.loads(
            json.dumps(_stable(project(report)))
        ):
            drift.append(
                f"{path.relative_to(REPO_ROOT)} does not match this run {_REGENERATE}"
            )
    gds = FLOORPLAN_DIR / "trng_floorplan.gds"
    if not gds.exists():
        drift.append(f"{gds.relative_to(REPO_ROOT)} is missing {_REGENERATE}")
    elif gds.read_bytes() != (WORK_DIR / "trng_floorplan.norm.gds").read_bytes():
        drift.append(f"{gds.relative_to(REPO_ROOT)} does not match this run {_REGENERATE}")
    return drift


def _preflight_checks(*, write: bool) -> bool:
    """Tool-free preflight checks; print diagnostics and return False on failure."""
    # Issue #221's own self-check: the declared inter-region net list
    # (`design/floorplan_netlist.py`) against the four regions' own
    # committed reference netlists, and the committed composed LVS
    # reference against what that declaration currently generates. Neither
    # needs `klt` or a PDK, so both run before the tool-availability gate
    # in `main` and independently of it -- a broken declaration must fail
    # this script even on a runner with no PDK installed, not silently SKIP.
    netlist_problems = floorplan_netlist.validate_inter_region_nets()
    if netlist_problems:
        print(
            "FAIL: design/floorplan_netlist.py's own inter-region net list "
            "does not match the four regions' committed reference netlists:"
        )
        for problem in netlist_problems:
            print(f"  - {problem}")
        return False
    if write:
        written_ref = floorplan_netlist.write_lvs_reference()
        print(f"wrote  {written_ref.relative_to(REPO_ROOT)}")
    else:
        generated_ref = floorplan_netlist.generate_lvs_reference()
        ref_path = floorplan_netlist.LVS_REFERENCE_PATH
        if not ref_path.is_file() or ref_path.read_text() != generated_ref:
            print(
                f"FAIL: {ref_path.relative_to(REPO_ROOT)} does not match "
                "design/floorplan_netlist.py's own declaration -- re-run "
                "with --write to refresh it"
            )
            return False
    print()

    # Issue #447: the committed whole-block `klt erc` report must pin the
    # committed stream and spec by hash. Hash/JSON reads only -- no `klt`
    # needed -- so it runs before the tool gate, like the check above. Under
    # `--write` the report is regenerated later instead.
    if not write:
        erc_stale = erc_supply.freshness_problems()
        if erc_stale:
            print("FAIL: layout/floorplan/reports/erc-supply.json is not current evidence:")
            for problem in erc_stale:
                print(f"  - {problem}")
            return False
        print("ok   reports/erc-supply.json pins the committed stream and spec")
        print()
    return True


def build_failures(report: dict) -> list[str]:
    """Pure pass/fail evaluation of a build report; one message per failure."""
    failures: list[str] = []
    new_drc = report["drc_new_violations_from_composition"]
    if new_drc["count"]:
        failures.append(
            f"floorplan DRC introduces {new_drc['count']} violation(s) not "
            f"already present in each assembled region's own standalone DRC: "
            f"{new_drc['rule_counts']}"
        )

    # The pass/fail signal from issue #119's ring-fit check is specifically
    # "did the fit introduce a new violation", not "is the committed ring
    # GDS itself DRC-clean against whatever deck this run happens to
    # resolve" -- that is a question about `ring_gds`, not about this
    # region's sizing, and `ring_standalone` is reported (not enforced) so
    # it stays visible without conflating the two.
    for rid, fit in report.get("ring_fit", {}).items():
        if fit["new_violations_from_fit"]:
            failures.append(
                f"region '{rid}': composing it with its real assembled ring "
                f"geometry ({fit['ring_gds']}) introduces "
                f"{fit['new_violations_from_fit']} new DRC violation(s) not "
                f"present in the ring GDS alone: "
                f"{fit['new_violation_rule_counts_from_fit']}"
            )
        # Issue #110's own LVS requirement: the placed ring (guard ring and
        # real ring content composed together) must still match
        # `RING_LVS_REFERENCE`'s netlist, modulo only the two deck-level
        # disclosures every standalone entry in this repository already
        # carries (`ALLOWED_LVS_CATEGORIES`) -- anything else is a real
        # connectivity problem the placement introduced.
        if fit["lvs"]["status"] != "match" or fit["lvs_unexpected_categories"]:
            failures.append(
                f"region '{rid}': placed-ring LVS is "
                f"{fit['lvs']['status']} against {fit['lvs']['mismatch_count']} "
                f"mismatch(es); unexpected categories "
                f"{fit['lvs_unexpected_categories']} (allowed: "
                f"{sorted(ALLOWED_LVS_CATEGORIES)})"
            )

    # Issue #222: the inter-region routing's own three verdicts
    # (connectivity, supply separation, pin count + composed LVS) --
    # `check_interregion` collects them so each one fails with its own
    # message rather than as one opaque "connectivity check failed".
    failures.extend(report["interregion"]["check"]["problems"])
    return failures


def _reconcile_artefacts(report: dict, *, write: bool) -> list[str] | None:
    """Write (``write``) or compare the committed artefacts.

    Returns the failure messages, or None when the run must abort (the
    ``FAIL: ...`` line has already been printed).
    """
    failures: list[str] = []
    if write:
        written = write_artefacts(report)
        print(f"== artefacts ==\n  wrote {len(written)} files under layout/floorplan/")
        # Issue #447: whole-block supply ERC over the stream just written.
        # The report is written even when it carries findings (failed
        # evidence is retained); the run then fails in the caller.
        print("== supply ERC (klt erc, one run; takes minutes) ==")
        try:
            erc_report = erc_supply.run_erc(_shared_run_klt)
        except (FlowError, RuntimeError) as exc:
            print(f"FAIL: {exc}")
            return None
        erc_supply.REPORT.write_text(json.dumps(erc_report, indent=2) + "\n")
        print(f"  wrote {erc_supply.REPORT.relative_to(REPO_ROOT)}")
        failures.extend(erc_supply.report_problems(erc_report))
    else:
        drift = compare_artefacts(report)
        print("== artefacts ==")
        if drift:
            for line in drift:
                print(f"  FAIL {line}")
            failures.extend(drift)
        else:
            print("  ok   committed artefacts match this run")
    print()
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true",
                        help="refresh the committed artefacts under layout/floorplan/")
    parser.add_argument("--require-tools", action="store_true",
                        help="fail instead of skipping when klt or the PDK is absent")
    parser.add_argument("--list", action="store_true",
                        help="print the region table and exit")
    args = parser.parse_args(argv)

    if args.list:
        print_table()
        return EXIT_OK

    if not _preflight_checks(write=args.write):
        return EXIT_FAIL

    version = klt_version()
    pdk = resolve_pdk()
    skip = report_missing(
        missing_tools(klt_version=version, pdk=pdk),
        require_tools=args.require_tools,
        what="floorplan build",
        hint="Install them to rebuild the floorplan",
    )
    if skip is not None:
        return skip

    print(f"klt:  {version}")
    print(f"pdk:  {pdk.variant} @ {pdk.version} ({pdk.source})")
    print(f"deck: {DECK}")
    print()

    WORK_DIR.mkdir(parents=True, exist_ok=True)

    try:
        report = build(pdk)
    except FlowError as exc:
        print(f"FAIL: {exc}")
        return EXIT_FAIL

    print_report(report)

    failures = build_failures(report)
    reconciled = _reconcile_artefacts(report, write=args.write)
    if reconciled is None:
        return EXIT_FAIL
    failures.extend(reconciled)

    if failures:
        print(f"FAIL: {len(failures)} check(s) not met")
        return EXIT_FAIL
    print("PASS: floorplan DRC introduces nothing beyond each assembled region's own standalone DRC and its area rollup is reproducible.")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
