#!/usr/bin/env python3
"""Re-derive the combiner_sampler `substrate_tap` `well_boxes` assertion (issue #1209).

    python3 layout/analog/check_combiner_sampler_well_boxes.py            # derive and report
    python3 layout/analog/check_combiner_sampler_well_boxes.py --check    # exit 1 on a mismatch
    python3 layout/analog/check_combiner_sampler_well_boxes.py --check --require-tools

`layout/analog/erc-supply-spec-combiner_sampler.json` asserts the substrate
region of its `substrate_tap` tie as a literal list of micrometre boxes
(`well_boxes`, #701): no layer draws the P-type bulk, and the complement of
Nwell on this stream holds a second, device-free pocket that `klt erc` would
otherwise grade as a substrate region without a tap. `klt erc` takes the list
on trust. The report's input hash forces a regeneration when the stream
moves, but a regeneration re-grades against the *committed* boxes, so Comp
later drawn outside them is never graded and the run reads clean.

This driver re-derives the region from the stream and holds the committed
list to it:

1. `extent - merged Nwell`, with the extent the top cell's bounding box, is
   cut into polygons. Exactly one must bear Comp drawn outside Nwell, the
   diffusion that sits in the substrate. Zero or several fails: one box list
   describes one connected region.
2. The union of the boxes is that polygon exactly (both differences empty).
3. No two boxes share interior area, and their areas sum to the polygon's.
4. Every Comp shape outside Nwell lies inside the boxes.

Every comparison is in integer database units. Boxes are converted with the
nearest-database-unit rounding `klt erc` applies to `well_boxes`, so the
region compared here is the region `klt erc` grades. The Comp layer is the
`substrate_tap` tie's own `tap_layer` and the Nwell layer is the drawn
`well_layer` the spec declares, both read from the spec so this driver cannot
drift from the declaration it audits.

Read-only: nothing is written in either mode. Without `--check` a mismatch is
reported and the exit status is 0. Requires the `klayout` Python module; with
it absent the run self-skips (exit 0, on stderr) unless `--require-tools` is
given (exit 2). A mismatch under `--check`, or a spec or stream this driver
cannot read, exits 1.
"""

from __future__ import annotations

import argparse
import json
import math
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
runpy.run_path(str(REPO_ROOT / "sim" / "tools" / "repo_bootstrap.py"),
               run_name="__repo_bootstrap__")

from sim.harness.report import sha256_file  # noqa: E402

DEFAULT_GDS = REPO_ROOT / "layout" / "blocks" / "combiner_sampler" / "combiner_sampler.gds"
DEFAULT_SPEC = HERE / "erc-supply-spec-combiner_sampler.json"
DEFAULT_TOP = "combiner_sampler"
TIE_NAME = "substrate_tap"
TOOL = "check_combiner_sampler_well_boxes"

Box = tuple[int, int, int, int]


class CheckError(Exception):
    """The spec or the stream does not support the assertion."""


def _load_klayout():
    try:
        import klayout.db as db  # noqa: PLC0415
    except ImportError:
        return None
    return db


def _ld(text: str) -> tuple[int, int]:
    try:
        layer, datatype = text.split("/")
        return int(layer), int(datatype)
    except (AttributeError, TypeError, ValueError):
        raise CheckError(f"{text!r} is not a '<layer>/<datatype>' string") from None


def _ties(spec: dict) -> list[dict]:
    """The spec's `ties[]`, which must be a list of objects."""
    ties = spec.get("ties")
    if not isinstance(ties, list) or not all(isinstance(tie, dict) for tie in ties):
        raise CheckError("the spec's ties[] is not a list of objects")
    return ties


def substrate_tie(spec: dict) -> dict:
    """The one `ties[]` entry named `TIE_NAME`."""
    found = [tie for tie in _ties(spec) if tie.get("name") == TIE_NAME]
    if len(found) != 1:
        raise CheckError(
            f"the spec declares {len(found)} ties[] entries named {TIE_NAME!r}; expected exactly one"
        )
    return found[0]


def declared_layers(spec: dict) -> tuple[tuple[int, int], tuple[int, int]]:
    """`(nwell, comp)` layer numbers the substrate region is derived from.

    Comp is the `TIE_NAME` tie's own `tap_layer`. Nwell is the single drawn
    `well_layer` among the spec's ties: the well its `nwell_tap` sibling ties.
    """
    comp = _ld(substrate_tie(spec).get("tap_layer"))
    wells = {tie.get("well_layer") for tie in _ties(spec) if tie.get("well_layer")}
    if len(wells) != 1:
        raise CheckError(
            f"the spec declares {len(wells)} drawn ties[].well_layer values {sorted(wells)!r}; "
            "expected exactly one, the well the substrate is the complement of"
        )
    return _ld(wells.pop()), comp


