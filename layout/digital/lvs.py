#!/usr/bin/env python3
"""Check the routed digital layout against its as-built gate-level Verilog.

Run `python3 layout/digital/lvs.py` to extract `trng_top.gds` into
`trng_top.extracted.spice`. With `--abstract-cells`, each standard cell
is a black box with named pins. This checks the wiring between placed
instances while leaving transistor-level verification to the cell library.

`trng_top.lvs-request.json` tells `klt lvs` to compare the extracted SPICE
against `trng_top.pnr.v` directly, using the `gf180mcu_fd_sc_mcu9t5v0`
library. The full comparison report is written to `reports/lvs.json`.

For floorplan composition, `design/floorplan_netlist.py` reads a separate
SPICE netlist, `trng_top.lvs_reference.spice`. Yosys parses the placed
Verilog for this file. The writer uses the extracted cell pin lists,
physical-only instances from the DEF, and supply nets from the P&R report.
See `layout/digital/README.md` under “Power pins in the SPICE reference”
and “Clock-load pin history” for the supply pins and the unconnected
`clkload13` output.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DIGITAL_DIR = REPO_ROOT / "layout" / "digital"
REPORTS_DIR = DIGITAL_DIR / "reports"
WORK_DIR = REPO_ROOT / "layout" / ".work" / "digital-lvs"

sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "design"))

from layout._klt import (  # noqa: E402
    _run_klt,
    committed_pdk_provenance,
    klt_origin,
    klt_version,
)
from spice_text import SUBCKT_HEADER_RE, join_spice_continuations  # noqa: E402

PNR_NETLIST_PATH = DIGITAL_DIR / "trng_top.pnr.v"
GDS_PATH = DIGITAL_DIR / "trng_top.gds"
DEF_PATH = DIGITAL_DIR / "trng_top.def"
PNR_REPORT_PATH = REPORTS_DIR / "place_and_route.json"
REFERENCE_PATH = DIGITAL_DIR / "trng_top.lvs_reference.spice"
EXTRACTED_PATH = DIGITAL_DIR / "trng_top.extracted.spice"
LVS_REQUEST_PATH = DIGITAL_DIR / "trng_top.lvs-request.json"
LVS_REPORT_PATH = REPORTS_DIR / "lvs.json"

HDL_TOPLEVEL = "trng_top"
CELL_PREFIX = "gf180mcu_fd_sc_mcu9t5v0__"
CELL_GLOB = f"{CELL_PREFIX}*"
DECK = "gf180mcu"
#: Standard-cell library `klt lvs` reads the gate-level reference's pin
#: order from (and derives the power-pin universe of `power_connectivity`
#: from) -- the same library `CELL_PREFIX` names the cells of.
REFERENCE_LIBRARY = "gf180mcu_fd_sc_mcu9t5v0"

#: Every abstract cell has these supply pins in its GDS labels. The SPICE
#: bridge connects them to the net names from the P&R report (see `_power_nets`).
POWER_PINS = ("VDD", "VSS")

#: Matches a `COMPONENTS` entry's `- <instance> <master>` opening line --
#: `_def_physical_only_instances` reads the tapcell/endcap/filler instances
#: back out of the committed DEF through this.
_COMPONENT_ENTRY_RE = re.compile(r"^\s*-\s+(\S+)\s+(\S+)", re.M)


class LvsFlowError(RuntimeError):
    """The reference-generation or extract/compare pipeline could not run."""


def _pnr_power() -> dict:
    """`reports/place_and_route.json`'s own `power` block.

    Read from the committed report rather than restated as a constant here:
    that report is the record of how the committed `trng_top.gds`/
    `trng_top.def` this script compares were actually built, so a reference
    generated against anything else would be describing a different layout.
    """
    if not PNR_REPORT_PATH.is_file():
        raise LvsFlowError(
            f"{PNR_REPORT_PATH.relative_to(REPO_ROOT)} is missing -- run "
            "`python3 layout/digital/build.py` first"
        )
    power = (json.loads(PNR_REPORT_PATH.read_text()) or {}).get("power") or {}
    if not power.get("global_connect"):
        raise LvsFlowError(
            f"{PNR_REPORT_PATH.relative_to(REPO_ROOT)} reports no "
            "`global_connect` -- the committed layout has no power delivery "
            "network, so this script cannot build a reference that describes "
            "it (see layout/digital/README.md#power, #171)"
        )
    return power


def _power_nets(power: dict) -> dict[str, str]:
    """Map each `POWER_PINS` cell pin onto the net the layout wires it to."""
    return {"VDD": power["power_net"], "VSS": power["ground_net"]}


def _power_pin_names(power: dict) -> list[str]:
    """Return the supply net names from the P&R report in sorted order.

    `_top_pins()` promotes both nets to top-level pins for composition (#224).
    """
    names = sorted({power["power_net"], power["ground_net"]})
    if len(names) != 2:
        raise LvsFlowError(
            f"{PNR_REPORT_PATH.relative_to(REPO_ROOT)}'s own `power` block "
            f"names the same net for both power_net and ground_net ({names!r}) "
            "-- cannot promote it as two distinct top-level pins"
        )
    return names


def _physical_only_masters(power: dict) -> tuple[str, ...]:
    """The tapcell/endcap/filler masters this layout was built with.

    Named by `klt place-and-route`'s own response rather than pattern-matched
    out of the DEF: which masters are physical-only is the tool's fact about
    the cell library, not something a name is allowed to imply here.
    """
    named = [power.get("tapcell_master"), power.get("endcap_master")]
    named += list(power.get("filler_masters") or ())
    return tuple(name for name in named if name)


def _def_physical_only_instances(
    def_path: Path, masters: tuple[str, ...]
) -> list[tuple[str, str]]:
    """`[(master, instance_name), ...]` for every `COMPONENTS` entry in
    `def_path` instantiating one of `masters`, sorted by instance name.

    These are exactly the instances `write_verilog -remove_cells` keeps out
    of `trng_top.pnr.v` (they carry no logical function) while leaving them
    in the DEF and therefore in the merged GDS -- so the DEF is the only
    place a reference generated from the netlist can learn about them.
    """
    if not masters:
        return []
    text = def_path.read_text(errors="replace")
    start = text.find("\nCOMPONENTS ")
    end = text.find("\nEND COMPONENTS", start) if start != -1 else -1
    if start == -1 or end == -1:
        raise LvsFlowError(
            f"{def_path.relative_to(REPO_ROOT)} has no readable COMPONENTS "
            "section -- cannot recover this layout's physical-only instances"
        )
    wanted = set(masters)
    found = [
        (master, instance)
        for instance, master in _COMPONENT_ENTRY_RE.findall(text[start:end])
        if master in wanted
    ]
    if not found:
        raise LvsFlowError(
            f"{def_path.relative_to(REPO_ROOT)} instantiates none of the "
            f"physical-only masters the P&R report names ({', '.join(masters)})"
        )
    return sorted(found, key=lambda entry: entry[1])


def _yosys_netlist(verilog_path: Path, json_path: Path) -> dict:
    """`yosys -p "read_verilog ...; write_json ..."`, parsed.

    Run from `REPO_ROOT` with repo-relative paths (`design/synth.py`'s own
    convention, and required outright for a WASI-sandboxed `yosys` build,
    which only has filesystem access under the invoking directory -- not
    `/tmp`).
    """
    if shutil.which("yosys") is None:
        raise LvsFlowError(
            "yosys is not on PATH -- needed to parse trng_top.pnr.v into a "
            "structured cell/net graph (see this script's module docstring)"
        )
    rel_v = verilog_path.relative_to(REPO_ROOT)
    rel_j = json_path.relative_to(REPO_ROOT)
    script = f"read_verilog {rel_v}; write_json {rel_j}"
    done = subprocess.run(
        ["yosys", "-p", script],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
        timeout=300,
    )
    if done.returncode != 0 or not json_path.is_file():
        raise LvsFlowError(
            f"yosys could not parse {rel_v}: {(done.stderr or done.stdout)[-2000:]}"
        )
    return json.loads(json_path.read_text())


def _bit_names(module: dict) -> dict[int, str]:
    """Map every bit id in `module` to one canonical net name string.

    Top-level port bits get the chip-pin name a DEF/GDS pin label actually
    uses (`"reg_addr[0]"`, scalar port names bare) -- verified directly
    against `trng_top.def`'s own `PINS` section, which names every one of
    this design's 109 pins the same way. Every other named bit takes the
    shortest, then lexicographically first, `netnames[...]` entry that
    covers it (multiple hierarchical aliases commonly cover the same bit;
    picking one deterministically is all correctness requires -- `klt lvs`
    compares topology, not text). A bit with no covering name at all (never
    observed in this netlist -- OpenROAD's `write_verilog` names every net
    it emits -- but not structurally impossible) is deliberately left out of
    the returned map rather than given an invented name; `_cell_instances`
    raises `LvsFlowError` naming the instance, port and bit if a cell
    connects one, so an unnamed net cannot silently mask a bad netlist.
    """
    names: dict[int, str] = {}
    for port, spec in module["ports"].items():
        bits = spec["bits"]
        if len(bits) == 1:
            names[bits[0]] = port
        else:
            for index, bit in enumerate(bits):
                names.setdefault(bit, f"{port}[{index}]")

    candidates: dict[int, list[str]] = {}
    for name, spec in module["netnames"].items():
        bits = spec["bits"]
        if len(bits) == 1:
            candidates.setdefault(bits[0], []).append(name)
        else:
            for index, bit in enumerate(bits):
                candidates.setdefault(bit, []).append(f"{name}[{index}]")
    for bit, options in candidates.items():
        names.setdefault(bit, min(options, key=lambda s: (len(s), s)))

    return names


def _library_cell_pins(
    extracted_path: Path, cell_types: set[str]
) -> dict[str, list[str]]:
    """Map each of `cell_types` to its pin list as `klt extract
    --abstract-cells` resolved it for the committed layout.

    Parsed straight out of `extracted_path`'s own `.SUBCKT <cell type>
    <pins...>` header for each abstracted cell type -- the tool's own
    resolved interface, not anything this script infers from which ports an
    instance happens to connect in `trng_top.pnr.v`. That inference (the
    union of every observed instance's connected ports) is what issue #186
    fixed: it silently assumed every instance of a type connects the same
    ports, which breaks for a CTS clock-load dummy cell like `clkload13`
    (`gf180mcu_fd_sc_mcu9t5v0__inv_8`) whose output pin `ZN` is left
    unconnected by construction -- the derived reference interface came out
    3-pin (`I VDD VSS`) against the layout side's real 4-pin (`I VDD VSS
    ZN`), an instant `.SUBCKT` mismatch. Reading the interface back out of
    `klt extract`'s own output instead means the reference always agrees
    with the layout side on what each cell type's pins are, by construction.
    """
    text = join_spice_continuations(extracted_path.read_text(errors="replace"))
    found: dict[str, list[str]] = {
        name: pins.split()
        for name, pins in SUBCKT_HEADER_RE.findall(text)
        if name in cell_types
    }
    missing = cell_types - found.keys()
    if missing:
        raise LvsFlowError(
            f"{extracted_path.relative_to(REPO_ROOT)} has no `.SUBCKT` header "
            f"for {', '.join(sorted(missing))} -- `klt extract "
            "--abstract-cells` did not resolve an interface for every cell "
            "type trng_top.pnr.v instantiates"
        )
    return found


