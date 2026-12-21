---
record: 2026-12-21-digital-sta-activity-07
date: 2026-12-21T03:53:05Z
status: valid

level: gate (see spec/decision-records/DR-0021-gate-level-timing-and-power-records.md)

testbench:
  path: sim/tb/digital-sta-power/activity_power.py
  sha: a7c39ff3f85e5e78295dee3da7cae7e8671a1982
netlist:
  path: layout/digital/trng_top.def
  sha: e09f4ec0fe0a85dab1f5ac827b171fba03ef8497
  note: >-
    The committed routed DEF re-timed at this corner; the observed
    activity comes from simulating the matching as-built gate-level
    netlist layout/digital/trng_top.pnr.v (sha 11909fde04b50bdfd0ed3aad16f66829ecea91c2).
repo_commit: a1445df99588c7a89a32c2904454bd0c1f7147ae-dirty

pdk: gf180mcuD @ f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7
pdk.models:
  - gf180mcu_fd_sc_mcu9t5v0__tt_025C_3v30.lib (liberty corner tt_025C_3v30, sha256:1157d0aa147dba75a214708197d7a046f970175d723cdec108025f6f06727c12)
  - gf180mcu_fd_sc_mcu9t5v0__nom.tlef (tech LEF, nom deck, sha256:80bf186e7fcc2c4b1bae9b8ee0e67100acf4f643e71a58daadc3f354f0836508)
  - gf180mcu_fd_sc_mcu9t5v0.lef (cell LEF, sha256:38afbef95529165e1d8999d5b5613c4aec9869df8c1ce6b5555e74586ba4c826)
  - rules.openrcx.gf180mcuD.min (OpenRCX interconnect corner min, sha256:5cf275c985ffd49096407d22891910fea34aff5a915db8a5b9a7c1e04b737e00)
  - <pdk>/libs.ref/gf180mcu_fd_sc_mcu9t5v0/verilog/gf180mcu_fd_sc_mcu9t5v0.v (gate-simulation cell model, sha256:7dc2d6578c3580b0716c6a883a1b33c6cc7172f29c74ac1b148b0b20f981fe16)
  - <pdk>/libs.ref/gf180mcu_fd_sc_mcu9t5v0/verilog/primitives.v (gate-simulation cell model, sha256:fc47cb4d4e50feb06847eba4bb1d67bec09a648fe2ab7aeab30248cb75d3609c)

tool:
  ngspice: "n/a (gate-level record)"
  openroad: "26Q3-1510-g6cb3f2b704"
  simulator: "Icarus Verilog version 13.0 (stable) (v13_0) -g2012 -gno-specify (zero delay; specify blocks ignored)"

corner:
  process: tt
  voltage: 3.30 V (nominal 3.3 V)
  temperature: 25
  liberty: gf180mcu_fd_sc_mcu9t5v0__tt_025C_3v30
  interconnect: min (OpenRCX rule deck)
  liberty_operating_conditions: nom_process 1, nom_temperature 25, nom_voltage 3.3 (read from the deck)

analysis:
  type: sta+power with per-pin switching activity annotated from a post-route gate-level simulation (OpenSTA read_vcd), against a like-for-like uniform baseline
  tstop: n/a (static power analysis over recorded activity)
  tstep: n/a
  tmax: n/a
  noise_params: n/a
  runs: 2 (uniform-baseline session + observed-activity session over 5 workloads x 3 capture windows)
  clock: clk, 1000 ns (1 MHz) -- DR-0003's ratified raw rate; traces simulated at the same period so no rate scaling is applied
  clock_model: propagated (CTS tree in the DEF); clock running in every window
  uniform_baseline: 0.25 transitions/net/cycle, duty 0.5 (set_power_activity -global), same session shape as the default flow's 1 MHz point
  activity_scope: tb/dut (read_vcd -scope)
seeds: base 453; per-workload alarm-gated 456, backpressure 455, conditioned-streaming 453, disabled-clock-running 457, raw-streaming 454

