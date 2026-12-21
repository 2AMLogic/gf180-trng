---
record: 2026-12-21-digital-power-by-block-activity-01
date: 2026-12-21T04:09:37Z
status: valid

level: gate (see spec/decision-records/DR-0021-gate-level-timing-and-power-records.md)

testbench:
  path: sim/tb/digital-power-by-block/run_by_block.py
  sha: 9af5b3fa3875a263ce00e5bd856cca79b7d3129b
netlist:
  path: layout/digital/trng_top.def
  sha: e09f4ec0fe0a85dab1f5ac827b171fba03ef8497
  note: >-
    The committed routed DEF re-timed at this corner; the activity comes from
    simulating the matching as-built gate-level netlist
    layout/digital/trng_top.pnr.v (sha 11909fde04b50bdfd0ed3aad16f66829ecea91c2).
repo_commit: e13329b92b1a0d7f8fed6379d7973a64db3d21a7-dirty

pdk: gf180mcuD @ f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7
pdk.models:
  - /home/ubuntu/.ciel/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu9t5v0/lib/gf180mcu_fd_sc_mcu9t5v0__ff_125C_3v60.lib (liberty corner ff_125C_3v60, sha256:b64f32b397097f2046e66ce7f9a4aaffc9a80c4c0bfd3c77385727268e81a016)
  - /home/ubuntu/.ciel/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu9t5v0/techlef/gf180mcu_fd_sc_mcu9t5v0__nom.tlef (tech LEF, nom deck, sha256:80bf186e7fcc2c4b1bae9b8ee0e67100acf4f643e71a58daadc3f354f0836508)
  - /home/ubuntu/.ciel/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu9t5v0/lef/gf180mcu_fd_sc_mcu9t5v0.lef (cell LEF, sha256:38afbef95529165e1d8999d5b5613c4aec9869df8c1ce6b5555e74586ba4c826)
  - /home/ubuntu/.ciel/gf180mcuD/libs.tech/librelane/rules.openrcx.gf180mcuD.max (OpenRCX interconnect corner max, sha256:0ee103cf2108f2fd945087551b6dd1eaf4ee55af60571de2983878c8a271515f)
  - <pdk>/libs.ref/gf180mcu_fd_sc_mcu9t5v0/verilog/gf180mcu_fd_sc_mcu9t5v0.v (gate-simulation cell model, sha256:7dc2d6578c3580b0716c6a883a1b33c6cc7172f29c74ac1b148b0b20f981fe16)
  - <pdk>/libs.ref/gf180mcu_fd_sc_mcu9t5v0/verilog/primitives.v (gate-simulation cell model, sha256:fc47cb4d4e50feb06847eba4bb1d67bec09a648fe2ab7aeab30248cb75d3609c)

tool:
  ngspice: "n/a (gate-level record -- power comes from OpenSTA inside OpenROAD)"
  openroad: "26Q3-1510-g6cb3f2b704"
  simulator: "Icarus Verilog version 13.0 (stable) (v13_0) -g2012 -gno-specify (zero delay; specify blocks ignored)"

corner:
  process: ff
  voltage: 3.60 V
  temperature: 125
  liberty: gf180mcu_fd_sc_mcu9t5v0__ff_125C_3v60
  interconnect: max (OpenRCX rule deck)
  liberty_operating_conditions: nom_process 1, nom_temperature 125, nom_voltage 3.6

analysis:
  type: power (OpenSTA report_power -instances over the committed routed DEF, OpenRCX parasitics as SPEF, switching activity read from a gate-level VCD), against a uniform-activity session at the same clock
  clock: 1mhz 1000 ns, propagated; 2khz 500000 ns, propagated
  uniform_baseline: 0.25 transitions/net/cycle, duty 0.5 (set_power_activity -global; as digital-power-by-block)
  activity_scope: tb/dut (read_vcd -scope)
  activity_window: steady
seeds: base 453; workload conditioned-streaming 453

