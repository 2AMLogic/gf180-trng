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
| 6.digital Monte Carlo | `no_evidence` | #1026 needs a local grader decision. PR #1029 reproduces the 0.8.0 refusal. |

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
   reads 809.8 µW active at the 1 MHz digital clock and 479.8 µW at 2 kHz. Idle exceeds its
   limit at both rates. No issue tracks reconciling the two active totals.
3. *`signoff/README.md` still points to a pending release for 6.digital.* The pinned 0.8.0
   grader includes klayout-tools#2865. On PR #1029 it refuses the hash-bound statement with
   `not_applicable_statistical_row` because it scans the whole mixed-signal spec. On `main`
   the statement is absent and the report gives `unmet / no_evidence`.
4. *The trackers trail the report.* #698's body reads 18 of 22; #700's title quotes 758 µW and
   0.176 mm², neither of which is the README's figure.

## Now

- **Land the digital re-placement and its evidence (#717, #718).** PR #1233 places the block at a
  30 µm tapcell pitch (14.857 µm measured against the retained 15 µm MV limit, digital DRC clean on
  its branch). PR #1238 is stacked on it: it re-merges the routed stream so the floorplan composer
  accepts it (#1075) and refreshes the evidence DR-0029 inventories. #1238 merges into the #1233
  branch first, then #1233 returns to review. PR #1239 (merged today) changed the SDF generator and
  re-minted the post-route record on `main`, so the stack takes `main` before minting evidence.
  Done when `tap-distance.json` no longer reads `fail`, `layout/digital/reports/drc.json` reports no
  `comp.tap_distance.*` violation, the generated artifacts in DR-0029's inventory are refreshed
  against the final geometry, each current simulation record whose inputs changed has a superseding
  append-only record at the same PVT coverage, each retained record has its input identities
  documented (#718 keeps the extracted/routed ring startup records if their inputs are identical),
  and the tier report shows 3.digital `met`. This completes #717 and #718.
  Closing their parent #487 also requires #486 to confirm the applicable LU.3/LU.4 DRM column.

## Next

- **Close out #1075 once the stack is on `main`.** Its last re-check lists what to verify: marker
  and name evidence, the digital ring fit, whole-floorplan composition, and a tools-required
  comparison with a negative control.
- **Correct the README's "not DRC-clean" statements** when `drc.json` and `floorplan.drc.json`
  change. `check.py` hashes the README, so this rides with the stack or follows it immediately.
- **Reconcile the Power totals** (item 2 above). Needs an issue. Done when README,
  `spec-row-status.md` and `sim/characterization-analog-summary.md` quote the same total and
  `power_rollup.py` reproduces it.
- **Refresh `signoff/README.md`'s 6.digital paragraph** to distinguish the report on `main`,
  the refusal on #1029 and the released partition-scoping support. Update #698 against the
  tier report and #700 against the README figures.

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
- **6.digital (#1026, PR #1029).** klayout-tools closed #6938 on November 23 and shipped
  partition scoping in v0.10.0. DR-0036 retains the local 0.8.0 pin. PR #1029 is held for a choice
  between adopting a grader with partition scoping and re-grading, or keeping the pin and
  recording its refusal with 6.digital still unmet.
  [Upstream ruling](https://github.com/2AMLogic/klayout-tools/issues/6938) ·
  [Local hold re-check](https://github.com/2AMLogic/gf180-trng/pull/1029#issuecomment-7466918296)
- **Post-route re-run (#942, PR #961 and #1065).** PR #961 pins `run_demo.py`'s imports in the
  item 7 source inventory. The operator parked it until a re-run under the pinned engine
  can land with or immediately before #961.
  Fold #1065's three remaining SHA-256 helper changes into that re-run and republish the evidence.
  The pinned files are `design/synth.py` and the post-route bench's `input_inventory.py` and
  `run_demo.py`. PR #1067 already converted `signoff/publish_item6.py`. The helper in
  `signoff/inventories.py` stays independent because it audits the harness's own output.
  [#961 hold](https://github.com/2AMLogic/gf180-trng/pull/961#issuecomment-7464535179) ·
  [#1065 ruling](https://github.com/2AMLogic/gf180-trng/issues/1065#issuecomment-7109914982)
- **Power row.** #700 asks which clock rate sets the active-power comparison. Idle current is
  2.138 µA at either rate and must be below 1 µA, so the combined Power row remains `missed`.
  DR-0017's idle-current options are still open.
- **#325** (a Python 3 runtime for the Auditor's local validation) is a capability request.

## Not planned

- A DRBG, seeding or reseeding semantics, or bulk-rate operation (README, "Scope"). The
  [higher-rate study](higher-rate-source-options-study.md) commits to nothing.
- A simulated min-entropy figure or an SP 800-90B validation claim before silicon (DR-0004).
- Relaxing a ratified row to make a result pass; an unmeetable row gets a superseding decision record.

## Open direction questions

1. Which rate governs the < 500 µW **active-power** limit, the 1 MHz digital clock (809.8 µW)
   or the 2 kHz ratified raw rate (479.8 µW)? Idle current is 2.138 µA at both rates, above
   the 1 µA limit, so the combined Power row misses either way.
2. Which of DR-0017's idle-current options is chosen, so the record can leave `Proposed`?
3. For #486, will a controlled DRM revision or written foundry confirmation establish the
   applicable column for final acceptance of #449 and #487?
4. For 6.digital, should #1026 adopt a grader with partition scoping, re-render the statement
   and re-grade, or keep 0.8.0 and record the refusal reproduced on PR #1029?
5. After T1, which shuttle is the block aimed at, and is the Chipalooza proposal to be refreshed
   and sent?
