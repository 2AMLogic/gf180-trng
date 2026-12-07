#!/usr/bin/env python3
"""Whole-block supply connectivity ERC over the composed floorplan stream
(issue #447).

`klt erc` is run once over `layout/floorplan/trng_floorplan.gds` with
`layout/floorplan/erc-supply-spec.json` (Metal1-Metal5, Via1-Via4, one
declared name per physical supply: vddr1, vddr2, vdd, vddd, vss). The native
response is committed, trimmed of its per-gate antenna tables, as
`layout/floorplan/reports/erc-supply.json`, pinned to the GDS and the spec
by content hash.

Two entry points:

* `run_erc()` -- executes `klt erc` (slow: minutes on this dense stream) and
  returns the projected report. `floorplan.py --write` calls it.
* `freshness_problems()` -- stdlib only, no `klt`: the committed report must
  pin the committed GDS and spec by hash, name a tagged-release klt
  version, be clean, and show every declared supply and every declared tie
  as computed work. `floorplan.py`'s check path calls it on every run, so a
  changed stream or spec without a refreshed report fails, and so does a
  report in which a tie was skipped or left to a `ties_disclosure`.

The report is evidence of what `klt erc` said; it is not a tier input
(`signoff/block-manifest.json` does not cite it).

The spec declares its `ties[]` (issue #1210): every body the composed
stream draws, computed as `erc.missing_tie`. A `ties[]` entry names one
net, and the stream's 66 merged Nwell shapes are biased at four supplies,
so the Nwell class is one entry per region, scoped to the region's placed
bounding box with `well_requires_boxes` (the analog regions' specs have
one region each and need no scope; `layout/digital/erc-supply-spec.json`
declares the digital bodies the same way the two digital entries here do).
"""

from __future__ import annotations

import json
import sys
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
from sim.harness.report import sha256_file  # noqa: E402
FLOORPLAN_DIR = REPO_ROOT / "layout" / "floorplan"
GDS = FLOORPLAN_DIR / "trng_floorplan.gds"
SPEC = FLOORPLAN_DIR / "erc-supply-spec.json"
REPORT = FLOORPLAN_DIR / "reports" / "erc-supply.json"
TOP_CELL = "trng_floorplan"

#: A producer version is a tagged release (`X.Y.Z`). The repo no longer pins
#: one klt build (DR-0026, 2026-11-09 amendment): the report names the
#: version that produced it, and that must be a release build.
_RELEASE_RE = re.compile(r"^\d+\.\d+\.\d+$")

#: Supplies the spec must declare and the report must show computed.
DECLARED_SUPPLIES = ("vddr1", "vddr2", "vdd", "vddd", "vss")

#: Ties the spec must declare, in order, as (name, net): the report must show
#: each one in `erc_coverage.checked`. Four Nwell entries rather than one,
#: because each names a single net and the regions' Nwell shapes are biased
#: at four different supplies; `pwell_tap` is the digital rows' LVPWELL body;
#: `substrate_tap` is everything outside Nwell, asserted as one region.
DECLARED_TIES = (
    ("nwell_tap_ring1", "vddr1"),
    ("nwell_tap_ring2", "vddr2"),
    ("nwell_tap_combiner_sampler", "vdd"),
    ("nwell_tap_digital", "vddd"),
    ("pwell_tap", "vss"),
    ("substrate_tap", "vss"),
)

_REGENERATE = "re-run `python3 layout/floorplan/floorplan.py --write` with the fleet's klt"


def _rel(path: Path) -> str:
    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def sha256_ref(path: Path) -> str:
    return "sha256:" + sha256_file(path)


def project_report(native: dict, *, gates_stub: bool = False) -> dict:
    """Trim a native `klt erc --findings-only` response for committing.

    Dropped: the per-gate tables (`gates`, ~10 MB; `gate_count` is kept) and
    the antenna `coverage` block (every entry is `skipped: findings_only`,
    and the gf180mcu PDK has no antenna table). The per-gate
    `erc.floating_gate` ids in `erc_coverage.checked` collapse to a count;
    the per-supply `erc.net_connectivity` ids are kept verbatim. Everything
    else, including `provenance`, is the tool's own output.

    `gates_stub=True` keeps `gates` as an empty list instead of dropping the
    key. The digital report is graded by `klt signoff` for T1 item 11, and
    the grader (0.7.0) renders a report without a `gates` key
    `unrecognized_envelope`; it never reads the entries. The floorplan report
    is not a tier input and drops the key.
    """
    out = {k: v for k, v in native.items() if k not in ("gates", "coverage")}
    if gates_stub:
        out["gates"] = []
    cov = dict(out["erc_coverage"])
    checked = cov.get("checked", [])
    gate_ids = [c for c in checked if c.startswith("erc.floating_gate:")]
    cov["checked"] = [c for c in checked if not c.startswith("erc.floating_gate:")]
    cov["floating_gate_checked_count"] = len(gate_ids)
    out["erc_coverage"] = cov
    out["trimmed"] = {
        "gates": "per-gate antenna tables omitted (gate_count kept"
                 + ("; key kept as an empty list)" if gates_stub else ")"),
        "coverage": "antenna coverage omitted (findings_only run; no antenna PDK table)",
        "erc_coverage.checked": "erc.floating_gate ids collapsed to floating_gate_checked_count",
    }
    return out