def _top_pins(module: dict, extra: tuple[str, ...] = ()) -> list[str]:
    """Return `module`'s top-level chip pins plus `extra`, sorted.

    Scalar ports keep their names and buses expand to `<port>[<index>]`,
    matching the DEF. The Verilog supplies the chip I/Os and `build()` adds
    the two supply nets from `_power_pin_names()` (#224). `run_extract()`
    uses the resulting list for `--pins` and `_write_reference()` uses it
    for the floorplan netlist's `.SUBCKT trng_top` header.
    """
    top_pins: list[str] = []
    for port, spec in module["ports"].items():
        bits = spec["bits"]
        if len(bits) == 1:
            top_pins.append(port)
        else:
            top_pins.extend(f"{port}[{i}]" for i in range(len(bits)))
    overlap = set(top_pins) & set(extra)
    if overlap:
        raise LvsFlowError(
            f"extra top pin(s) {sorted(overlap)} already name a real Verilog "
            "port -- cannot promote the same name twice"
        )
    top_pins.extend(extra)
    top_pins.sort()
    return top_pins


def _cell_instances(
    module: dict, bit_names: dict[int, str], library_pins: dict[str, list[str]]
) -> tuple[dict[str, list[str]], list[tuple[str, str, dict[str, str]]]]:
    """Return `(cell_type -> pin list, [(type, instance, {pin: net})])`.

    `cell_type`'s pin list comes from `library_pins` -- the standard-cell
    library's own declared interface for that type, resolved once by `klt
    extract --abstract-cells` over the committed layout (see
    `_library_cell_pins`) -- not from which ports this netlist's instances
    happen to connect. Each extracted pin list already includes `VDD` and `VSS`.
    """
    instances: list[tuple[str, str, dict[str, str]]] = []
    for inst_name, cell in module["cells"].items():
        cell_type = cell["type"]
        if not cell_type.startswith(CELL_PREFIX):
            raise LvsFlowError(
                f"instance '{inst_name}' has cell type '{cell_type}', which "
                f"does not start with '{CELL_PREFIX}' -- this script only "
                "handles a netlist mapped entirely against that one library"
            )
        connections: dict[str, str] = {}
        for port, bits in cell["connections"].items():
            if len(bits) != 1:
                raise LvsFlowError(
                    f"instance '{inst_name}' port '{port}' is {len(bits)} "
                    "bits wide -- every standard-cell pin in this library "
                    "is scalar; a multi-bit cell port means this script's "
                    "assumptions no longer hold"
                )
            (bit,) = bits
            if isinstance(bit, str):
                raise LvsFlowError(
                    f"instance '{inst_name}' port '{port}' is tied to a "
                    f"Verilog constant ({bit!r}) rather than a real net -- "
                    "not observed in trng_top.pnr.v as of this script's "
                    "writing; add constant-net handling before trusting "
                    "this reference"
                )
            if bit not in bit_names:
                raise LvsFlowError(
                    f"instance '{inst_name}' port '{port}' is connected to "
                    f"bit {bit}, which no top-level port or `netnames` entry "
                    "names -- cannot give it a stable net name for the "
                    "reference"
                )
            connections[port] = bit_names[bit]
        library_type_pins = library_pins.get(cell_type)
        if library_type_pins is None:
            raise LvsFlowError(
                f"instance '{inst_name}' has cell type '{cell_type}', which "
                "klt extract --abstract-cells never resolved an interface "
                "for -- cannot build a reference for a pin list this script "
                "does not know"
            )
        unknown_ports = set(connections) - set(library_type_pins)
        if unknown_ports:
            raise LvsFlowError(
                f"instance '{inst_name}' (type '{cell_type}') connects "
                f"port(s) {sorted(unknown_ports)}, which the layout side's "
                f"resolved interface ({library_type_pins}) does not "
                "declare -- the netlist and the library disagree about "
                "this cell type's pins"
            )
        instances.append((cell_type, inst_name, connections))

    pins_by_type = {
        cell_type: library_pins[cell_type]
        for cell_type in sorted({cell_type for cell_type, _, _ in instances})
    }
    instances.sort(key=lambda entry: entry[1])
    return pins_by_type, instances


