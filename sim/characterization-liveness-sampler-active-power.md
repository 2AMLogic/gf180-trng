# Shipped liveness samplers in the whole-block active-power ledger

Issue [#463](https://github.com/2AMLogic/gf180-trng/issues/463). Status:
**the ledger now accounts for the two shipped per-ring liveness samplers
(`xsr1`, `xsr2`) and the measurement is defined, committed and unit-tested, but
only two of its 27 PVT points were simulated**: `tt` / 27 °C / 3.30 V and the
ledger's binding corner `ff` / −40 °C / 3.63 V
([#810](https://github.com/2AMLogic/gf180-trng/issues/810)), both local
single-point probes. The other 25 points are explicit gaps because the batch
submit failed. See "Run status". Until they are filled, every active total the
ledger prints at an unmeasured corner **excludes** the liveness samplers and is
a lower bound; the binding corner's total carries every term the ledger models.

**This document is an ordinary summary, not evidence.** The evidence is
`sim/records/2026-10-10-sampler-core-liveness-active-01.md` with the attempt
record `…-attempt-01.md`, and
`sim/records/2026-11-09-sampler-core-liveness-active-01.md` for the binding
corner. It changes no specification row, no decision record
and no signoff verdict. In particular it does **not** ratify
[`DR-0016`](../spec/decision-records/DR-0016-per-ring-liveness-monitor.md), which
stays `Proposed`: the samplers are already in `design/sampler_core.spice`
(integration amendment, #65), and measuring circuitry that is already built does
not decide whether to keep it.

## The scope mismatch

`sim/tools/power_rollup.py` summed the array, the raw-bit/valid sampler pair
(`xsb`, `xsv`) and the digital section, and described the liveness digitizer as
uninstantiated and optional. `design/sampler_core.spice` instantiates four
`sampler_dff` cells: `xsb`, `xsv`, `xsr1`, `xsr2`. The last two digitize the
buffered ring outputs `ro1`/`ro2`. They were in no active-power term.

## Inventory

`power_rollup.py` now reads the instances out of the generated netlist and maps
each to exactly one required ledger term; `--check` fails on an unmapped
instance (a missing term) or an instance claimed twice.

| Instance | Cell | Ledger term | Evidence family |
|---|---|---|---|
| `xdut` | `ro_array_core` (two rings, two ring buffers, XOR) | `array` | `ro-array-core-pvt-q`, `ro-array-core-power` |
| `xsb`, `xsv` | `sampler_dff` | `sampler_raw` | `sampler-dff-active-current` × the corner's `xo` rate |
| `xsr1`, `xsr2` | `sampler_dff` | `liveness` | `sampler-core-liveness-active` (new) |
| digital section | `trng_top` logic | `P_digital` (outside `sampler_core`) | `digital-sta-power` |

The `liveness` term has two parts that are kept apart so nothing is counted
twice:

- **the flops themselves**, `V · (I_data + 2 · f_clk · q_clk)`: `I_data` is the
  ring-data charge per second from the new record; `q_clk` is the clock-cycle
  charge from `sampler-dff-active-current`, the same source and form
  `power_rollup.py` already uses for `xsb`/`xsv`;
- **the taps' loading of the array**, a signed delta. The array records the
  ledger reads were taken without the taps, so the extra load on `ro1`/`ro2`
  and the ring buffers is not in them. The new deck runs a control array
  (`xsb`/`xsv` only) beside the tapped one in the same simulation, so the delta
  is a like-for-like difference, not a comparison across records.

**Idle is reviewed separately, and no second idle term is added.**
`sampler-core-idle-leakage` instantiates the whole `sampler_core`, so `xsr1` and
`xsr2` leakage is already inside the 32.77 nA analog idle figure. A regression
test pins that scope.

## Method

`sim/tb/sampler-core-liveness-active/` puts `xsb`, `xsv`, `xsr1`, `xsr2`, each
ring, and the buffer/XOR tree on separate 0 V sense-source branches with ideal
charge integrators, next to the control array. Charge is read at the 2nd and
6th rising ring crossings (four ring periods), as `ro-array-core-pvt-q` does.
The clock charge is removed inside the run: `xsv`'s D is tied high, so its
window charge is a pure clock-cycle load over the same window and phases `xsr`
sees; `Q(xsr) − Q(xsv)` is the ring-data charge. The arithmetic lives in
`sim/tools/liveness_sampler_power.py`, not in `.meas` expressions.

Declared rates: the ledger evaluates the clock term at the historical 1 MHz
sample clock and at a 0.5 MHz half-rate point (`DECLARED_RATES_HZ`, hard-coded,
not selectable); both are comparison rates only. The whole-block rollup at the
historical rate is reproduced with `power_rollup.py --rate 1e6`, whose default
is the current ratified 2 kHz raw rate, per
[`DR-0011-raw-rate-at-the-measured-starved-cell-jitter-energy`](../spec/decision-records/DR-0011-raw-rate-at-the-measured-starved-cell-jitter-energy.md).
The deck itself uses a local 10 ns clock so a few whole cycles fit in the
window; the recorded quantities are per-event charges, and the data term is set
by the ring rates, which the clock does not move. The grid is the 27-point PVT
grid of `ro-array-core-pvt-q` (`tt`/`ff`/`ss` × −40/27/125 °C × 2.97/3.30/3.63 V).

## What was measured

First point, `tt` / 27 °C / 3.30 V, pre-layout, local `ngspice` 42; the binding
corner, `ff` / −40 °C / 3.63 V, is run 3 of "Run status" below:

| Quantity | Value |
|---|---|
| ring frequencies, tapped (control) | 150.3 (149.8) MHz and 160.8 (160.2) MHz |
| data charge per ring transition | 9.71 fC (ring 1), 9.00 fC (ring 2) |
| `xsr1`/`xsr2` ring-data power | 19.19 µW |
| clock term at 1 MHz (`2 · f_clk · q_clk`, from `sampler-dff-active-current`) | 0.05 µW |
| loading change of the array (tapped − control) | +6.08 µW |
| liveness term total | **25.32 µW** |

Like-for-like effect on that corner's whole-block active total at the
historical 1 MHz clock (`power_rollup.py --rate 1e6`):
536.2 µW without the samplers, **561.6 µW with them**
(112.3 % of the 500 µW row; the sum without them was already 107.2 %). The
samplers add 5.1 % of the row's budget at this corner. Both totals carry the
digital term the rollup reads today, gate-level power of
343.6 µW at `ff_125C_3v60`/`rc-max`, the same term in every row. It moves
with every digital rebuild and takes both figures with it (three times since
the first point was recorded, #709, #866 and #717); the 25.32 µW the samplers add
here does not. The ledger's binding corner is `ff` / −40 °C / 3.63 V; when
only that first point existed its total was a lower bound, and run 3 below
measures it: 753.7 µW without the samplers, **815.3 µW with them**
(163.1 % of the row at the historical 1 MHz clock;
480.3 µW, 96.1 %, at the ratified 2 kHz).

The loading delta is not small next to the flops themselves: roughly a quarter
of the liveness cost at this corner is the array's own supply power rising with the taps
attached (ring frequency within 0.4 % of the control, supply power +6 µW), which a flops-only
measurement would have missed.

**Why the historical 81.3 µW is not used.** `ring-liveness-tap-power` measured a
tap on the *unbuffered* array, at `ff` / −40 °C / 3.63 V, with a 10 ns clock
averaged over a 48 ns window. That is a different topology (no ring buffer
between the ring and the sampler), a different corner and a different rate, so it
is neither a drop-in correction nor comparable to the 25.32 µW above. The constant
is retained in `power_rollup.py` only as a named, never-added `HISTORICAL_…`
context value. `--with-taps` now adds only the unshipped metastability hybrid;
adding the historical liveness constant on top of the shipped term would have
counted the samplers twice, and a test pins that.

## Run status

| # | Date | What | Outcome |
|---|---|---|---|
| 1 | 2026-10-10 | Whole 27-unit grid, `--backend batch` (fleet job `klt-sim-36eae9fed238`) | Rejected by the runner before any simulation: runner `klt 0.5.0`, client `0.7.0` (`batch_runner_version_mismatch`); no measurement. Recorded in `2026-10-10-sampler-core-liveness-active-attempt-01`. The same skew blocked the `sampler-array-fs-sf` campaign; no compatible client/runner pair exists, and it is already tracked upstream, so no new tool issue was filed. |
| 2 | 2026-10-10 | Single-point probe `tt/27/3.30`, `--backend local` | Measured: `2026-10-10-sampler-core-liveness-active-01`. |
| 3 | 2026-11-09 | Single-point probe `ff/-40/3.63` (the corner where the array terms bind), `--backend local` | Measured: `2026-11-09-sampler-core-liveness-active-01`. Data term `p_live_data_w` 39.81 uW (rate-independent; the clock-charge part is added per rate by `power_rollup.liveness_active`) plus 21.78 uW signed array loading; `sim/tools/active_power_breakdown.py` now carries this as a measured row, giving a whole-block total of 809.8 uW at 1 MHz and 479.8 uW at the ratified 2 kHz (corners: array and sampler `ff`/-40 C/3.63 V, digital `ff_125C_3v60`). The Power row and its bound are not edited. |

The grid was **not** run as a local loop. Remaining gaps, to be filled by one
`liveness_sampler_power.py run --backend batch` submit when a compatible fleet is
available, then `record`:

- 25 of 27 PVT points (the binding `ff` / −40 °C / 3.63 V point is measured, attempt 3);
- the rate dependence is applied analytically (data term independent of
  `f_clk`), not re-simulated at 1 MHz;
- post-layout: the analog block is not laid out.

## Adoption

Nothing here is a verdict change, and no decision is needed yet: the active row
is already missed by the whole block (see
[`characterization-startup-and-power-budget.md`](characterization-startup-and-power-budget.md)
and DR-0023), and the liveness term moves that miss further, not across the line.
`sim/characterization-analog-summary.md` is pinned by a signoff evidence envelope
(its content hash is cited by `signoff/evidence/characterization-analog.generic.json`),
so it is not edited by a measurement alone: on #810 the operator widened that
issue's scope (2026-12-06), and the summary, its envelope and the higher-rate
study were refreshed together with the binding-corner record. The other 25
corners' totals stay lower bounds until the grid is complete.

Once the full grid is measured, the corrected default total at the binding corner
is presented from `power_rollup.py` for whatever decision follows; the ledger is
not silently re-baselined by this change. Historical records are unchanged.

## Reproduce

```sh
python3 sim/tools/liveness_sampler_power.py plan
python3 sim/tools/liveness_sampler_power.py emit --check
python3 sim/tools/liveness_sampler_power.py run --outdir DIR --backend batch        # the grid
python3 sim/tools/liveness_sampler_power.py run --outdir DIR --backend local --only tt/27/3.30   # one probe point
python3 sim/tools/liveness_sampler_power.py analyze DIR/*.report.json
python3 sim/tools/liveness_sampler_power.py record DIR/*.report.json
python3 sim/tools/power_rollup.py            # ledger, inventory, per-corner gaps
python3 -m unittest sim.tests.test_liveness_sampler_power
```

**The `job_ceiling` warning on a fleet re-submit of the grid is advisory
([#974](https://github.com/2AMLogic/gf180-trng/issues/974)).**
`request-grid.json` declares `options.timeout_s` 7200 s, so a
`--backend batch` run of the grid prints klt's advisory warning that the
conservative serial bound (27 x 7200 s + 120 s) exceeds the fleet's 3600 s
whole-job ceiling. Fleet submits whose logs are preserved in this repo print
it too, passing or not — the 2026-10-15 supply-ripple campaigns, the
sampler-array `fs_sf_capture` `-05`/`-06` submits and the 2026-11-05 /
2026-11-15 ring2-pex publish logs — so it is not a defect in this request,
and no multi-unit request can clear it at this `timeout_s` (even the
warning's suggested 3480 s leaves a 2-unit job over the bound). Not every
fleet campaign prints it: the passing 2026-11-13 `ro-ring5-starved-jitter`
red-supply runs, whose requests declare `timeout_s` 3480 s, preserved submit
logs with no warning, and the committed evidence does not establish why.
The only measured
runtime for this deck is the local single-point probe above, 14.0 s for one
unit (`report-unit.json`, record `-01`); the grid's one fleet submit was
rejected before any simulation (see "Run status"), so no job
`elapsed_seconds` exists yet. The warning becomes a real hazard only if a
grid re-run's `elapsed_seconds` approaches 3600 s — the fleet then kills the
job and reports all 27 units `batch_job_timeout` — at which point the grid
must be split into several requests, as the ripple campaign split its 2 MHz
requests, not rescued by lowering `timeout_s`. The measured-runtime table
across the affected generators lives in
[`characterization-array-fs-sf-capture.md`](characterization-array-fs-sf-capture.md),
"Reproduce (cold start)".