parasitics:
  spef_sha256: b7c3b824b89f0927dd2a616cb9fa928717e5db5a1dada1e9619f718929440a05
  spef_bytes: 1699488
  note: >-
    Both sessions read this one SPEF; it is regenerated, not committed.

activity:
  note: >-
    Zero-delay gate simulation of the as-built post-route netlist
    (iverilog -gno-specify); synthetic stimulus with declared seeds -- the
    raw bits make no entropy claim. Not a silicon current measurement and
    not a worst case.
  simulator_x_z: x/z values are kept verbatim in the VCD and counted in `validation.xz_events`/`xz_vars` (FIFO memory flops without a reset port hold x until written); how OpenSTA's VCD reader treats a transition through x/z is that tool's behaviour and is not independently verified here
  clock_activity: clk is simulated at the stated period, 50 % duty, and its toggle count is checked against the window length; OpenSTA derives clock-network activity from the propagated clock
  testbench_sha: 3625a86ad31f107ce0bcf2795f1a1ea04e5aef7c
  workloads_module_sha: 8e72ab3c3fed2c91d225a21330821ef9fb2e43bb
  traces:
    - workload: alarm-gated
      vcd_sha256: 58aa107e81a1efff486b3c0455226f72c8713b2761e22c201fd4b77f07f6e16e
      vcd_bytes: 17683109
      stimulus_sha256: 8a293fe403af802995b4389bcb70b24d39896f62106bb0546573f661b33ad76f
      cycles: 2169
      windows_cycles: {"reset": [0, 8], "startup": [8, 1048], "steady": [1145, 2169]}
      instances_matched: 1425/1425
      xz_events: 4931
      same_timestamp_extra_changes: 0
    - workload: backpressure
      vcd_sha256: 81314d3b4ea3e5c71c3bf7304d63e54571bb70199869d05a7dd6086e63a0e2ba
      vcd_bytes: 19110032
      stimulus_sha256: 5ba36ddddb2b14957eb3d643f1eb68dae1749e72a1dab195b060d82b51234276
      cycles: 2072
      windows_cycles: {"reset": [0, 8], "startup": [8, 1048], "steady": [1048, 2072]}
      instances_matched: 1425/1425
      xz_events: 5074
      same_timestamp_extra_changes: 0
    - workload: conditioned-streaming
      vcd_sha256: 5de363856fc2708733f6dbe0b44edef1a090a2ab9fd883e8c46427f1f5370261
      vcd_bytes: 19156262
      stimulus_sha256: 3f94423435f333ad70adb1de7018f8cf88c455e242804222ef2df6acf29cc13e
      cycles: 2072
      windows_cycles: {"reset": [0, 8], "startup": [8, 1048], "steady": [1048, 2072]}
      instances_matched: 1425/1425
      xz_events: 4809
      same_timestamp_extra_changes: 0
    - workload: disabled-clock-running
      vcd_sha256: 86c38fbabc6f4847c73cb8c4a597bcf7d3831f8b2f2d6e3afd74bf7798b8378a
      vcd_bytes: 13469969
      stimulus_sha256: 75fcbcde1260c88b1d185a0f21a23c138292d86e1e94ed71855d367eba330f13
      cycles: 2072
      windows_cycles: {"reset": [0, 8], "startup": [8, 1048], "steady": [1048, 2072]}
      instances_matched: 1425/1425
      xz_events: 2222
      same_timestamp_extra_changes: 0
    - workload: raw-streaming
      vcd_sha256: d16571140f16ebb57b1681a8792dac0bca0b13114aef78ae56f1a5235304c72f
      vcd_bytes: 19305611
      stimulus_sha256: d864523e1f3610d64b87a2cbaab8fd4eaf3a169b139b9ffc04c2da2aec1d94ab
      cycles: 2072
      windows_cycles: {"reset": [0, 8], "startup": [8, 1048], "steady": [1048, 2072]}
      instances_matched: 1425/1425
      xz_events: 5153
      same_timestamp_extra_changes: 0