def _write_reference(
    module: dict,
    path: Path,
    power_nets: dict[str, str],
    physical_only: list[tuple[str, str]],
    library_pins: dict[str, list[str]],
    top_pins: list[str],
) -> dict:
    """Write the reference SPICE and return a small provenance summary.

    `top_pins` is `build()`'s own already-computed `_top_pins(module,
    extra=...)` result, passed in rather than recomputed here, so this
    function and `run_extract` are structurally guaranteed to promote the
    same set (see `_top_pins`'s own docstring) -- recomputing it a second
    time here, with no way to pass `extra` through, was how this function
    used to work before #224 added a set of top pins (`vddd`/`vss`) that do
    not come from `module` at all.
    """
    bit_names = _bit_names(module)
    pins_by_type, instances = _cell_instances(module, bit_names, library_pins)

    lines = [
        "* Generated by layout/digital/lvs.py -- do not hand-edit.",
        "* Reference netlist for `klt lvs` (issue #170): a mechanical, "
        "cell-instance-granularity",
        "* transcription of trng_top.pnr.v (the as-built, post-CTS gate-level "
        "netlist), matching",
        "* `klt extract --abstract-cells`'s own black-box interface for each "
        "standard-cell type",
        "* (read straight out of trng_top.extracted.spice, #186; see this "
        "script's module docstring).",
        f"* Supply nets: VDD -> {power_nets['VDD']}, VSS -> "
        f"{power_nets['VSS']} (#171), read from reports/place_and_route.json.",
        "",
        f".SUBCKT {HDL_TOPLEVEL} " + " ".join(top_pins),
    ]
    for cell_type, inst_name, connections in instances:
        pins = pins_by_type[cell_type]
        nets = [
            connections.get(pin) or power_nets.get(pin) or f"{pin}${inst_name}"
            for pin in pins
        ]
        lines.append(f"X{inst_name} " + " ".join(nets) + f" {cell_type}")

    # The physical-only instances (tapcells, endcaps, fillers) `write_verilog
    # -remove_cells` keeps out of the netlist but that are drawn in the GDS.
    # Their only connection is to the two supply nets, in the same
    # alphabetical pin order every other cell type here uses.
    physical_only_pins = sorted(POWER_PINS)
    physical_only_nets = " ".join(power_nets[pin] for pin in physical_only_pins)
    for cell_type, inst_name in physical_only:
        lines.append(f"X{inst_name} {physical_only_nets} {cell_type}")

    lines.append(f".ENDS {HDL_TOPLEVEL}")
    lines.append("")

    physical_only_types = sorted({cell_type for cell_type, _ in physical_only})
    for cell_type in sorted(pins_by_type):
        lines.append(f".SUBCKT {cell_type} " + " ".join(pins_by_type[cell_type]))
        lines.append(f".ENDS {cell_type}")
        lines.append("")
    for cell_type in physical_only_types:
        lines.append(f".SUBCKT {cell_type} " + " ".join(physical_only_pins))
        lines.append(f".ENDS {cell_type}")
        lines.append("")

    path.write_text("\n".join(lines) + "\n")
    return {
        "top_pins": top_pins,
        "top_pin_count": len(top_pins),
        "instance_count": len(instances),
        "distinct_cell_types": len(pins_by_type),
        "physical_only_instance_count": len(physical_only),
        "physical_only_cell_types": physical_only_types,
        "supply_nets": dict(power_nets),
    }


