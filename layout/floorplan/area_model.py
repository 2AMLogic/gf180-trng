"""SPICE cell inventories and area estimates for the entropy-source floorplan."""

from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

from layout._klt import FlowError

_DESIGN_DIR = Path(__file__).resolve().parents[2] / "design"
sys.path.insert(0, str(_DESIGN_DIR))
sys.path.insert(0, str(_DESIGN_DIR / "conditioner"))

import area_estimate  # noqa: E402
import digital_power_estimate as digital  # noqa: E402
from spice_text import join_spice_continuations  # noqa: E402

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
        # sized from the assembled `combiner_sampler` GDS. Since issue #151
        # that assembly places and wires both buffers. See
        # `floorplan.ASSEMBLY_INVENTORY_GAP` for the gap this closed.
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
    the inputs come from the preceding floorplan stages."""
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