raw:
  path: sim/records/raw/2026-12-21-digital-sta-activity-07/
  files:
    - uniform.tcl  sha256:e8b076bf2f1e9b4d18246a6769430b9cb9aead8b9bdc15de983cfa3dcc56dbc7
    - uniform.log  sha256:c110587a059f917733e4db783fa28276390b5d4b5406c0b6b15a4835ffd65e87
    - observed.tcl  sha256:1b206aa44b8916cfb743c7237141f75c2696402b7f9ed9640b9879febb3be4fe
    - observed.log  sha256:79f53d6581568a3432c1dd74d5ce138620f3926680abf4b8e3d2f5a9db985731
    - activity-manifest.json  sha256:690c287c53b91cea4abc4781d538af33b825b584375851a49754b5fe95812dea
wall_time: 9.0s
---

## Result

Power in the table is OpenSTA's `report_power` total for the named capture
window, at the 1 MHz clock, over this corner's SPEF. Internal, switching and
leakage are kept as separate columns; the same terms are the bullets below.

| workload | window | cycles | internal uW | switching uW | leakage uW | total uW | vs uniform | annotated / unannotated pins |
|---|---|---:|---:|---:|---:|---:|---:|---|
| uniform (0.25 tr/net/cycle) | -- | -- |    174.36 |     76.43 |      0.23 |    251.02 | 1.000 | n/a (global) |
| alarm-gated | reset | 8 |    117.14 |     36.67 |      0.22 |    154.04 | 0.614 | 5147 / 0 |
| alarm-gated | startup | 1040 |    129.67 |     45.04 |      0.23 |    174.94 | 0.697 | 5147 / 0 |
| alarm-gated | steady | 1024 |    126.40 |     42.48 |      0.23 |    169.11 | 0.674 | 5147 / 0 |
| backpressure | reset | 8 |    117.09 |     36.57 |      0.22 |    153.88 | 0.613 | 5147 / 0 |
| backpressure | startup | 1040 |    129.95 |     45.19 |      0.23 |    175.37 | 0.699 | 5147 / 0 |
| backpressure | steady | 1024 |    137.68 |     50.23 |      0.23 |    188.15 | 0.750 | 5147 / 0 |
| conditioned-streaming | reset | 8 |    117.13 |     36.65 |      0.22 |    154.00 | 0.613 | 5147 / 0 |
| conditioned-streaming | startup | 1040 |    130.27 |     45.43 |      0.23 |    175.92 | 0.701 | 5147 / 0 |
| conditioned-streaming | steady | 1024 |    137.83 |     50.39 |      0.23 |    188.45 | 0.751 | 5147 / 0 |
| disabled-clock-running | reset | 8 |    116.51 |     36.05 |      0.22 |    152.79 | 0.609 | 5147 / 0 |
| disabled-clock-running | startup | 1040 |    119.29 |     37.65 |      0.22 |    157.17 | 0.626 | 5147 / 0 |
| disabled-clock-running | steady | 1024 |    119.17 |     37.60 |      0.22 |    156.99 | 0.625 | 5147 / 0 |
| raw-streaming | reset | 8 |    117.04 |     36.79 |      0.22 |    154.05 | 0.614 | 5147 / 0 |
| raw-streaming | startup | 1040 |    130.36 |     45.84 |      0.23 |    176.43 | 0.703 | 5147 / 0 |
| raw-streaming | steady | 1024 |    138.12 |     50.91 |      0.23 |    189.26 | 0.754 | 5147 / 0 |

