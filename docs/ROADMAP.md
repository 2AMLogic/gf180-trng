# Roadmap

gf180-trng is a true random number generator on gf180mcu, an entropy source only, built with an
open-source flow, whose second job is to expose gaps in
[klayout-tools](https://github.com/2AMLogic/klayout-tools). It is driving toward every ratified
row of the README's target specification being met or superseded by a decision record, and toward
T1 on the klayout-tools design-evidence ladder: 22 of 22 rows in
[`signoff/records/t1-tier-report.json`](../signoff/records/t1-tier-report.json). After that the
README's maturity ladder continues to a DRC/LVS-clean layout, a shuttle seat, and measured silicon
over temperature, which is where the min-entropy claim is finally checked.

Status as of 2026-12-21, `main` @ `52cd341f`.

[`WORK_PLAN.md`](../WORK_PLAN.md) is the generated snapshot of issue labels;
[`spec-row-status.md`](spec-row-status.md) is the per-row evidence history. This file orders the work.

## Where it stands

**Maturity ladder** (README): simulation-complete → layout DRC/LVS-clean → shuttle seat → measured
silicon over temperature. The block is on the first rung. Nothing has been fabricated or measured.

**Specification.** Ratified 2026-07-31
([`spec/ratification-2026-07-31-target-spec.md`](../spec/ratification-2026-07-31-target-spec.md)),
amended only through [`spec/decision-records/`](../spec/decision-records/). README row tags today:

- `missed`: **Power** (active 748.2 µW against < 500 µW; idle 2.138 µA against < 1 µA) and **Area**
  (172 828.6 µm² against < 0.05 mm²). Tracker: #700.
- `unmeasured`: **Raw rate** (a derived target) and **Raw min-entropy per bit** (owed to measured
  silicon, DR-0004). Every other row is `specified` or `derived from target`.

**Design-evidence ladder.** The verdict of record reads **T1 19 of 22 met** (a `mixed-signal` block
is graded per partition). Tracker: #698. The three unmet rows:

| Row | Reason in the report | What moves it |
|---|---|---|
| 3.digital DRC clean | `check_failed`: 2737 violations, all `comp.tap_distance.{nwell,psub}.mv.1` | #717 (PR #1233), then #718 (PR #1238) |
| 5.analog corner verification | `no_evidence` | no ratified analog row has a measured quantity with a bound ([`signoff/README.md`](../signoff/README.md), "Item 5 analog") |
| 6.digital Monte Carlo | `no_evidence` | #1026 (PR #1029); the pinned 0.8.0 grader refuses the statement, klayout-tools#6938 |

Since the 2026-11-16 revision of this file, 6.analog became `met` on the sized mismatch campaign
(#1025, 220 seeded draws per measurement, limits from DR-0033) and 11.analog became `met` once the
analog ERC supply specs declared `ties[]` (#701).

**Where `main` and its documents disagree.** Each was checked against the tree at the sha above.

1. *The 30 µm tapcell re-placement is still not in the tree.* `layout/digital/build.py` has no
   pitch setting and `layout/digital/reports/tap-distance.json` reads `verdict: fail`. How the
   earlier attempt was lost is in
   [`merge-conflict-loss-audit-2026-11-15.md`](merge-conflict-loss-audit-2026-11-15.md); the redo is
   PR #1233, open.
2. *Two Power totals are in the tree.* README and `spec-row-status.md` quote 748.2 µW with the
   ring-liveness samplers excluded and still call their record a gap owed to #810.
   `sim/characterization-analog-summary.md` carries the measured sampler term (#810, closed) and
   reads 809.8 µW at the 1 MHz digital clock, 479.8 µW at 2 kHz. The row is `missed` either way at
   1 MHz. No issue tracks reconciling the two.
3. *`signoff/README.md` says 6.digital waits on klayout-tools#2865 reaching a release.* #1026
   records that it shipped in 0.8.0, this repository's grader pin, and that the pinned grader
   returns `not_applicable_statistical_row` instead.
4. *The trackers trail the report.* #698's body reads 18 of 22; #700's title quotes 758 µW and
   0.176 mm², neither of which is the README's figure.

## Now

In flight, not to be duplicated. Each is one stack or one pull request.

- **Land the digital re-placement and its evidence (#717, #718).** PR #1233 places the block at a
  30 µm tapcell pitch (14.857 µm measured against the retained 15 µm MV limit, digital DRC clean on
  its branch). PR #1238 is stacked on it: it re-merges the routed stream so the floorplan composer
  accepts it (#1075) and refreshes the evidence DR-0029 inventories. #1238 merges into the #1233
  branch first, then #1233 returns to review. PR #1239 (merged today) changed the SDF generator and
  re-minted the post-route record on `main`, so the stack takes `main` before minting evidence.
  Done when `tap-distance.json` no longer reads `fail`, `layout/digital/reports/drc.json` reports no
  `comp.tap_distance.*` violation, each listed artifact is a new append-only record on the
  re-placed geometry, and the tier report shows 3.digital `met`. #487 closes with it.
- **Record the 6.digital outcome (#1026, PR #1029).** The hash-bound "not applicable" statement, or
  the pinned grader's refusal of it, committed as evidence. The row itself moves only upstream
  (Blocked and waiting).
- **Pin `run_demo.py`'s own imports in the item 7 source inventory (#942, PR #961).** In review
  with changes requested.

## Next

- **Close out #1075 once the stack is on `main`.** Its last re-check lists what to verify: marker
  and name evidence, the digital ring fit, whole-floorplan composition, and a tools-required
  comparison with a negative control.
- **Correct the README's "not DRC-clean" statements** when `drc.json` and `floorplan.drc.json`
  change. `check.py` hashes the README, so this rides with the stack or follows it immediately.
- **Reconcile the Power totals** (item 2 above). Needs an issue. Done when README,
  `spec-row-status.md` and `sim/characterization-analog-summary.md` quote the same total and
  `power_rollup.py` reproduces it.
- **Refresh `signoff/README.md`'s 6.digital paragraph and the bodies of trackers #698 and #700**
  against the tier report (items 3 and 4 above).
- **Consolidate the five file-SHA-256 helpers (#1065)**, once its hold is re-read.

## Later

- **5.analog.** Question first: which analog quantity gets a ratified bound that a `klt sim`
  envelope can report pass or fail on? That is a decision record, not a simulation.
- **Power and Area rows.** The standing rulings on #700 keep both bounds and ask for analysis
  before another design round. Question first: do the levers ranked in `spec-row-status.md` and
  the `docs/area-*-2026-11-09.md` studies reach the bounds, or is there evidence of physical
  unreachability to bring back as a new decision?
- **Out-of-envelope health-test behavior.** [The plan](out-of-envelope-characterization-plan.md)
  found no supported simulation grid. Question first: what model range holds outside the envelope?
- **The shuttle-seat rung.** [`chipalooza/challenge-3-proposal.md`](chipalooza/challenge-3-proposal.md)
  is a written proposal for one program; its repository-status paragraph predates the composed
  floorplan and the clean digital LVS and needs a refresh before it is used.

## Blocked and waiting

- **#486** needs a controlled GF180MCU DRM revision, or written confirmation of the device-class
  column, for LU.3/LU.4. It gates the final acceptance of #449 and #487 only (operator triage,
  2026-10-15).
- **6.digital** waits on klayout-tools#6938 (mixed-signal item 6 scoping). DR-0036 keeps the grader
  pin at 0.8.0 and leaves that issue out of scope.
- **Power row.** Which digital clock rate the row is judged at is a ruling requested on #700
  (`spec-row-status.md`, "Open spec question"); DR-0017's idle-current options are unchosen.
- **#325** (a Python 3 runtime for the Auditor's local validation) is a capability request.

## Not planned

- A DRBG, seeding or reseeding semantics, or bulk-rate operation (README, "Scope"). The
  [higher-rate study](higher-rate-source-options-study.md) commits to nothing.
- A simulated min-entropy figure or an SP 800-90B validation claim before silicon (DR-0004).
- Relaxing a ratified row to make a result pass; an unmeetable row gets a superseding decision record.

## Open direction questions

1. Is the Power row judged at the 1 MHz digital clock or at the 2 kHz ratified raw rate? At 2 kHz
   the committed model reads under the bound; at 1 MHz it is missed.
2. Which of DR-0017's idle-current options is chosen, so the record can leave `Proposed`?
3. Will a controlled DRM revision or foundry confirmation be sought for #486, or does the MV-column
   reading stand as the accepted basis for closing #449 and #487?
4. Does 6.digital stay `unmet` until klayout-tools#6938 changes the grader, or is the recorded
   refusal in PR #1029 the accepted end state for that row?
5. After T1, which shuttle is the block aimed at, and is the Chipalooza proposal to be refreshed
   and sent?