activity:
  note: >-
    Zero-delay gate simulation of the as-built post-route netlist; one declared
    synthetic workload, not a worst case. The raw bits make no entropy claim.
    Not a silicon current measurement.
  workload: conditioned-streaming
  window: steady (cycles [1048, 2072])
  testbench_sha: 3625a86ad31f107ce0bcf2795f1a1ea04e5aef7c
  workloads_module_sha: 8e72ab3c3fed2c91d225a21330821ef9fb2e43bb
  traces:
    - rate: 1mhz
      clock_period_ns: 1000
      vcd_sha256: 5de363856fc2708733f6dbe0b44edef1a090a2ab9fd883e8c46427f1f5370261
      vcd_bytes: 19156262
      stimulus_sha256: 3f94423435f333ad70adb1de7018f8cf88c455e242804222ef2df6acf29cc13e
      cycles: 2072
      instances_matched: 1425/1425
      xz_events: 4809
    - rate: 2khz
      clock_period_ns: 500000
      vcd_sha256: ac342c3570e6fc2abf4e3049ba03662ecf76367d0d8822813d5543439f36a1d4
      vcd_bytes: 19166472
      stimulus_sha256: 3f94423435f333ad70adb1de7018f8cf88c455e242804222ef2df6acf29cc13e
      cycles: 2072
      instances_matched: 1425/1425
      xz_events: 4809

raw:
  path: sim/records/raw/2026-12-21-digital-power-by-block-activity-01/
  files:
    - 1mhz-uniform.tcl  sha256:a41ee437e2b9df4ac685d2006628ea1a6e77a0a92d824dcdf08f5ab036a29f48
    - 1mhz-uniform.log  sha256:569e89e818a601f9e79ddf133e35bb4784be0d67c3bddb91866237eb2a83f6b9
    - 1mhz-activity.tcl  sha256:1b342e8e05e849f03e4a53cbdfe4a15189c064ab6ef817d157d815753867158b
    - 1mhz-activity.log  sha256:3e138c0089745c4de62fadb1243cee01a05fb3c40e53eecda33f52fa6bfd083e
    - 1mhz-manifest.json  sha256:f520bee0015804ce5a6b82980db2bfb805af54dcfbd521b08deeac62c3266102
    - 2khz-uniform.tcl  sha256:3374caa672875b96de69567e89014eaa42958cbd1d9b134565d1f585a00fa77d
    - 2khz-uniform.log  sha256:aa33bd8e6d3379aaf507e24a32da1b8175271502037af55fa62738eddad590f3
    - 2khz-activity.tcl  sha256:c4aa693a4b379b047fdca71bbb7c40f9dad94989f33317124b43cfc9ff6c7de2
    - 2khz-activity.log  sha256:6c238d3e85a23120df7ac06b0322c0ce6948bf9dc54ada88aac9989c98d0a9d4
    - 2khz-manifest.json  sha256:78fc2f52a6306af939e8527c55e4c7f3d6482e813fd65863ba263340d7db36c1
wall_time: 9.1s
---

## Result

Per-sub-block power of the routed digital section, OpenSTA `report_power
-instances` summed by `group_of` (the grouping of `digital-power-by-block-01`),
with switching activity read from a gate-level VCD (conditioned-streaming,
`steady` window) and, for the baseline column, the declared uniform
activity at the same clock. Every instance is in exactly one group; each group
set sums to `report_power`'s own total (gap in the bullets, limit
0.1%).

### 1mhz (clock period 1000 ns)

| sub-block | uniform uW | VCD-derived uW | VCD - uniform uW | VCD / uniform |
|---|---:|---:|---:|---:|
| u_conditioner | 59.307 | 51.738 | -7.569 | 0.872 |
| u_health_test | 41.949 | 28.383 | -13.566 | 0.677 |
| u_interface | 139.378 | 80.914 | -58.463 | 0.581 |
| u_ring_liveness | 18.239 | 17.481 | -0.758 | 0.958 |
| clock_tree | 77.625 | 77.625 | 0.000 | 1.000 |
| top_level_other | 7.131 | 2.844 | -4.288 | 0.399 |
| **whole section** | 343.628 | 258.984 | -84.644 | 0.754 |

### 2khz (clock period 500000 ns)