- `uniform_total_w`: 2.510213e-04
- `uniform_internal_w`: 1.743620e-04
- `uniform_switching_w`: 7.642733e-05
- `uniform_leakage_w`: 2.320065e-07
- `uniform_clock_w`: 5.603005e-05
- `uniform_sequential_w`: 1.311800e-04
- `uniform_combinational_w`: 6.381127e-05
- `uniform_total_a`: 7.606706e-05
- `obs_alarm_gated_reset_total_w`: 1.540386e-04
- `obs_alarm_gated_reset_internal_w`: 1.171435e-04
- `obs_alarm_gated_reset_switching_w`: 3.667439e-05
- `obs_alarm_gated_reset_leakage_w`: 2.207167e-07
- `obs_alarm_gated_reset_clock_w`: 5.603005e-05
- `obs_alarm_gated_reset_sequential_w`: 9.398831e-05
- `obs_alarm_gated_reset_combinational_w`: 4.020287e-06
- `obs_alarm_gated_reset_total_a`: 4.667836e-05
- `obs_alarm_gated_reset_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_reset_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_startup_total_w`: 1.749380e-04
- `obs_alarm_gated_startup_internal_w`: 1.296738e-04
- `obs_alarm_gated_startup_switching_w`: 4.503547e-05
- `obs_alarm_gated_startup_leakage_w`: 2.287447e-07
- `obs_alarm_gated_startup_clock_w`: 5.603005e-05
- `obs_alarm_gated_startup_sequential_w`: 1.034603e-04
- `obs_alarm_gated_startup_combinational_w`: 1.544769e-05
- `obs_alarm_gated_startup_total_a`: 5.301152e-05
- `obs_alarm_gated_startup_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_startup_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_steady_total_w`: 1.691105e-04
- `obs_alarm_gated_steady_internal_w`: 1.263984e-04
- `obs_alarm_gated_steady_switching_w`: 4.248364e-05
- `obs_alarm_gated_steady_leakage_w`: 2.283718e-07
- `obs_alarm_gated_steady_clock_w`: 5.603005e-05
- `obs_alarm_gated_steady_sequential_w`: 1.016422e-04
- `obs_alarm_gated_steady_combinational_w`: 1.143823e-05
- `obs_alarm_gated_steady_total_a`: 5.124561e-05
- `obs_alarm_gated_steady_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_steady_unannotated_pins`: 0.000000e+00
- `obs_backpressure_reset_total_w`: 1.538840e-04
- `obs_backpressure_reset_internal_w`: 1.170942e-04
- `obs_backpressure_reset_switching_w`: 3.656907e-05
- `obs_backpressure_reset_leakage_w`: 2.207167e-07
- `obs_backpressure_reset_clock_w`: 5.603005e-05
- `obs_backpressure_reset_sequential_w`: 9.397964e-05
- `obs_backpressure_reset_combinational_w`: 3.874274e-06
- `obs_backpressure_reset_total_a`: 4.663152e-05
- `obs_backpressure_reset_annotated_pins`: 5.147000e+03
- `obs_backpressure_reset_unannotated_pins`: 0.000000e+00
- `obs_backpressure_startup_total_w`: 1.753684e-04
- `obs_backpressure_startup_internal_w`: 1.299507e-04
- `obs_backpressure_startup_switching_w`: 4.518868e-05
- `obs_backpressure_startup_leakage_w`: 2.290420e-07
- `obs_backpressure_startup_clock_w`: 5.603005e-05
- `obs_backpressure_startup_sequential_w`: 1.035698e-04
- `obs_backpressure_startup_combinational_w`: 1.576862e-05
- `obs_backpressure_startup_total_a`: 5.314194e-05
- `obs_backpressure_startup_annotated_pins`: 5.147000e+03
- `obs_backpressure_startup_unannotated_pins`: 0.000000e+00
- `obs_backpressure_steady_total_w`: 1.881465e-04
- `obs_backpressure_steady_internal_w`: 1.376818e-04
- `obs_backpressure_steady_switching_w`: 5.023116e-05
- `obs_backpressure_steady_leakage_w`: 2.335379e-07
- `obs_backpressure_steady_clock_w`: 5.603005e-05
- `obs_backpressure_steady_sequential_w`: 1.103879e-04
- `obs_backpressure_steady_combinational_w`: 2.172832e-05
- `obs_backpressure_steady_total_a`: 5.701409e-05
- `obs_backpressure_steady_annotated_pins`: 5.147000e+03
- `obs_backpressure_steady_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_reset_total_w`: 1.539989e-04
- `obs_conditioned_streaming_reset_internal_w`: 1.171321e-04
- `obs_conditioned_streaming_reset_switching_w`: 3.664604e-05
- `obs_conditioned_streaming_reset_leakage_w`: 2.207167e-07
- `obs_conditioned_streaming_reset_clock_w`: 5.603005e-05
- `obs_conditioned_streaming_reset_sequential_w`: 9.398830e-05
- `obs_conditioned_streaming_reset_combinational_w`: 3.980572e-06
- `obs_conditioned_streaming_reset_total_a`: 4.666633e-05
- `obs_conditioned_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_startup_total_w`: 1.759233e-04
- `obs_conditioned_streaming_startup_internal_w`: 1.302668e-04
- `obs_conditioned_streaming_startup_switching_w`: 4.542815e-05
- `obs_conditioned_streaming_startup_leakage_w`: 2.283741e-07
- `obs_conditioned_streaming_startup_clock_w`: 5.603005e-05
- `obs_conditioned_streaming_startup_sequential_w`: 1.038268e-04
- `obs_conditioned_streaming_startup_combinational_w`: 1.606642e-05
- `obs_conditioned_streaming_startup_total_a`: 5.331009e-05
- `obs_conditioned_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_steady_total_w`: 1.884468e-04
- `obs_conditioned_streaming_steady_internal_w`: 1.378265e-04
- `obs_conditioned_streaming_steady_switching_w`: 5.038800e-05
- `obs_conditioned_streaming_steady_leakage_w`: 2.323387e-07
- `obs_conditioned_streaming_steady_clock_w`: 5.603005e-05
- `obs_conditioned_streaming_steady_sequential_w`: 1.104137e-04
- `obs_conditioned_streaming_steady_combinational_w`: 2.200316e-05
- `obs_conditioned_streaming_steady_total_a`: 5.710509e-05
- `obs_conditioned_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_steady_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_reset_total_w`: 1.527854e-04
- `obs_disabled_clock_running_reset_internal_w`: 1.165149e-04
- `obs_disabled_clock_running_reset_switching_w`: 3.604983e-05
- `obs_disabled_clock_running_reset_leakage_w`: 2.207167e-07
- `obs_disabled_clock_running_reset_clock_w`: 5.603005e-05
- `obs_disabled_clock_running_reset_sequential_w`: 9.394348e-05
- `obs_disabled_clock_running_reset_combinational_w`: 2.811930e-06
- `obs_disabled_clock_running_reset_total_a`: 4.629861e-05
- `obs_disabled_clock_running_reset_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_reset_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_startup_total_w`: 1.571674e-04
- `obs_disabled_clock_running_startup_internal_w`: 1.192903e-04
- `obs_disabled_clock_running_startup_switching_w`: 3.765304e-05
- `obs_disabled_clock_running_startup_leakage_w`: 2.240820e-07
- `obs_disabled_clock_running_startup_clock_w`: 5.603005e-05
- `obs_disabled_clock_running_startup_sequential_w`: 9.543722e-05
- `obs_disabled_clock_running_startup_combinational_w`: 5.700115e-06
- `obs_disabled_clock_running_startup_total_a`: 4.762648e-05
- `obs_disabled_clock_running_startup_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_startup_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_steady_total_w`: 1.569918e-04
- `obs_disabled_clock_running_steady_internal_w`: 1.191668e-04
- `obs_disabled_clock_running_steady_switching_w`: 3.760096e-05
- `obs_disabled_clock_running_steady_leakage_w`: 2.240825e-07
- `obs_disabled_clock_running_steady_clock_w`: 5.603005e-05
- `obs_disabled_clock_running_steady_sequential_w`: 9.548283e-05
- `obs_disabled_clock_running_steady_combinational_w`: 5.478928e-06
- `obs_disabled_clock_running_steady_total_a`: 4.757327e-05
- `obs_disabled_clock_running_steady_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_steady_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_reset_total_w`: 1.540530e-04
- `obs_raw_streaming_reset_internal_w`: 1.170427e-04
- `obs_raw_streaming_reset_switching_w`: 3.678958e-05
- `obs_raw_streaming_reset_leakage_w`: 2.207167e-07
- `obs_raw_streaming_reset_clock_w`: 5.603005e-05
- `obs_raw_streaming_reset_sequential_w`: 9.398520e-05
- `obs_raw_streaming_reset_combinational_w`: 4.037751e-06
- `obs_raw_streaming_reset_total_a`: 4.668273e-05
- `obs_raw_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_startup_total_w`: 1.764259e-04
- `obs_raw_streaming_startup_internal_w`: 1.303590e-04
- `obs_raw_streaming_startup_switching_w`: 4.583837e-05
- `obs_raw_streaming_startup_leakage_w`: 2.285392e-07
- `obs_raw_streaming_startup_clock_w`: 5.603005e-05
- `obs_raw_streaming_startup_sequential_w`: 1.036195e-04
- `obs_raw_streaming_startup_combinational_w`: 1.677639e-05
- `obs_raw_streaming_startup_total_a`: 5.346239e-05
- `obs_raw_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_steady_total_w`: 1.892637e-04
- `obs_raw_streaming_steady_internal_w`: 1.381167e-04
- `obs_raw_streaming_steady_switching_w`: 5.091370e-05
- `obs_raw_streaming_steady_leakage_w`: 2.333270e-07
- `obs_raw_streaming_steady_clock_w`: 5.603005e-05
- `obs_raw_streaming_steady_sequential_w`: 1.103749e-04
- `obs_raw_streaming_steady_combinational_w`: 2.285862e-05
- `obs_raw_streaming_steady_total_a`: 5.735264e-05
- `obs_raw_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_steady_unannotated_pins`: 0.000000e+00

