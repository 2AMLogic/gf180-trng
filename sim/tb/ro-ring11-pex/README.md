# ro-ring11-pex — ring1 schematic vs. extracted, as a native `klt pex` report

Issue [#326](https://github.com/2AMLogic/gf180-trng/issues/326). The producer
behind T1 item 7's analog citation (`signoff/evidence/post-layout/`).

`klt pex` extracts `layout/rings/ro_ring11/ro_ring11.gds` (ring1, the
assembled, DRC-clean, LVS-matching eleven-stage ring) with parasitics, runs
`request.json` once against the schematic DUT and once against the extracted
netlist at every corner, and reports a per-corner, per-row delta. This is the
same physics as the routing-level re-run in
`sim/characterization-post-layout-extracted.md` §7 (issue #217): the ring's
own drawn devices plus its hand-routed inter-stage chain and rail straps.

| File | Role |
|---|---|
| `request.json` | the `klt sim` request: 27 corners (`{tt, ff, ss}` x `{2.97, 3.30, 3.63}` V x `{-40, 27, 125}` C, DR-0006's grid), `tran 10p 1300n`, three `.meas` rows |
| `tb_ro_ring11_pex.sp` | the circuit body: supply, enable tied to supply, one `.ic` kick, the DUT; its one `.include` is what `klt pex` re-points |
| `ro_ring11_schematic.spice` | generated schematic DUT: `design/ro_array_core.spice`'s ring at ring1 sizing, under the extraction's fourteen-port header |
| `build_dut.py` | generates the DUT, `--check`s it, and `--verify-netlist`s a netlist `klt pex` wrote; `--ring ring2` selects ring2's separate fixture |

## Cold start

```bash
pip install "klayout-tools" "klayout==0.30.10"   # DR-0026's producer build
python3 sim/tb/ro-ring11-pex/build_dut.py --check
python3 signoff/publish_item7_analog.py                 # runs klt pex, then publishes
python3 signoff/check.py --write
```

## Rows

| Row | `.meas` | Notes |
|---|---|---|
| `period_s` | 10th to 11th rising 50 % crossing of `ro` | one period, after startup; the ring is noiseless and deterministic here |
| `supply_current_avg_a` | `avg i(vsupply)` over 300–1300 ns | SPICE sign convention: negative is current out of the supply. The window is fixed in time, not in periods: at least ~40 periods at the slowest corner, so the truncation error is a few percent at most |
| `ro_swing_v` | `pp v(ro)` over 300–1300 ns | |

No row carries a `limits` block. A row's `pass` therefore means "measured on
both sides" (the ring oscillated and every crossing was found), not "met a
spec". None of these is a ratified spec row; the delta is the content.

## Why ring1 and not `combiner_sampler`

`klt pex` reuses the testbench's `xdut` line on both sides, so the schematic
DUT has to carry the extraction's port list. Ring1's extraction has fourteen
ports, eleven of them the ring nodes, and each can be positively identified
from the extracted netlist's own device geometry (`build_dut.py`). The rows
are ones the existing post-layout work already measures (ring period and
supply current), at the corners it uses. `combiner_sampler` needs a clocked
two-ring stimulus and a schematic DUT that exposes its internal buffer and
XOR nets as ports; that is not done here.

## What this does not cover

- **Ring2** (its own, separate, uncited fixture:
  [`../ro-ring11-ring2-pex/`](../ro-ring11-ring2-pex/README.md), #423), the
  buffers, the XOR combiner, the four samplers and every inter-region net.
  This fixture is ring1 only.
- **Bodies.** Since #705 the layout draws well and substrate taps, so every
  bulk in the extraction ties to a supply (`vddr`/`vss`) as the schematic
  side does: the envelope's `body_bias.status` is `"biased"`. The extraction
  no longer promotes a `vsubs` port; `vsubs` is only the netlist's `.GLOBAL`
  substrate reference, held at 0 V by the testbench. See signoff/README.md,
  "Item 7 analog". The October comparison used the earlier untapped
  extraction. Tying its 23 PMOS bodies to `vddr` in the netlist lengthened
  the period by 9.8–18.0% across all 27 corners.
  [Historical testbench](../ro-ring11-pex-welltied/) and
  [per-corner results](../../characterization-post-layout-extracted.md#9-2026-10-09-delta-ring1-with-the-pmos-wells-tied-issue-339).
- **The schematic's `cld`.** Each schematic stage output carries the
  schematic's 0.5 fF lumped wiring estimate; the extracted side has none and
  carries the drawn parasitics instead.
- **Noise, mismatch, load.** Deterministic transient, no device mismatch,
  `ro` unloaded (no `ro_buf`), so absolute periods differ from the
  array-level records in `sim/records/`.
- **The PDK switch file.** `design.ngspice`'s `.param` values are restated in
  the testbench body: `klt pex` allows one `.include`, and it is the one it
  swaps (klayout-tools#2871).
