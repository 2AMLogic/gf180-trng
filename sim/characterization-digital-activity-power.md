# Digital section: workload-dependent power from post-route switching activity

Status: measurement complete for issue [#453], the per-net switching-activity
follow-up that [DR-0023] named when it made the whole-block digital power term
a gate-level measurement. **Characterization only.** The ratified rollup
(`python3 sim/tools/power_rollup.py`) and every specification target are
unchanged; nothing here is adopted into either (see "What changes in the
budget, and what does not").

[DR-0023]: ../spec/decision-records/DR-0023-power-rollup-digital-term-becomes-measured-gate-level-power.md
[#453]: https://github.com/2AMLogic/gf180-trng/issues/453

## 0. Findings

1. **The uniform 0.25 transitions/net/cycle assumption is conservative for
   every workload tried**, by a margin that is almost corner-independent:
   at the same netlist, SPEF and 1 MHz rate, the largest observed steady-state
   total is **0.751 to 0.759** of the uniform figure across all 15 corners
   (table below). At the digital-binding corner of the rollup
   (`ff_125C_3v60`, `max` interconnect) that is 260.09 uW observed against
   343.63 uW uniform.
2. **The workloads differ from each other by far less than either differs from
   the uniform model.** Steady-state conditioned streaming, raw streaming and a
   fully stalled consumer are within about 1 % of each other. Alarm-gated
   operation (conditioned path gated, raw tap still running) is about 11 %
   lower, and a **disabled block with a running clock still draws 0.629 of the
   uniform figure**: the clock tree and every flop's clock-pin internal energy
   are paid regardless of whether the block is doing anything. No claim is made
   that any of these five stimuli is a universal worst case.
3. **Start-up and reset are cheaper than steady state**, not dearer, for the
   streaming workloads: at the binding corner conditioned streaming runs
   reset 0.616, start-up 0.704, steady 0.754 of uniform, and raw streaming
   reset 0.616, start-up 0.705, steady 0.757. The conditioner and FIFOs are
   still gated or empty.
4. **Annotation is complete.** Every window of every workload of every corner
   binds all 5147 pins to VCD activity; no pin runs on a fallback activity, so
   nothing in the table is an unannotated number presented as measured.
5. **The budget verdict does not move.** See section 5.

## 1. Method

`sim/tb/trng-top-post-route/activity_workloads.py` declares five seeded
workloads over `trng_top`'s pins; `sim/tb/digital-sta-power/activity.py`
simulates the **as-built** post-route netlist (`layout/digital/trng_top.pnr.v`,
CTS buffers and resized cells included) with Icarus Verilog against the PDK
cell models (zero delay, `-gno-specify`) at a 1 us clock period, dumps a VCD of
the whole DUT hierarchy, and pins everything by hash.
`python3 sim/tb/digital-sta-power/run_sta.py --activity` then, per corner,
(a) re-runs the default flow's 1 MHz session (uniform activity) and (b) reads
the same SPEF in a second OpenSTA session and, per (workload, window), runs
`read_vcd -scope tb/dut -begin_time B -end_time E` followed by
`report_activity_annotation` and `report_power`. One record per corner, under
`sim/records/` with the `-digital-sta-activity-<nn>.md` slug.

**No family is named here, on purpose.** The rule, not a pointer, is what
holds: the newest *valid* record per corner is the one read, where valid means
the record pins the committed `layout/digital/trng_top.def` and
`layout/digital/trng_top.pnr.v` blobs. `--check` resolves that family itself
and fails if this document's figures no longer match it, so there is no
hand-maintained "current" annotation to go stale on the next re-capture — a
pointer that did go stale, for two re-captures, before issue #883. The dated
account of which re-run minted which family lives in
[`characterization-digital-sta-area-power.md`](characterization-digital-sta-area-power.md)
§0c/§0d and is not duplicated here.

An earlier family of this slug was minted before issue #456 priced the
top-edge legs of the six `digital`-facing nets into the interface load; it was
re-captured and re-run so that its uniform baseline again equals the default
flow's (`--check` compares them). Every record ever minted is unchanged — the
corpus is append-only evidence — and the superseded ones are simply not
selected.

| workload | what it is |
|---|---|
| `conditioned-streaming` | default conditioned output, consumer always ready |
| `raw-streaming` | `CTRL.OUT_MODE` = raw, consumer always ready |
| `backpressure` | conditioned, consumer stalled (`str_ready` never asserts) |
| `alarm-gated` | ring 1 stuck after start-up; DR-0016 latches `ht_alarm`; steady window opens after the latch |
| `disabled-clock-running` | `CTRL.EN` = 0, raw tap idle, clock running |

Windows, in cycles of the 1 us clock: `reset` is the first 8 (`rst_n` low);
`startup` runs to cycle 1048, which covers DR-0002's 1024-sample window plus
16 cycles for the registered handoffs; `steady` is the next 1024 cycles (for
`alarm-gated`, the 1024 cycles after the alarm has latched). Seeds: base 453,
per workload 453 to 457, recorded in every record. The raw bits are synthetic
and make **no entropy claim**.

Clock behaviour is explicit: the clock runs, 50 % duty, 1 MHz, in every window.
**A stopped clock is a different state (leakage only) and was not simulated.**
`disabled-clock-running` is the "disabled but clocked" case and is not a proxy
for it.

## 2. Validation, and why a bad trace cannot become a number

`activity.validate_trace` and `activity.validate_annotation` reject, with no
downgrade to a warning: an empty trace; a wrong or missing DUT scope; a trace
whose instance set differs from the netlist's (both directions); a clock that
does not toggle as declared in each window; a window with no value changes; a
trace shorter than its workload; an OpenSTA run that binds no (or under 99 % of)
pins to the VCD. A manifest is rejected if the netlist blob, a trace hash or a
regenerated stimulus hash no longer matches. Reported per trace: instances
matched, x/z event counts, same-timestamp repeated changes (zero in every
trace), clock toggles per
window.

Negative controls against the real data (`python3
sim/tb/digital-sta-power/activity_power.py negative-controls`), all rejected:

```
rejected  empty-waveform: empty trace: 19001 variables, 0 value changes
rejected  wrong-dut-scope: no DUT scope 'tb.dut' in the trace -- a wrong scope would annotate nothing
rejected  mismatched-netlist: trace does not describe this netlist: 1 netlist instances absent from the trace (e.g. ['clkbuf_0_clk']), 1 trace instances not in the netlist (e.g. ['not_in_this_netlist'])
rejected  wrong-scope-in-opensta: OpenSTA bound no VCD activity to any pin (vcd=0, unannotated=5371) -- wrong scope, wrong netlist or empty trace
```

One bring-up finding that shaped the capture: OpenSTA binds VCD activity to
**pins** by hierarchical path. A dump of the DUT's nets alone annotated 109 of
5371 pins (the top-level ports) and nothing else, which `validate_annotation`
rejects; dumping the cell instances' hierarchy annotates all 5371.

The `5371` in that finding, and the `unannotated=5371` in the transcript
above, are quoted verbatim from those earlier runs on the DEF of the day. They
are history, not a current count: the pin total for the netlist read today is
whatever the generated coverage table in section 3 reports, and the two are
not expected to agree.

## 3. Results

Generated from the records by `python3 sim/tools/activity_power_characterization.py
--markdown`; `--check` fails if this block is stale.

<!-- activity-tables:begin (generated by sim/tools/activity_power_characterization.py; do not edit) -->
### Same netlist, same rate: uniform vs observed, steady window, every corner

Digital total power in uW at 1 MHz (`report_power`), identical SPEF in both columns.

| corner | uniform 0.25 | alarm-gated | backpressure | conditioned-streaming | disabled-clock-running | raw-streaming | observed max / uniform |
|---|---:|---:|---:|---:|---:|---:|---:|
| ss_125C_3v00/rc-min | 211.35 | 143.32 | 159.16 | 159.41 | 133.23 | 160.09 | 0.757 |
| ss_125C_3v00/rc-nom | 213.74 | 144.58 | 160.62 | 160.88 | 134.35 | 161.58 | 0.756 |
| ss_125C_3v00/rc-max | 216.70 | 146.14 | 162.44 | 162.70 | 135.74 | 163.42 | 0.754 |
| ss_n40C_3v00/rc-min | 197.18 | 133.57 | 148.35 | 148.58 | 124.12 | 149.22 | 0.757 |
| ss_n40C_3v00/rc-nom | 199.47 | 134.74 | 149.72 | 149.96 | 125.15 | 150.62 | 0.755 |
| ss_n40C_3v00/rc-max | 202.29 | 136.19 | 151.41 | 151.66 | 126.43 | 152.35 | 0.753 |
| tt_025C_3v30/rc-min | 251.02 | 169.11 | 188.15 | 188.45 | 156.99 | 189.26 | 0.754 |
| tt_025C_3v30/rc-nom | 254.08 | 170.76 | 190.06 | 190.37 | 158.48 | 191.21 | 0.753 |
| tt_025C_3v30/rc-max | 257.84 | 172.81 | 192.42 | 192.74 | 160.31 | 193.61 | 0.751 |
| ff_125C_3v60/rc-min | 334.26 | 227.11 | 252.47 | 252.78 | 211.03 | 253.82 | 0.759 |
| ff_125C_3v60/rc-nom | 338.44 | 229.53 | 255.23 | 255.55 | 213.24 | 256.62 | 0.758 |
| ff_125C_3v60/rc-max | 343.63 | 232.53 | 258.65 | 258.98 | 215.99 | 260.09 | 0.757 |
| ff_n40C_3v60/rc-min | 305.28 | 205.53 | 228.69 | 229.06 | 190.84 | 230.05 | 0.754 |
| ff_n40C_3v60/rc-nom | 309.16 | 207.69 | 231.18 | 231.56 | 192.80 | 232.57 | 0.752 |
| ff_n40C_3v60/rc-max | 313.99 | 210.40 | 234.28 | 234.67 | 195.25 | 235.72 | 0.751 |

### Workload-specific maxima over the 15 corners (uW) and where they bind

| workload | window | max total | at corner | internal | switching | leakage | vs uniform at that corner |
|---|---|---:|---|---:|---:|---:|---:|
| alarm-gated | reset | 211.56 | ff_125C_3v60/rc-max | 156.99 | 47.10 | 7.471 | 0.616 |
| alarm-gated | startup | 240.42 | ff_125C_3v60/rc-max | 174.53 | 57.76 | 8.143 | 0.700 |
| alarm-gated | steady | 232.53 | ff_125C_3v60/rc-max | 169.90 | 54.51 | 8.124 | 0.677 |
| backpressure | reset | 211.36 | ff_125C_3v60/rc-max | 156.93 | 46.96 | 7.471 | 0.615 |
| backpressure | startup | 240.97 | ff_125C_3v60/rc-max | 174.91 | 57.95 | 8.111 | 0.701 |
| backpressure | steady | 258.65 | ff_125C_3v60/rc-max | 185.81 | 64.42 | 8.427 | 0.753 |
| conditioned-streaming | reset | 211.51 | ff_125C_3v60/rc-max | 156.98 | 47.06 | 7.471 | 0.616 |
| conditioned-streaming | startup | 241.74 | ff_125C_3v60/rc-max | 175.36 | 58.26 | 8.123 | 0.704 |
| conditioned-streaming | steady | 258.98 | ff_125C_3v60/rc-max | 186.02 | 64.62 | 8.343 | 0.754 |
| disabled-clock-running | reset | 209.84 | ff_125C_3v60/rc-max | 156.08 | 46.29 | 7.471 | 0.611 |
| disabled-clock-running | startup | 216.23 | ff_125C_3v60/rc-max | 160.11 | 48.30 | 7.822 | 0.629 |
| disabled-clock-running | steady | 215.99 | ff_125C_3v60/rc-max | 159.93 | 48.23 | 7.823 | 0.629 |
| raw-streaming | reset | 211.56 | ff_125C_3v60/rc-max | 156.85 | 47.24 | 7.471 | 0.616 |
| raw-streaming | startup | 242.38 | ff_125C_3v60/rc-max | 175.51 | 58.81 | 8.065 | 0.705 |
| raw-streaming | steady | 260.09 | ff_125C_3v60/rc-max | 186.44 | 65.31 | 8.345 | 0.757 |

### Term breakdown at the digital-binding corner of the ratified rollup (ff_125C_3v60/rc-max)

| workload / window | clock | sequential | combinational | internal | switching | leakage | total |
|---|---:|---:|---:|---:|---:|---:|---:|
| uniform | 80.30 | 172.82 | 90.50 | 236.97 | 98.60 | 8.060 | 343.63 |
| alarm-gated / reset | 80.30 | 123.16 | 8.09 | 156.99 | 47.10 | 7.471 | 211.56 |
| alarm-gated / startup | 80.30 | 136.02 | 24.10 | 174.53 | 57.76 | 8.143 | 240.42 |
| alarm-gated / steady | 80.30 | 133.61 | 18.61 | 169.90 | 54.51 | 8.124 | 232.53 |
| backpressure / reset | 80.30 | 123.15 | 7.90 | 156.93 | 46.96 | 7.471 | 211.36 |
| backpressure / startup | 80.30 | 136.17 | 24.50 | 174.91 | 57.95 | 8.111 | 240.97 |
| backpressure / steady | 80.30 | 145.43 | 32.92 | 185.81 | 64.42 | 8.427 | 258.65 |
| conditioned-streaming / reset | 80.30 | 123.16 | 8.04 | 156.98 | 47.06 | 7.471 | 211.51 |
| conditioned-streaming / startup | 80.30 | 136.50 | 24.94 | 175.36 | 58.26 | 8.123 | 241.74 |
| conditioned-streaming / steady | 80.30 | 145.45 | 33.23 | 186.02 | 64.62 | 8.343 | 258.98 |
| disabled-clock-running / reset | 80.30 | 123.10 | 6.43 | 156.08 | 46.29 | 7.471 | 209.84 |
| disabled-clock-running / startup | 80.30 | 125.36 | 10.57 | 160.11 | 48.30 | 7.822 | 216.23 |
| disabled-clock-running / steady | 80.30 | 125.41 | 10.27 | 159.93 | 48.23 | 7.823 | 215.99 |
| raw-streaming / reset | 80.30 | 123.16 | 8.10 | 156.85 | 47.24 | 7.471 | 211.56 |
| raw-streaming / startup | 80.30 | 136.23 | 25.85 | 175.51 | 58.81 | 8.065 | 242.38 |
| raw-streaming / steady | 80.30 | 145.41 | 34.38 | 186.44 | 65.31 | 8.345 | 260.09 |

### Annotation coverage

Pins in the design as OpenSTA sees them: [5147]. Largest unannotated count in any (corner, workload, window): 0. Every window is annotated from the VCD; no pin runs on a fallback activity in any record.

### Illustration only: whole-block active power if the digital term were the observed maximum

The ratified rollup (`python3 sim/tools/power_rollup.py`) is unchanged and still uses the uniform-activity digital term. Substituting, at the same digital-binding corner, the largest observed steady-window total of any declared workload for that term:

- ratified digital term (uniform, ff_125C_3v60/rc-max): 343.6 uW
- largest observed steady total at the same corner: 260.1 uW (0.757 of the ratified term)
- change to the whole-block active total at any analog corner: -83.5 uW
<!-- activity-tables:end -->

## 4. What the table does and does not say

- **Not a supply-current measurement, not silicon, not a worst case.** Five
  declared synthetic stimuli, simulated with zero delay. Glitching that real
  delays would add is not modelled, so the observed numbers are, if anything,
  optimistic for dynamic power. The uniform figure is a model assumption and
  its being higher here says only that this design under these stimuli toggles
  less than 0.25 transitions/net/cycle on average, not that the assumption is
  wrong for other stimuli.
- **Clock-network power is not workload-dependent in this analysis.** The
  clock group (80.30 uW at the binding corner) is identical in every row,
  because OpenSTA derives clock-network activity from the propagated clock, not
  from the VCD; the VCD's `clk` toggle count is checked against the window
  length instead. This is also why a disabled block with a running clock
  retains most of the power.
- **Leakage** is a separate column in every row and is state-dependent in the
  library (`when` conditions), so it moves by a few percent between workloads
  (7.471 to 8.427 uW at the binding corner). It is **not** the stopped-clock idle
  figure: that state was not simulated and its leakage depends on the flop
  contents it holds. The default flow's leakage column (8.060 uW at the same
  corner) is the nearest like-for-like number.
- **x/z handling.** FIFO memory flops have no reset port and hold x until
  written; the x events are counted per trace (about 0.2 % of events or fewer)
  and kept verbatim. How OpenSTA's reader treats a transition through x is that
  tool's behaviour and is not independently verified here.
- **Coverage.** 5147 of 5147 pins annotated from the VCD in every window;
  unannotated pins are counted per window in every record and, above 1 %,
  reject the corner.
- Interconnect, IR drop, I/O timing and extraction caveats are those of the
  default flow (`sim/tb/digital-sta-power/README.md`).

## 5. What changes in the budget, and what does not

Nothing is changed. `python3 sim/tools/power_rollup.py` still prices the digital
term at its ratified 343.6 uW (uniform activity, `ff_125C_3v60`/`max`) and
reports the worst active corner at 815.3 uW, 163.1 % of the < 500 uW row. The
illustration at the end of section 3 shows what a substitution would do: the
digital term would fall by 83.5 uW, taking that worst-corner total to about
731.8 uW, still above the row (about 146 %). The verdict (the active-power row is
not met) is therefore the same under either digital term, which is why this is
recorded as characterization. The 815.3 uW (and the 731.8 uW illustration) include the shipped
liveness samplers the ledger carries as a required term (#463): they are measured
at this corner (#810, `2026-11-09-sampler-core-liveness-active-01`), so neither
figure is a lower bound on that account. That is independent of the digital
choice and does not change the comparison, which is digital-only. Adopting an activity-derived term in the rollup
would change the published number, and under [DR-0023] that goes through a
decision record, not through this document. The idle-current row is untouched:
it is a leakage-only quantity and this campaign adds no stopped-clock state.

## 6. Reproduce, and what keeps it honest

```sh
python3 sim/tb/digital-sta-power/activity.py capture            # 5 traces + manifest (about 20 s)
python3 sim/tb/digital-sta-power/run_sta.py --activity          # 15 records (about 2.5 min)
python3 sim/tb/digital-sta-power/activity_power.py negative-controls
python3 sim/tools/activity_power_characterization.py --check    # no PDK, no simulator
```

`--check` is part of `npm run check:spec`. It fails if the 15-corner family
does not describe the committed DEF and `pnr.v`, if the records disagree about
trace identities, if a workload no longer generates the stimulus a record was
captured from, if any record's uniform baseline differs from the default flow's
`digital-sta-power` 1 MHz total at the same corner, if any window lost pins
to fallback, or if this document's generated block is stale.

Two of those failure modes are about this document's **prose**, and are newer
than the rest (issue #883). `--check` also fails:

- if any figure sections 0, 4 and 5 restate from the generated block — or the
  ratio bound restated once in
  [`characterization-digital-supply-ir-drop.md`](characterization-digital-supply-ir-drop.md)
  — no longer matches what the records generate, naming each figure. The
  expected text is built from the records, not written down in the tool, so a
  re-capture moves it and the narrative has to be re-read rather than quietly
  outdated. Figures are compared at the precision the sentence quotes: quoting
  fewer digits than the generator prints is fine, inventing one is not;
- if this document names a dated `YYYY-MM-DD-digital-sta-activity` family in
  prose instead of stating the selection rule. Section 1 carried such a
  pointer, annotated `(current)` while naming the oldest of three families,
  for two re-captures — and nothing failed, because `--check` compared only
  the text between the generated markers.

Traces
(16 to 22 MB each) are not committed; their sha256 and stimulus sha256 are in
every record and regenerate byte-identically (the VCD `$date` header is
normalised).