def run_erc(run_klt) -> dict:
    """Run the pinned `klt erc` once over the committed stream and return
    the projected report. `run_klt` is `layout._klt._run_klt`."""
    native = run_klt(
        [
            "erc", _rel(GDS), _rel(SPEC),
            "--top", TOP_CELL,
            "--findings-only",
        ],
        timeout_s=3600,
    )
    version = (native.get("provenance") or {}).get("klt_version")
    if not _RELEASE_RE.match(str(version)):
        raise RuntimeError(
            f"klt erc ran under klt {version!r}, not a tagged release build; "
            "use a release klt (PyPI `klayout-tools`) on PATH"
        )
    return project_report(native)


def report_problems(report: dict, *, gds: Path = GDS, spec: Path = SPEC) -> list[str]:
    """Everything wrong with `report` as evidence for `gds` + `spec`."""
    problems: list[str] = []
    prov = report.get("provenance") or {}
    if not _RELEASE_RE.match(str(prov.get("klt_version"))):
        problems.append(
            f"provenance.klt_version is {prov.get('klt_version')!r}, not a tagged release build"
        )
    if (prov.get("input") or {}).get("content_hash") != sha256_ref(gds):
        problems.append(
            f"provenance.input.content_hash does not match {_rel(gds)} "
            "-- the stream changed since the ERC run"
        )
    if (prov.get("spec") or {}).get("content_hash") != sha256_ref(spec):
        problems.append(
            f"provenance.spec.content_hash does not match {_rel(spec)} "
            "-- the spec changed since the ERC run"
        )
    if report.get("erc_status") != "clean" or report.get("erc_finding_count") != 0 \
            or report.get("erc_findings"):
        problems.append(
            f"erc_status is {report.get('erc_status')!r} with "
            f"{report.get('erc_finding_count')} finding(s), not clean"
        )
    cov = report.get("erc_coverage") or {}
    checked = set(cov.get("checked", []))
    for net in DECLARED_SUPPLIES:
        if f'erc.net_connectivity:["{net}"]' not in checked:
            problems.append(f"supply {net!r} is not in erc_coverage.checked (zero coverage)")
    spec_json = json.loads(spec.read_text())
    declared = [n["name"] for n in spec_json.get("nets", [])]
    if declared != list(DECLARED_SUPPLIES):
        problems.append(f"spec declares nets {declared}, expected {list(DECLARED_SUPPLIES)}")
    ties = [(t["name"], t["net"]) for t in spec_json.get("ties", [])]
    if ties != list(DECLARED_TIES):
        problems.append(f"spec declares ties {ties}, expected {list(DECLARED_TIES)}")
    disclosure = report.get("ties_disclosure")
    if disclosure is not None or spec_json.get("ties_disclosure") is not None:
        problems.append(
            "ties_disclosure must be null in the spec and in the report: this "
            "spec declares its ties, and a disclosure would state an obstacle "
            "the stream does not have (issue #1210)"
        )
    for name, _net in DECLARED_TIES:
        if f'erc.missing_tie:["{name}"]' not in checked:
            problems.append(f"tie {name!r} is not in erc_coverage.checked (skipped or not computed)")
    if cov.get("missing_tie_checked") is not True:
        problems.append("erc_coverage.missing_tie_checked is not true")
    if cov.get("skipped"):
        problems.append(f"erc_coverage.skipped is not empty: {cov['skipped']}")
    if cov.get("nothing_checked"):
        problems.append("erc_coverage.nothing_checked is set")
    return problems


def freshness_problems(report_path: Path = REPORT, **kw) -> list[str]:
    if not report_path.is_file():
        return [f"{_rel(report_path)} is missing -- {_REGENERATE}"]
    problems = report_problems(json.loads(report_path.read_text()), **kw)
    return [f"{_rel(report_path)}: {p} -- {_REGENERATE}" for p in problems]