Numbers only. No spec-compliance claim is made by this record; see
`sim/characterization-digital-activity-power.md` for what the family reads
as, and what it does not establish.

## How to reproduce

```sh
python3 sim/tb/digital-sta-power/activity.py capture
python3 sim/tb/digital-sta-power/run_sta.py --activity --liberty tt_025C_3v30 --rc min --no-write
```

Records are append-only: a re-run mints a new stem. Needs `iverilog` 13.0+,
`openroad` on `PATH` and the gf180mcu PDK.

## Caveats

- **One corner** (tt_025C_3v30, interconnect `min`).
- **Observed activity is from a zero-delay simulation of five declared
  synthetic workloads.** Not a supply-current measurement, not silicon, and
  no workload here is claimed to be the worst case. Glitching beyond
  same-timestamp delta activity is not modelled.
- **Leakage is state-dependent in the library** (`when` conditions), so the
  leakage column moves a little between workloads. A *stopped* clock is not
  simulated: its idle power is leakage only, and this record's leakage
  column is the nearest evidence, not a measurement of that state. The
  `disabled-clock-running` workload is a disabled block with a **running**
  clock, which still pays the clock tree.
- **Clock-network activity** follows the propagated clock at the stated
  period (the VCD `clk` toggle count is validated against the window length).
- **Unannotated pins** (last column) run on OpenSTA's fallback activity and
  are never presented as measured; the trace is rejected outright below
  99% annotation.
- Uniform baseline: 0.25 transitions/net/cycle at duty
  0.5, the default flow's model assumption.
- No IR drop, no I/O timing, no foundry-signed extraction: see
  `sim/tb/digital-sta-power/README.md`.

---

Written by `sim/tb/digital-sta-power/activity_power.py`. Append-only: never edit
or delete this file -- a re-run or correction mints a new record and points
back here via `supersedes` (see `sim/README.md`).