def run_extract(top_pins: list[str]) -> dict:
    """`klt extract --abstract-cells ...`.

    `--pins` (a comma-separated list of the 109 real chip I/O net names plus,
    since #224, the two supply net names `_power_pin_names` resolves) is
    load-bearing, not decoration: this design is fully flat once every
    standard cell is abstracted (no hierarchy below the chip boundary at
    all), and the DEF->GDS merge draws a GDS text label for essentially
    every routed net directly in the top cell -- so `--top-cell-pins`'s own
    below-top-label filter has nothing to filter here, and every one of
    those thousands of internal net labels (`clknet_leaf_12_clk` and
    friends) would otherwise promote to a *pin* of the compared `trng_top`
    circuit. `--pins` overrides that unconditionally: only the declared set
    promotes, matching this script's own reference `.SUBCKT trng_top`
    header exactly.
    """
    return _run_klt(
        [
            "extract",
            str(GDS_PATH.relative_to(REPO_ROOT)),
            "--deck",
            DECK,
            "--top",
            HDL_TOPLEVEL,
            "--abstract-cells",
            CELL_GLOB,
            "--top-cell-pins",
            "--pins",
            ",".join(top_pins),
            "--def-net-names",
            "-o",
            str(EXTRACTED_PATH.relative_to(REPO_ROOT)),
        ],
        timeout_s=1800,
    )


