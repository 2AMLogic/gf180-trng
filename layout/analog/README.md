# Analog supply-ERC specs

`klt erc` supply specs and reports for the analog regions, the analog
column's evidence for T1 item 11 (issues #327 and #701). Reproduce with
`klt` 0.9.0 on KLayout 0.30.10, the release and engine the committed
reports record under `provenance.klt_version` and
`provenance.klayout_version` (an earlier revision of this file said 0.6.0,
the producer pin of the time; the reports were first re-produced under
0.9.0 by #705 / PR #826). Under that pair the three commands below write
the committed reports byte for byte:

```sh
klt erc layout/rings/ro_ring11/ro_ring11.gds layout/analog/erc-supply-spec-rings.json --top ro_ring11 --format json
klt erc layout/rings/ro_ring11_ring2/ro_ring11_ring2.gds layout/analog/erc-supply-spec-rings.json --top ro_ring11_ring2 --format json
klt erc layout/blocks/combiner_sampler/combiner_sampler.gds layout/analog/erc-supply-spec-combiner_sampler.json --top combiner_sampler --format json
```

(`klt erc` exits 4 on these because no antenna PDK is given; `erc_status`
is the field that carries the ERC verdict, and the antenna half of the
report is `not_checked`, not passed.) Output goes to `reports/`.

Every declaration was read off the committed streams:

- Layers: rings draw 30/0, 22/0, 21/0, 31/0, 32/0, 33/0, 34/0, 35/0, 36/0,
  so the stackup stops at Metal2 (31/0 Pplus and 32/0 Nplus arrived with
  #705 / PR #826's well and substrate taps); combiner_sampler also draws
  38/0 (Via2) and 42/0 (Metal3).
- Supply text: rings carry `vddr` and `vss` on 34/10 only; combiner_sampler
  carries `vdd` and `vss` on both 34/10 and 36/10. Those spellings are the
  declared `nets[]`. Region-level names (`vddr1`, `vddr2`, `vsubs`) exist
  only in the floorplan stream, which also holds the digital region.
- Pass condition: each supply resolves to exactly one island (no
  `erc.unconnected_net`, no `erc.supply_short`), and every declared
  `ties[]` entry is checked with zero `erc.missing_tie`.
- `ties[]`: two entries per spec, one per body, declared since #701 — see
  below.
- The specs carry no `_comment` key: the `klt` build on some hosts rejects
  unknown keys, so the rationale lives here instead.

## `ties[]`

Until #701 neither spec declared a `ties[]` entry, and each carried a
`ties_disclosure` of kind `unexpressible`. That disclosure's stated reason
— no Nplus, Pplus or LVPWELL drawn, every PMOS on a floating well — was
true when #327 wrote it and stopped matching the streams when #705 / PR
#826 drew the taps. From then on every body resolved to a real net for LVS
and extraction, but not for ERC: `erc.missing_tie` was not computed, and
T1 item 11's analog row read
`unmet` / `supply_spec_disclosed_unexpressible` for that reason alone.

Both specs now declare the two bodies a hand-drawn gf180mcu cell has:

- `nwell_tap` — the PMOS body. `well_layer` 21/0 (Nwell, drawn),
  `tap_layer` 22/0 (Comp) narrowed by `tap_requires` 32/0 (Nplus): the
  `Comp ∩ Nplus` N+ well strap, wired to `Metal1` and declared against the
  region's own supply, `vddr` on the rings and `vdd` on combiner_sampler.
  `klt erc` grades each merged Nwell shape on its own — eleven per ring,
  seven on combiner_sampler — and each must hold a tap that reaches the
  declared net through the drawn routing.
- `substrate_tap` — the NMOS body. The P-type bulk is marked by no layer
  in these streams (LVPWELL, 204/0, is still not drawn), so `well_layer`
  is `null` and the spec asserts the substrate region instead (next
  section). `tap_layer` 22/0 narrowed by `tap_requires` 31/0 (Pplus): the
  `Comp ∩ Pplus` strap, wired to `Metal1`, declared against `vss`.

On the tap side both entries are ordinary geometric checks: the
`tap_requires` narrowing removes the source/drain diffusion from the tap,
which is what keeps them out of the `degenerate_tap_declaration` skip.
With bare Comp as the tap layer instead, `klt erc` reports the tie as
skipped and `erc_status` as `clean_partial` (checked on ring1 as a
control; not committed).

### The substrate region

The well side of `substrate_tap` is the caller's assertion in both specs,
because no layer draws it. `klt erc` grades it under
`erc_coverage.checked_by_well_assertion`, refuses an assertion
indistinguishable from the whole top-cell extent
(`degenerate_well_assertion`), and the T1 grader repeats the cited run's
list in its `power_delivery.ties_checked_by_well_assertion`. The two
specs name the region differently, because the two streams differ:

- **Rings: `well_complement_of: "21/0"`.** `klt erc` derives the region
  on every run — the top-cell extent minus merged Nwell — so it follows
  the layout instead of a hand-kept list. On either ring that is one
  polygon: the extent (-4.05, -0.55)–(88.5, 4.2) µm around eleven Nwell
  holes.
- **combiner_sampler: `well_boxes`, 22 boxes.** The same complement is two
  polygons here. One is connected and holds every Comp shape outside
  Nwell. The other is a pocket at (36.13, -0.93)–(42.39, 0.31) µm,
  7.7624 µm², inside the `xa1__xor2` site and enclosed by Nwell on three
  sides and by the cell edge below. It draws no Comp, poly or contact —
  only a Pplus sliver along its top edge — so no device sits in it; but
  declared through the complement it is graded as a substrate region
  without a tap. It is the single `erc.missing_tie` finding of a
  `well_complement_of` run on this stream (`erc_status: violations`;
  checked as a control, not committed). The pocket is excluded by name,
  in this file, rather than by a rule that could silently drop other
  regions.

The boxes were derived from the stream, not drawn by hand:

1. `extent − merged Nwell`; keep the polygon that interacts with Comp drawn
   outside Nwell.
2. Cut it into strips at each distinct y of its vertices (nine values,
   from -0.93 to 15.95 µm). Inside a strip the polygon is a union of
   x-intervals, each one box: 44.
3. Join touching boxes that share an x-span (vertically) or a y-span
   (horizontally) until no two join: 22. The joining order is not unique;
   any partition whose union is the polygon is equivalent.

The union of the 22 boxes is the polygon exactly (both differences are
empty) and the boxes are disjoint (their areas sum to the polygon's
4888.5876 µm²). Every Comp shape outside Nwell — 64 merged shapes,
46.7104 µm², which include the twelve P+ substrate taps — lies inside
them, and the pocket does not. A committed driver re-derives all of that
from the stream on every run and fails when it no longer holds (#1209):

```sh
python3 layout/analog/check_combiner_sampler_well_boxes.py --check --require-tools
```

The three properties are, in order: the boxes equal the Comp-bearing
polygon exactly (both differences empty, in integer database units, with
the boxes rounded the way `klt erc` rounds them); no two boxes share
interior area, and their areas sum to the polygon's; every Comp shape
outside Nwell lies inside the boxes. The driver also fails when the
complement has no Comp-bearing polygon, or more than one: one box list
describes one connected region. `--check` exits 1 on a mismatch, and
`--require-tools` turns a missing `klayout` Python module into an exit 2
instead of a skip. Without `--check` the driver prints the derivation and
any property that does not hold and exits 0, which is how a new list is
measured after the stream moves. It writes nothing. The PR-blocking check
list runs it as `npm run check:analog-well-boxes`, where it self-skips
without the module; the workflow's signoff job runs the strict form above.

### What the reports say, and what they do not

All three committed reports read alike:

- `erc_status: "clean"` and `erc_findings: []`: zero `erc.missing_tie`,
  zero `erc.unconnected_net`, zero `erc.supply_short`.
- `erc_coverage.checked` carries `erc.missing_tie:["nwell_tap"]` and
  `erc.missing_tie:["substrate_tap"]`; `skipped` is empty,
  `missing_tie_checked` is `true` and `ties_disclosure` is `null`.
- Each supply resolves to one island (`matched_islands: 1` against
  `expected_islands: 1`).
- `layers_in_stream_without_declaration` is empty; before #701 it listed
  21/0, 31/0 and 32/0.

What that does not cover:

- `erc.supply_short` is `inapplicable` (`substrate_continuity_not_modelled`),
  as it is on the digital partition's own report. `klt erc` does not treat
  the bulk as a conductor, so a short *through* the substrate is outside
  its model; the zero in `erc_findings` is not a computed no-short
  verdict.
- One region, one tap. `klt erc` merges the asserted region into one
  polygon and asks for at least one tap in it that reaches the declared
  net. It does not check tap-to-tap spacing, or that each device lies
  next to a tap; the analog DRC deck carries no latch-up rule either
  (`layout/README.md`).
- The combiner/sampler `well_boxes` assertion is re-measured, not trusted.
  Its `erc_coverage.well_assertion_coverage` entry, verbatim:

  ```json
  {
    "id": "erc.missing_tie:[\"substrate_tap\"]",
    "tap_layer": "22/0",
    "drawn_tap_area_um2": 98.9824,
    "uncovered_tap_area_um2": 52.272,
    "uncovered_tap_fraction": 0.528094,
    "extent_uncovered_fraction": 0.028942
  }
  ```

  `uncovered_tap_area_um2` is drawn Comp outside the asserted region. The
  tool measures the whole `tap_layer` — every diffusion shape, before the
  `tap_requires` narrowing and regardless of the sibling `nwell_tap`
  entry — so the figure is the PMOS diffusion and N+ straps inside Nwell
  (98.9824 − 46.7104 µm²): `nwell_tap`'s territory, which is never
  substrate. Against the geometry `substrate_tap` is about — Comp outside
  Nwell — the uncovered area is 0, which is the third assertion above.
  Read the entry as a change detector, then: any Comp later drawn outside
  the boxes adds to 52.272 µm², and the fixed offset has to be subtracted
  by hand. That offset is a tool-side reporting gap, filed generically as
  [klayout-tools#9344](https://github.com/2AMLogic/klayout-tools/issues/9344).
- `vsubs` is not a label in any of the three streams (the guard ring lives
  only in the floorplan abstract), and the declared names are the
  cell-level `vddr`/`vdd`, not the region-level `vddr1`/`vddr2`.

The tie checks are live, not vacuous. As a scratch control, declaring each
tie against the other supply on the committed streams turned `erc_status`
to `violations` with twelve `erc.missing_tie` findings on ring1 (the
eleven Nwell shapes and the substrate) and eight on combiner_sampler (seven
and one). Not committed; re-run it on a copy of a spec.

The composed floorplan stream (all four regions, the region-level names
`vddr1`/`vddr2`/`vdd`/`vddd`/`vss`, Metal1-Metal5) has its own spec and report
under `layout/floorplan/` (issue #447), cited by no manifest item. It still
declares no `ties[]` and discloses the omission as `unexpressible`, for the
same pre-#705 reasoning these specs carried until #701; that disclosure is
not refreshed here. The three reports above are the per-region tie
evidence.