def parse_boxes(tie: dict, dbu: float) -> list[Box]:
    """`tie["well_boxes"]` as integer database-unit boxes, as `klt erc` reads them.

    Every entry is validated rather than coerced, for the reason `klt erc`
    rejects a malformed one: a silently dropped box would weaken an assertion
    the caller believes they made. A box is `(left, bottom, right, top)`.
    """
    raw = tie.get("well_boxes")
    if not isinstance(raw, list) or not raw:
        raise CheckError(
            f"ties[{TIE_NAME}].well_boxes is not a non-empty list of "
            "[left, bottom, right, top] micrometre boxes"
        )
    boxes: list[Box] = []
    for index, entry in enumerate(raw):
        if not (
            isinstance(entry, list)
            and len(entry) == 4
            and all(
                isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
                for v in entry
            )
        ):
            raise CheckError(
                f"ties[{TIE_NAME}].well_boxes[{index}] is not four finite numbers "
                f"[left, bottom, right, top]: {entry!r}"
            )
        left, bottom, right, top = (round(v / dbu) for v in entry)
        if left >= right or bottom >= top:
            raise CheckError(
                f"ties[{TIE_NAME}].well_boxes[{index}] {entry} has no area at the "
                f"stream's {dbu} um database unit"
            )
        boxes.append((left, bottom, right, top))
    return boxes


def overlapping_pairs(boxes: list[Box]) -> list[tuple[int, int]]:
    """Index pairs whose boxes share interior area. Touching edges are disjoint."""
    pairs = []
    for i, (l1, b1, r1, t1) in enumerate(boxes):
        for j in range(i + 1, len(boxes)):
            l2, b2, r2, t2 = boxes[j]
            if max(l1, l2) < min(r1, r2) and max(b1, b2) < min(t1, t2):
                pairs.append((i, j))
    return pairs


def derive(db, gds: Path, top_name: str, nwell: tuple[int, int], comp: tuple[int, int]) -> dict:
    """The Nwell complement of one stream, split by whether it bears Comp outside Nwell."""
    layout = db.Layout()
    layout.read(str(gds))
    top = layout.cell(top_name)
    if top is None:
        raise CheckError(f"top cell {top_name!r} is not in {gds}")

    def region(layer: tuple[int, int]):
        index = layout.find_layer(*layer)
        if index is None:
            return db.Region()
        return db.Region(top.begin_shapes_rec(index)).merged()

    nwell_region = region(nwell)
    substrate = (region(comp) - nwell_region).merged()
    bearing, excluded = [], []
    for polygon in (db.Region(top.bbox()) - nwell_region).merged().each():
        if substrate.interacting(db.Region(polygon)).is_empty():
            excluded.append(polygon)
        else:
            bearing.append(polygon)
    return {
        "dbu": layout.dbu,
        "klayout_version": getattr(db, "__version__", None) or "unknown",
        "bearing": bearing,
        "excluded": excluded,
        "substrate": substrate,
    }


def _polygons_um(dbu: float, polygons: list) -> list[dict]:
    """Each polygon's bounding box (um) and area (um^2)."""
    out = []
    for p in polygons:
        box = p.bbox()
        out.append(
            {
                "bbox_um": [round(v * dbu, 4) for v in (box.left, box.bottom, box.right, box.top)],
                "area_um2": round(p.area() * dbu * dbu, 4),
            }
        )
    return out


