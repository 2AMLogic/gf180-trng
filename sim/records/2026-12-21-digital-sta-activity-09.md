---
record: 2026-12-21-digital-sta-activity-09
date: 2026-12-21T03:53:23Z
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
  - rules.openrcx.gf180mcuD.max (OpenRCX interconnect corner max, sha256:0ee103cf2108f2fd945087551b6dd1eaf4ee55af60571de2983878c8a271515f)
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
  interconnect: max (OpenRCX rule deck)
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
  spef_sha256: 14d8add4a4c061bb6090ad78559b1d9c46f822107a68ed03f66bf061caed4f62
  spef_bytes: 1711688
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
  path: sim/records/raw/2026-12-21-digital-sta-activity-09/
  files:
    - uniform.tcl  sha256:e8eb18b7ba5d4c592d4ffbc4efc4c2d86f762393c26d62e1cc4def16b7f0f374
    - uniform.log  sha256:67c8025fa421081dab5fb4dcbaa303842c4ad2f9ceb77772979b058503fd47a1
    - observed.tcl  sha256:a6645f3251a1495b68208c9664c6b879fb58a56bb4c81f2bfe05dcf43f826fb6
    - observed.log  sha256:60ddc152359cd57c6241effe5dff98fc78d3703cc6edc56b8a4bfb7b576927d4
    - activity-manifest.json  sha256:690c287c53b91cea4abc4781d538af33b825b584375851a49754b5fe95812dea
wall_time: 9.5s
---

## Result

Power in the table is OpenSTA's `report_power` total for the named capture
window, at the 1 MHz clock, over this corner's SPEF. Internal, switching and
leakage are kept as separate columns; the same terms are the bullets below.

| workload | window | cycles | internal uW | switching uW | leakage uW | total uW | vs uniform | annotated / unannotated pins |
|---|---|---:|---:|---:|---:|---:|---:|---|
| uniform (0.25 tr/net/cycle) | -- | -- |    175.16 |     82.45 |      0.23 |    257.84 | 1.000 | n/a (global) |
| alarm-gated | reset | 8 |    117.77 |     39.34 |      0.22 |    157.33 | 0.610 | 5147 / 0 |
| alarm-gated | startup | 1040 |    130.32 |     48.25 |      0.23 |    178.80 | 0.693 | 5147 / 0 |
| alarm-gated | steady | 1024 |    127.04 |     45.54 |      0.23 |    172.81 | 0.670 | 5147 / 0 |
| backpressure | reset | 8 |    117.72 |     39.22 |      0.22 |    157.17 | 0.610 | 5147 / 0 |
| backpressure | startup | 1040 |    130.60 |     48.41 |      0.23 |    179.25 | 0.695 | 5147 / 0 |
| backpressure | steady | 1024 |    138.36 |     53.83 |      0.23 |    192.42 | 0.746 | 5147 / 0 |
| conditioned-streaming | reset | 8 |    117.76 |     39.30 |      0.22 |    157.29 | 0.610 | 5147 / 0 |
| conditioned-streaming | startup | 1040 |    130.92 |     48.67 |      0.23 |    179.82 | 0.697 | 5147 / 0 |
| conditioned-streaming | steady | 1024 |    138.51 |     54.00 |      0.23 |    192.74 | 0.748 | 5147 / 0 |
| disabled-clock-running | reset | 8 |    117.14 |     38.66 |      0.22 |    156.03 | 0.605 | 5147 / 0 |
| disabled-clock-running | startup | 1040 |    119.92 |     40.34 |      0.22 |    160.49 | 0.622 | 5147 / 0 |
| disabled-clock-running | steady | 1024 |    119.80 |     40.29 |      0.22 |    160.31 | 0.622 | 5147 / 0 |
| raw-streaming | reset | 8 |    117.67 |     39.46 |      0.22 |    157.35 | 0.610 | 5147 / 0 |
| raw-streaming | startup | 1040 |    131.01 |     49.13 |      0.23 |    180.37 | 0.700 | 5147 / 0 |
| raw-streaming | steady | 1024 |    138.80 |     54.57 |      0.23 |    193.61 | 0.751 | 5147 / 0 |