| sub-block | uniform uW | VCD-derived uW | VCD - uniform uW | VCD / uniform |
|---|---:|---:|---:|---:|
| u_conditioner | 1.090 | 1.187 | 0.096 | 1.088 |
| u_health_test | 0.824 | 0.873 | 0.050 | 1.061 |
| u_interface | 3.199 | 3.107 | -0.092 | 0.971 |
| u_ring_liveness | 0.359 | 0.388 | 0.029 | 1.081 |
| clock_tree | 0.445 | 0.445 | 0.000 | 1.000 |
| top_level_other | 2.814 | 2.844 | 0.029 | 1.010 |
| **whole section** | 8.731 | 8.844 | 0.113 | 1.013 |

- `1mhz_period_ns`: 1.000000e+03
- `1mhz_uniform_total_w`: 3.436284e-04
- `1mhz_vcd_total_w`: 2.589845e-04
- `1mhz_vcd_over_uniform`: 7.536761e-01
- `1mhz_uniform_internal_w`: 2.369692e-04
- `1mhz_vcd_internal_w`: 1.860196e-04
- `1mhz_uniform_switching_w`: 9.859880e-05
- `1mhz_vcd_switching_w`: 6.462207e-05
- `1mhz_uniform_leakage_w`: 8.060364e-06
- `1mhz_vcd_leakage_w`: 8.342813e-06
- `1mhz_vcd_instance_sum_gap`: 2.539913e-07
- `1mhz_uniform_instance_sum_gap`: 1.106835e-07
- `1mhz_annotated_pins`: 5.147000e+03
- `1mhz_unannotated_pins`: 0.000000e+00
- `1mhz_annotated_fraction`: 1.000000e+00
- `1mhz_conditioner_uniform_w`: 5.930684e-05
- `1mhz_conditioner_vcd_w`: 5.173751e-05
- `1mhz_conditioner_ratio`: 8.723699e-01
- `1mhz_conditioner_vcd_leakage_w`: 1.085255e-06
- `1mhz_health_test_uniform_w`: 4.194896e-05
- `1mhz_health_test_vcd_w`: 2.838328e-05
- `1mhz_health_test_ratio`: 6.766146e-01
- `1mhz_health_test_vcd_leakage_w`: 8.182894e-07
- `1mhz_interface_uniform_w`: 1.393776e-04
- `1mhz_interface_vcd_w`: 8.091429e-05
- `1mhz_interface_ratio`: 5.805400e-01
- `1mhz_interface_vcd_leakage_w`: 2.951492e-06
- `1mhz_ring_liveness_uniform_w`: 1.823895e-05
- `1mhz_ring_liveness_vcd_w`: 1.748116e-05
- `1mhz_ring_liveness_ratio`: 9.584520e-01
- `1mhz_ring_liveness_vcd_leakage_w`: 3.534724e-07
- `1mhz_clock_tree_uniform_w`: 7.762469e-05
- `1mhz_clock_tree_vcd_w`: 7.762469e-05
- `1mhz_clock_tree_ratio`: 1.000000e+00
- `1mhz_clock_tree_vcd_leakage_w`: 2.907535e-07
- `1mhz_top_level_other_uniform_w`: 7.131291e-06
- `1mhz_top_level_other_vcd_w`: 2.843513e-06
- `1mhz_top_level_other_ratio`: 3.987374e-01
- `1mhz_top_level_other_vcd_leakage_w`: 2.843513e-06
- `2khz_period_ns`: 5.000000e+05
- `2khz_uniform_total_w`: 8.731500e-06
- `2khz_vcd_total_w`: 8.844097e-06
- `2khz_vcd_over_uniform`: 1.012895e+00
- `2khz_uniform_internal_w`: 4.739385e-07
- `2khz_vcd_internal_w`: 3.720390e-07
- `2khz_uniform_switching_w`: 1.971977e-07
- `2khz_vcd_switching_w`: 1.292441e-07
- `2khz_uniform_leakage_w`: 8.060364e-06
- `2khz_vcd_leakage_w`: 8.342813e-06
- `2khz_vcd_instance_sum_gap`: 4.319288e-06
- `2khz_uniform_instance_sum_gap`: 1.973888e-06
- `2khz_annotated_pins`: 5.147000e+03
- `2khz_unannotated_pins`: 0.000000e+00
- `2khz_annotated_fraction`: 1.000000e+00
- `2khz_conditioner_uniform_w`: 1.090152e-06
- `2khz_conditioner_vcd_w`: 1.186560e-06
- `2khz_conditioner_ratio`: 1.088435e+00
- `2khz_conditioner_vcd_leakage_w`: 1.085255e-06
- `2khz_health_test_uniform_w`: 8.235227e-07
- `2khz_health_test_vcd_w`: 8.734194e-07
- `2khz_health_test_ratio`: 1.060589e+00
- `2khz_health_test_vcd_leakage_w`: 8.182894e-07
- `2khz_interface_uniform_w`: 3.199219e-06
- `2khz_interface_vcd_w`: 3.107418e-06
- `2khz_interface_ratio`: 9.713052e-01
- `2khz_interface_vcd_leakage_w`: 2.951492e-06
- `2khz_ring_liveness_uniform_w`: 3.587133e-07
- `2khz_ring_liveness_vcd_w`: 3.877278e-07
- `2khz_ring_liveness_ratio`: 1.080885e+00
- `2khz_ring_liveness_vcd_leakage_w`: 3.534724e-07
- `2khz_clock_tree_uniform_w`: 4.454214e-07
- `2khz_clock_tree_vcd_w`: 4.454214e-07
- `2khz_clock_tree_ratio`: 1.000000e+00
- `2khz_clock_tree_vcd_leakage_w`: 2.907535e-07
- `2khz_top_level_other_uniform_w`: 2.814489e-06
- `2khz_top_level_other_vcd_w`: 2.843513e-06
- `2khz_top_level_other_ratio`: 1.010312e+00
- `2khz_top_level_other_vcd_leakage_w`: 2.843513e-06