def _lvs_request() -> dict:
    return {
        "_comment": (
            "Generated by layout/digital/lvs.py. Paths are relative to this "
            "file. Re-run by hand with: klt lvs "
            "layout/digital/trng_top.lvs-request.json --format json"
        ),
        "layout": {"netlist": "trng_top.extracted.spice", "top": HDL_TOPLEVEL},
        "reference": {
            "form": "gate-level-verilog",
            "netlist": PNR_NETLIST_PATH.name,
            "top": HDL_TOPLEVEL,
            "library": REFERENCE_LIBRARY,
        },
    }


def run_lvs() -> dict:
    LVS_REQUEST_PATH.write_text(json.dumps(_lvs_request(), indent=2) + "\n")
    return _run_klt(
        ["lvs", str(LVS_REQUEST_PATH.relative_to(REPO_ROOT))], timeout_s=1800
    )


def _home_relative(path: str) -> str:
    """`path` with the running user's home directory collapsed to `~`.

    Returned unchanged when it is not under the home directory (including
    every relative path), so this can only ever shorten a host-specific
    prefix -- it never rewrites a repo-relative or already-anonymized value.
    """
    try:
        home = Path.home()
    except (RuntimeError, OSError):  # pragma: no cover - no home directory
        return path
    try:
        return "~/" + str(Path(path).relative_to(home))
    except ValueError:
        return path