- `uniform_total_w`: 2.578441e-04
- `uniform_internal_w`: 1.751609e-04
- `uniform_switching_w`: 8.245120e-05
- `uniform_leakage_w`: 2.320065e-07
- `uniform_clock_w`: 5.888511e-05
- `uniform_sequential_w`: 1.321859e-04
- `uniform_combinational_w`: 6.677308e-05
- `uniform_total_a`: 7.813458e-05
- `obs_alarm_gated_reset_total_w`: 1.573292e-04
- `obs_alarm_gated_reset_internal_w`: 1.177733e-04
- `obs_alarm_gated_reset_switching_w`: 3.933517e-05
- `obs_alarm_gated_reset_leakage_w`: 2.207167e-07
- `obs_alarm_gated_reset_clock_w`: 5.888511e-05
- `obs_alarm_gated_reset_sequential_w`: 9.426028e-05
- `obs_alarm_gated_reset_combinational_w`: 4.183872e-06
- `obs_alarm_gated_reset_total_a`: 4.767552e-05
- `obs_alarm_gated_reset_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_reset_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_startup_total_w`: 1.788034e-04
- `obs_alarm_gated_startup_internal_w`: 1.303241e-04
- `obs_alarm_gated_startup_switching_w`: 4.825046e-05
- `obs_alarm_gated_startup_leakage_w`: 2.287447e-07
- `obs_alarm_gated_startup_clock_w`: 5.888511e-05
- `obs_alarm_gated_startup_sequential_w`: 1.040000e-04
- `obs_alarm_gated_startup_combinational_w`: 1.591819e-05
- `obs_alarm_gated_startup_total_a`: 5.418285e-05
- `obs_alarm_gated_startup_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_startup_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_steady_total_w`: 1.728059e-04
- `obs_alarm_gated_steady_internal_w`: 1.270392e-04
- `obs_alarm_gated_steady_switching_w`: 4.553832e-05
- `obs_alarm_gated_steady_leakage_w`: 2.283718e-07
- `obs_alarm_gated_steady_clock_w`: 5.888511e-05
- `obs_alarm_gated_steady_sequential_w`: 1.021460e-04
- `obs_alarm_gated_steady_combinational_w`: 1.177473e-05
- `obs_alarm_gated_steady_total_a`: 5.236542e-05
- `obs_alarm_gated_steady_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_steady_unannotated_pins`: 0.000000e+00
- `obs_backpressure_reset_total_w`: 1.571684e-04
- `obs_backpressure_reset_internal_w`: 1.177240e-04
- `obs_backpressure_reset_switching_w`: 3.922360e-05
- `obs_backpressure_reset_leakage_w`: 2.207167e-07
- `obs_backpressure_reset_clock_w`: 5.888511e-05
- `obs_backpressure_reset_sequential_w`: 9.425162e-05
- `obs_backpressure_reset_combinational_w`: 4.031667e-06
- `obs_backpressure_reset_total_a`: 4.762679e-05
- `obs_backpressure_reset_annotated_pins`: 5.147000e+03
- `obs_backpressure_reset_unannotated_pins`: 0.000000e+00
- `obs_backpressure_startup_total_w`: 1.792451e-04
- `obs_backpressure_startup_internal_w`: 1.306014e-04
- `obs_backpressure_startup_switching_w`: 4.841461e-05
- `obs_backpressure_startup_leakage_w`: 2.290420e-07
- `obs_backpressure_startup_clock_w`: 5.888511e-05
- `obs_backpressure_startup_sequential_w`: 1.041120e-04
- `obs_backpressure_startup_combinational_w`: 1.624788e-05
- `obs_backpressure_startup_total_a`: 5.431670e-05
- `obs_backpressure_startup_annotated_pins`: 5.147000e+03
- `obs_backpressure_startup_unannotated_pins`: 0.000000e+00
- `obs_backpressure_steady_total_w`: 1.924231e-04
- `obs_backpressure_steady_internal_w`: 1.383635e-04
- `obs_backpressure_steady_switching_w`: 5.382606e-05
- `obs_backpressure_steady_leakage_w`: 2.335379e-07
- `obs_backpressure_steady_clock_w`: 5.888511e-05
- `obs_backpressure_steady_sequential_w`: 1.110933e-04
- `obs_backpressure_steady_combinational_w`: 2.244450e-05
- `obs_backpressure_steady_total_a`: 5.831003e-05
- `obs_backpressure_steady_annotated_pins`: 5.147000e+03
- `obs_backpressure_steady_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_reset_total_w`: 1.572872e-04
- `obs_conditioned_streaming_reset_internal_w`: 1.177620e-04
- `obs_conditioned_streaming_reset_switching_w`: 3.930455e-05
- `obs_conditioned_streaming_reset_leakage_w`: 2.207167e-07
- `obs_conditioned_streaming_reset_clock_w`: 5.888511e-05
- `obs_conditioned_streaming_reset_sequential_w`: 9.426027e-05
- `obs_conditioned_streaming_reset_combinational_w`: 4.141898e-06
- `obs_conditioned_streaming_reset_total_a`: 4.766279e-05
- `obs_conditioned_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_startup_total_w`: 1.798186e-04
- `obs_conditioned_streaming_startup_internal_w`: 1.309180e-04
- `obs_conditioned_streaming_startup_switching_w`: 4.867224e-05
- `obs_conditioned_streaming_startup_leakage_w`: 2.283741e-07
- `obs_conditioned_streaming_startup_clock_w`: 5.888511e-05
- `obs_conditioned_streaming_startup_sequential_w`: 1.043784e-04
- `obs_conditioned_streaming_startup_combinational_w`: 1.655490e-05
- `obs_conditioned_streaming_startup_total_a`: 5.449048e-05
- `obs_conditioned_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_steady_total_w`: 1.927389e-04
- `obs_conditioned_streaming_steady_internal_w`: 1.385088e-04
- `obs_conditioned_streaming_steady_switching_w`: 5.399774e-05
- `obs_conditioned_streaming_steady_leakage_w`: 2.323387e-07
- `obs_conditioned_streaming_steady_clock_w`: 5.888511e-05
- `obs_conditioned_streaming_steady_sequential_w`: 1.111217e-04
- `obs_conditioned_streaming_steady_combinational_w`: 2.273189e-05
- `obs_conditioned_streaming_steady_total_a`: 5.840573e-05
- `obs_conditioned_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_steady_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_reset_total_w`: 1.560263e-04
- `obs_disabled_clock_running_reset_internal_w`: 1.171421e-04
- `obs_disabled_clock_running_reset_switching_w`: 3.866349e-05
- `obs_disabled_clock_running_reset_leakage_w`: 2.207167e-07
- `obs_disabled_clock_running_reset_clock_w`: 5.888511e-05
- `obs_disabled_clock_running_reset_sequential_w`: 9.421532e-05
- `obs_disabled_clock_running_reset_combinational_w`: 2.925907e-06
- `obs_disabled_clock_running_reset_total_a`: 4.728070e-05
- `obs_disabled_clock_running_reset_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_reset_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_startup_total_w`: 1.604929e-04
- `obs_disabled_clock_running_startup_internal_w`: 1.199250e-04
- `obs_disabled_clock_running_startup_switching_w`: 4.034384e-05
- `obs_disabled_clock_running_startup_leakage_w`: 2.240820e-07
- `obs_disabled_clock_running_startup_clock_w`: 5.888511e-05
- `obs_disabled_clock_running_startup_sequential_w`: 9.574783e-05
- `obs_disabled_clock_running_startup_combinational_w`: 5.859943e-06
- `obs_disabled_clock_running_startup_total_a`: 4.863421e-05
- `obs_disabled_clock_running_startup_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_startup_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_steady_total_w`: 1.603125e-04
- `obs_disabled_clock_running_steady_internal_w`: 1.198012e-04
- `obs_disabled_clock_running_steady_switching_w`: 4.028718e-05
- `obs_disabled_clock_running_steady_leakage_w`: 2.240825e-07
- `obs_disabled_clock_running_steady_clock_w`: 5.888511e-05
- `obs_disabled_clock_running_steady_sequential_w`: 9.579540e-05
- `obs_disabled_clock_running_steady_combinational_w`: 5.631980e-06
- `obs_disabled_clock_running_steady_total_a`: 4.857955e-05
- `obs_disabled_clock_running_steady_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_steady_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_reset_total_w`: 1.573534e-04
- `obs_raw_streaming_reset_internal_w`: 1.176715e-04
- `obs_raw_streaming_reset_switching_w`: 3.946113e-05
- `obs_raw_streaming_reset_leakage_w`: 2.207167e-07
- `obs_raw_streaming_reset_clock_w`: 5.888511e-05
- `obs_raw_streaming_reset_sequential_w`: 9.425706e-05
- `obs_raw_streaming_reset_combinational_w`: 4.211249e-06
- `obs_raw_streaming_reset_total_a`: 4.768285e-05
- `obs_raw_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_startup_total_w`: 1.803720e-04
- `obs_raw_streaming_startup_internal_w`: 1.310134e-04
- `obs_raw_streaming_startup_switching_w`: 4.913009e-05
- `obs_raw_streaming_startup_leakage_w`: 2.285392e-07
- `obs_raw_streaming_startup_clock_w`: 5.888511e-05
- `obs_raw_streaming_startup_sequential_w`: 1.041630e-04
- `obs_raw_streaming_startup_combinational_w`: 1.732391e-05
- `obs_raw_streaming_startup_total_a`: 5.465818e-05
- `obs_raw_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_steady_total_w`: 1.936095e-04
- `obs_raw_streaming_steady_internal_w`: 1.388016e-04
- `obs_raw_streaming_steady_switching_w`: 5.457456e-05
- `obs_raw_streaming_steady_leakage_w`: 2.333270e-07
- `obs_raw_streaming_steady_clock_w`: 5.888511e-05
- `obs_raw_streaming_steady_sequential_w`: 1.110799e-04
- `obs_raw_streaming_steady_combinational_w`: 2.364440e-05
- `obs_raw_streaming_steady_total_a`: 5.866955e-05
- `obs_raw_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_steady_unannotated_pins`: 0.000000e+00

Numbers only. No spec-compliance claim is made by this record; see
`sim/characterization-digital-activity-power.md` for what the family reads
as, and what it does not establish.

## How to reproduce

```sh
python3 sim/tb/digital-sta-power/activity.py capture
python3 sim/tb/digital-sta-power/run_sta.py --activity --liberty tt_025C_3v30 --rc max --no-write
```

Records are append-only: a re-run mints a new stem. Needs `iverilog` 13.0+,
`openroad` on `PATH` and the gf180mcu PDK.

## Caveats

- **One corner** (tt_025C_3v30, interconnect `max`).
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