Numbers only. Liberty-power figures at the stated activity (DR-0021 section 3),
not measured supply currents.

## Reconciliation with the uniform records

The 1 MHz uniform column is this tool's own uniform session and equals the
whole-section figure of `digital-power-by-block-01` (339.4 uW) because both use
the same DEF, SPEF extraction, activity and clock. It differs from the 348.2 uW
quoted in `sim/characterization-digital-activity-power.md` because that figure
comes from the 2026-10-10 `digital-sta-activity` records, taken on an earlier
routed DEF (blob `8f13adca...`); the 2026-10-29 records on the current DEF
(blob `87b3dedc...`) give 339.35 uW at this corner, and the whole-section
VCD figure for this workload there (253.55 uW, `conditioned_streaming` steady
window) agrees with the 1 MHz VCD column above to about 0.002 % (the residual
is not traced).

## Leakage versus switching at each rate

OpenSTA reads toggles per second of *trace* time, so each rate has its own VCD
(simulated at that rate's clock period) rather than a rescale of the other.
Leakage does not depend on the clock: it is the same state-weighted liberty
leakage at either rate (it varies a little with the logic states the trace
visits, see `*_vcd_leakage_w` against `*_uniform_leakage_w`). Internal and
switching power fall with the toggle rate, so at 2 kHz the section is
leakage-dominated; the VCD/uniform ratio there is therefore close to 1 and says
little about activity.

## How to reproduce

```sh
python3 sim/tb/digital-sta-power/activity.py capture --workload conditioned-streaming \
    --out layout/.work/digital-power-by-block-activity/1mhz
python3 sim/tb/digital-sta-power/activity.py capture --workload conditioned-streaming \
    --period-ns 500000 --out layout/.work/digital-power-by-block-activity/2khz
python3 sim/tb/digital-power-by-block/run_by_block.py --liberty ff_125C_3v60 --rc max --activity
```

## Caveats

- Single corner (ff_125C_3v60 / OpenRCX max); says nothing about any other corner.
- One declared stimulus (conditioned-streaming); not a worst case and no entropy claim.
  The `steady` window is the post-start-up cycles of the workload
  (`windows_cycles` in the manifest); reset and start-up are not in the figures.
- Zero-delay simulation: glitching beyond same-timestamp delta activity is not
  modelled; x/z events are counted in the front matter.
- Unannotated pins run on OpenSTA's fallback activity and are counted above; a
  trace binding under 99% of pins is rejected.
- Hierarchy attribution is by instance-name prefix, as in `digital-power-by-block`.

---

Written by `sim/tb/digital-power-by-block/run_by_block.py --activity`. Append-only: never edit or
delete this file -- a re-run or correction mints a new record and points back here