def _anonymise_pin_order_sources(provenance):
    """`provenance` with every `pin_order_sources[].path` made `~`-relative.

    See `_committed_view`'s docstring for why. Shape-tolerant: a klt that
    emits no `pin_order_sources`, or entries without a `path`, is returned
    untouched.
    """
    if not isinstance(provenance, dict):
        return provenance
    sources = provenance.get("pin_order_sources")
    if not isinstance(sources, list):
        return provenance
    restated = dict(provenance)
    restated["pin_order_sources"] = [
        {**s, "path": _home_relative(s["path"])}
        if isinstance(s, dict) and isinstance(s.get("path"), str)
        else s
        for s in sources
    ]
    return restated


def _committed_view(payload: dict, reference_summary: dict) -> dict:
    """The committed view of a `klt lvs` payload: the **whole envelope**,
    with the two netlist-path fields restated repo-root-relative and this
    script's own reference-generation record appended beside them.

    From #170 until #273 this returned a five-field digest instead --
    `{"status": "match", "mismatch_count": 0, "category_counts": {},
    "counts": ..., "device_classes": ...}` plus a `reference` block
    describing the generated netlist. Every verdict-bearing number was
    there, and it is still there below; what was missing was everything
    `klt signoff` reads to classify a cited file as an *LVS envelope* at
    all: `schema_version`, the `mismatches` array, and the `provenance`
    block. So T1 item 4 graded `unmet`/`no_evidence` on the digital
    partition despite a committed, clean `status: match` run -- while the
    analog partition's own `klt lvs` envelope
    (`layout/reports/combiner_sampler.lvs.json`) graded `met`. The envelope
    also carries `provenance.input.content_hash`, which is what
    `signoff/block-manifest.json` pins a citation to and what
    `signoff/check.py` re-hashes against `trng_top.extracted.spice` on
    disk; a digest could silently go stale against the netlist it described.

    **Two path fields are restated, and nothing else is touched.** `klt lvs`
    echoes `layout`/`reference` exactly as the request named them --
    relative to the *request's* own directory (`layout/digital/`), because
    that is where `trng_top.lvs-request.json` lives. The committed report
    lands one directory further down, in `layout/digital/reports/`, so those
    two strings resolve from neither the repo root nor the report's own
    directory, and a consumer that re-hashes the input an envelope names
    (`signoff/check.py`'s freshness gate; `klt signoff`'s own
    `citation.input_verified`) would find nothing there. Restating them
    repo-root-relative makes them resolvable from the repo root, which is
    the directory both of those consumers run from. This is the same "restate
    the one field that names a location the committed report cannot resolve"
    discipline `build.py`'s own `_committed_view` and `layout/verify.py`'s
    apply; the digests those paths point at (`environment.layout_sha256`,
    `environment.reference_sha256`, `provenance.input.content_hash`) are
    left exactly as `klt` wrote them.

    **`provenance.pdk.source` / `.ambiguous_sources` are dropped** through
    `layout/_klt.py`'s `committed_pdk_provenance` (issue #897), the same
    shared helper every committed-report writer uses; the rest of the
    envelope stays whole, which is what #170/#273 require of it.

    **One more path field is anonymized: `provenance.pin_order_sources`.**
    klt 0.9.x records which library SPICE file it read the gate-level
    reference's pin order from, and writes that path **absolute** --
    `/home/<user>/.ciel/gf180mcuA/libs.ref/.../gf180mcu_fd_sc_mcu9t5v0.spice`
    -- while every neighbouring provenance path field is already anonymized
    (`provenance.pdk.source`, now dropped, was `"search root: ~/.ciel"`). Committed
    verbatim it fails this repo's own `npm run check:no-host-paths`, and it
    names the machine rather than what was verified. A path under the
    current user's home is restated `~`-relative, which is the form klt
    itself uses next door; anything else is left exactly as klt wrote it.
    The `library` and `cells` fields beside it, which say *what* was read,
    are untouched. Filed upstream as a tool gap (CLAUDE.md's friction
    protocol), 2AMLogic/klayout-tools.

    **`reference_generation` is additive, and is not `klt`'s.** The
    envelope's own top-level `reference` field is the reference netlist's
    path, so this script's record of *what that reference is* cannot share
    the key. It is the only record of the fact that the reference is the
    as-built `trng_top.pnr.v` itself (read as `form: "gate-level-verilog"`,
    so `klt lvs` computes `power_connectivity` from the library's own pin
    data, issue #662) rather than an independently captured schematic
    netlist, which is the single most important caveat on this item's
    `match` verdict. The counts are those of the SPICE transcription
    `_write_reference` still writes for the floorplan composition
    (`design/floorplan_netlist.py`); that file is no longer what `klt lvs`
    compares against.
    """
    restated = committed_pdk_provenance(payload)
    restated["layout"] = str(EXTRACTED_PATH.relative_to(REPO_ROOT))
    restated["reference"] = str(PNR_NETLIST_PATH.relative_to(REPO_ROOT))
    restated["provenance"] = _anonymise_pin_order_sources(
        restated.get("provenance")
    )
    restated["reference_generation"] = {
        "path": str(PNR_NETLIST_PATH.relative_to(REPO_ROOT)),
        "source": str(PNR_NETLIST_PATH.relative_to(REPO_ROOT)),
        "form": "gate-level-verilog",
        "library": REFERENCE_LIBRARY,
        "generator": "layout/digital/lvs.py",
        **reference_summary,
    }
    return restated