def verify(db, gds: Path, top_name: str, spec: dict) -> dict:
    """Derive the region from `gds` and hold `spec`'s boxes to it.

    Returns the derivation facts and `problems`, one string per property that
    does not hold. A stream with other than one Comp-bearing polygon has no
    polygon to compare against, so it is the only problem reported.
    """
    nwell, comp = declared_layers(spec)
    if not gds.is_file():
        raise CheckError(f"{gds} does not exist")
    derived = derive(db, gds, top_name, nwell, comp)
    dbu = derived["dbu"]

    def area(region) -> float:
        return round(region.area() * dbu * dbu, 4)

    out = {
        "top": top_name,
        "dbu": dbu,
        "klayout_version": derived["klayout_version"],
        "complement_polygons": len(derived["bearing"]) + len(derived["excluded"]),
        "bearing": _polygons_um(dbu, derived["bearing"]),
        "excluded": _polygons_um(dbu, derived["excluded"]),
        "substrate_shapes": derived["substrate"].count(),
        "substrate_area_um2": area(derived["substrate"]),
        "problems": [],
    }
    boxes = parse_boxes(substrate_tie(spec), dbu)
    out["boxes"] = boxes
    if len(derived["bearing"]) != 1:
        out["problems"].append(
            f"{len(derived['bearing'])} polygons of the Nwell complement bear Comp outside "
            f"Nwell; expected exactly one, so the {len(boxes)} committed boxes describe no single region"
        )
        return out

    polygon = db.Region(derived["bearing"][0])
    polygon_um2 = area(polygon)
    region = db.Region([db.Box(*box) for box in boxes]).merged()
    outside, uncovered = region - polygon, polygon - region
    if not outside.is_empty():
        out["problems"].append(
            f"the boxes cover {area(outside)} um^2 outside the Comp-bearing polygon ({polygon_um2} um^2)"
        )
    if not uncovered.is_empty():
        out["problems"].append(
            f"the boxes leave {area(uncovered)} um^2 of the Comp-bearing polygon ({polygon_um2} um^2) uncovered"
        )
    area_sum = sum((right - left) * (top - bottom) for left, bottom, right, top in boxes)
    if area_sum != polygon.area():
        out["problems"].append(
            f"the {len(boxes)} box areas sum to {round(area_sum * dbu * dbu, 4)} um^2, "
            f"not the polygon's {polygon_um2} um^2"
        )
    for i, j in overlapping_pairs(boxes):
        out["problems"].append(f"well_boxes[{i}] and well_boxes[{j}] share interior area")
    stray = derived["substrate"] - region
    if not stray.is_empty():
        out["problems"].append(
            f"{stray.count()} of {derived['substrate'].count()} Comp-outside-Nwell shapes "
            f"({area(stray)} um^2) lie outside the boxes"
        )
    return out


def _rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return path.name


def _print_report(out: dict, gds: Path, spec: Path, spec_sha256: str) -> None:
    print(
        f"{out['top']}: substrate_tap well_boxes against the Nwell complement "
        f"(klayout {out['klayout_version']})"
    )
    print(f"  gds {_rel(gds)} sha256 {sha256_file(gds)}")
    print(f"  spec {_rel(spec)} sha256 {spec_sha256}")
    print(
        f"  complement polygons: {out['complement_polygons']} "
        f"({len(out['bearing'])} bearing Comp outside Nwell, {len(out['excluded'])} without)"
    )
    for poly in out["bearing"]:
        print(f"    bearing: bbox um {poly['bbox_um']}, area um2 {poly['area_um2']}")
    for poly in out["excluded"]:
        print(f"    excluded: bbox um {poly['bbox_um']}, area um2 {poly['area_um2']}")
    print(f"  boxes: {len(out['boxes'])}")
    print(
        f"  Comp outside Nwell: {out['substrate_shapes']} merged shapes, "
        f"{out['substrate_area_um2']} um2"
    )
    if not out["problems"]:
        print("  boxes equal the Comp-bearing polygon, are disjoint, and cover every Comp shape outside Nwell")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--gds", type=Path, default=DEFAULT_GDS)
    ap.add_argument("--spec", type=Path, default=DEFAULT_SPEC)
    ap.add_argument("--top", default=DEFAULT_TOP)
    ap.add_argument("--check", action="store_true", help="exit 1 when a property does not hold")
    ap.add_argument("--require-tools", action="store_true")
    args = ap.parse_args(argv)

    db = _load_klayout()
    if db is None:
        msg = f"{TOOL}: the `klayout` Python module is not installed"
        if args.require_tools:
            print(msg, file=sys.stderr)
            return 2
        print(msg + "; skipping", file=sys.stderr)
        return 0
    try:
        if not args.spec.is_file():
            raise CheckError(f"{args.spec} does not exist")
        try:
            spec = json.loads(args.spec.read_text())
        except ValueError as exc:
            raise CheckError(f"{args.spec} is not readable JSON: {exc}") from None
        if not isinstance(spec, dict):
            raise CheckError(f"{args.spec} is not a JSON object")
        out = verify(db, args.gds, args.top, spec)
    except CheckError as exc:
        print(f"{TOOL}: {exc}", file=sys.stderr)
        return 1
    _print_report(out, args.gds, args.spec, sha256_file(args.spec))
    if out["problems"]:
        for problem in out["problems"]:
            print(f"{TOOL}: {problem}", file=sys.stderr)
        n = len(out["problems"])
        what = "one well_boxes property does" if n == 1 else f"{n} well_boxes properties do"
        verdict = "FAIL" if args.check else "would fail --check"
        print(f"{TOOL}: {what} not hold on {_rel(args.gds)} ({verdict})", file=sys.stderr)
        return 1 if args.check else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