def build() -> int:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR)
    WORK_DIR.mkdir(parents=True)

    if not GDS_PATH.is_file():
        print(
            f"ERROR  {GDS_PATH.relative_to(REPO_ROOT)} is missing -- run "
            "`python3 layout/digital/build.py` first (#170)",
            file=sys.stderr,
        )
        return 3
    if not PNR_NETLIST_PATH.is_file():
        print(
            f"ERROR  {PNR_NETLIST_PATH.relative_to(REPO_ROOT)} is missing",
            file=sys.stderr,
        )
        return 3
    if not DEF_PATH.is_file():
        print(
            f"ERROR  {DEF_PATH.relative_to(REPO_ROOT)} is missing -- it is "
            "where this script recovers the physical-only tapcell/endcap/"
            "filler instances the netlist does not carry (#171)",
            file=sys.stderr,
        )
        return 3

    yosys_json_path = WORK_DIR / "trng_top_pnr.json"
    try:
        power = _pnr_power()
        physical_only = _def_physical_only_instances(
            DEF_PATH, _physical_only_masters(power)
        )
        module = _yosys_netlist(PNR_NETLIST_PATH, yosys_json_path)["modules"][
            HDL_TOPLEVEL
        ]
        top_pins = _top_pins(module, extra=_power_pin_names(power))
    except LvsFlowError as exc:
        print(f"ERROR  {exc}", file=sys.stderr)
        return 3

    # `klt extract` has to run before the reference is written, not after
    # (#186): the reference's own per-cell-type pin lists are read back out
    # of this run's output (`_library_cell_pins`) instead of being inferred
    # from trng_top.pnr.v's observed instance connections, so the layout
    # side's own resolved interface has to exist first.
    try:
        extract_payload = run_extract(top_pins)
    except Exception as exc:  # noqa: BLE001 - FlowError from _run_klt
        print(f"FAILED  klt extract: {exc}", file=sys.stderr)
        return 4

    try:
        cell_types = {cell["type"] for cell in module["cells"].values()}
        library_pins = _library_cell_pins(EXTRACTED_PATH, cell_types)
        reference_summary = _write_reference(
            module, REFERENCE_PATH, _power_nets(power), physical_only,
            library_pins, top_pins,
        )
    except LvsFlowError as exc:
        print(f"ERROR  {exc}", file=sys.stderr)
        return 3

    try:
        lvs_payload = run_lvs()
    except Exception as exc:  # noqa: BLE001 - FlowError from _run_klt
        print(f"FAILED  klt lvs: {exc}", file=sys.stderr)
        return 4

    report = _committed_view(lvs_payload, reference_summary)
    LVS_REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n")

    print(f"klt:  {klt_version()}")
    origin = klt_origin()
    if origin and origin.get("commit"):
        print(f"      built from {origin['commit']}")
    print(
        f"extract: {extract_payload.get('device_count')} devices, "
        f"{extract_payload.get('net_count')} nets, "
        f"{len(extract_payload.get('abstracted_cells') or [])} abstracted "
        "cell types"
    )
    print(
        f"lvs:  status={report['status']}  mismatch_count="
        f"{report['mismatch_count']}  category_counts={report['category_counts']}"
    )
    print(f"wrote  {REFERENCE_PATH.relative_to(REPO_ROOT)}")
    print(f"wrote  {EXTRACTED_PATH.relative_to(REPO_ROOT)}")
    print(f"wrote  {LVS_REQUEST_PATH.relative_to(REPO_ROOT)}")
    print(f"wrote  {LVS_REPORT_PATH.relative_to(REPO_ROOT)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="lvs.py",
        description=(
            "Generate the trng_top digital-section LVS reference from "
            "trng_top.pnr.v, run klt extract/klt lvs against the committed "
            "GDS, and commit the result (#170)."
        ),
    )
    parser.parse_args(argv)
    return build()


if __name__ == "__main__":
    raise SystemExit(main())
