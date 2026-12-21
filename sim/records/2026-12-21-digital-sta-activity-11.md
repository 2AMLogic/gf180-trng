---
record: 2026-12-21-digital-sta-activity-11
date: 2026-12-21T03:53:42Z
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
  - gf180mcu_fd_sc_mcu9t5v0__ff_125C_3v60.lib (liberty corner ff_125C_3v60, sha256:b64f32b397097f2046e66ce7f9a4aaffc9a80c4c0bfd3c77385727268e81a016)
  - gf180mcu_fd_sc_mcu9t5v0__nom.tlef (tech LEF, nom deck, sha256:80bf186e7fcc2c4b1bae9b8ee0e67100acf4f643e71a58daadc3f354f0836508)
  - gf180mcu_fd_sc_mcu9t5v0.lef (cell LEF, sha256:38afbef95529165e1d8999d5b5613c4aec9869df8c1ce6b5555e74586ba4c826)
  - rules.openrcx.gf180mcuD.nom (OpenRCX interconnect corner nom, sha256:d83a04ea28af9b74a097fb479bbab9ed52859a1e3428b33d3151cb5afae62ddf)
  - <pdk>/libs.ref/gf180mcu_fd_sc_mcu9t5v0/verilog/gf180mcu_fd_sc_mcu9t5v0.v (gate-simulation cell model, sha256:7dc2d6578c3580b0716c6a883a1b33c6cc7172f29c74ac1b148b0b20f981fe16)
  - <pdk>/libs.ref/gf180mcu_fd_sc_mcu9t5v0/verilog/primitives.v (gate-simulation cell model, sha256:fc47cb4d4e50feb06847eba4bb1d67bec09a648fe2ab7aeab30248cb75d3609c)

tool:
  ngspice: "n/a (gate-level record)"
  openroad: "26Q3-1510-g6cb3f2b704"
  simulator: "Icarus Verilog version 13.0 (stable) (v13_0) -g2012 -gno-specify (zero delay; specify blocks ignored)"

corner:
  process: ff
  voltage: 3.60 V (nominal 3.3 V, +9.1%)
  temperature: 125
  liberty: gf180mcu_fd_sc_mcu9t5v0__ff_125C_3v60
  interconnect: nom (OpenRCX rule deck)
  liberty_operating_conditions: nom_process 1, nom_temperature 125, nom_voltage 3.6 (read from the deck)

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
  spef_sha256: e0384571c64f077afbcb357b95e4065242fc3ca77382860ae03dea488da83d25
  spef_bytes: 1702734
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
  path: sim/records/raw/2026-12-21-digital-sta-activity-11/
  files:
    - uniform.tcl  sha256:b5e65c585fcaa16204b1bcdeea196060efc421fd244cc445f01cdc5cbbc73c94
    - uniform.log  sha256:f7b578a024b3eb4a079f80f39d1229ea4dc99ea2601b3c7f7838f6943222b8df
    - observed.tcl  sha256:051939105306c926c5cb981b4213c3dd8cb4af4e9157a65e86eb926d5cb37642
    - observed.log  sha256:77e0110d9960070ed7b65a64dd21ea3a95f1785e85fd1e39ffd7912774656d7a
    - activity-manifest.json  sha256:690c287c53b91cea4abc4781d538af33b825b584375851a49754b5fe95812dea
wall_time: 9.0s
---

## Result

Power in the table is OpenSTA's `report_power` total for the named capture
window, at the 1 MHz clock, over this corner's SPEF. Internal, switching and
leakage are kept as separate columns; the same terms are the bullets below.

| workload | window | cycles | internal uW | switching uW | leakage uW | total uW | vs uniform | annotated / unannotated pins |
|---|---|---:|---:|---:|---:|---:|---:|---|
| uniform (0.25 tr/net/cycle) | -- | -- |    235.74 |     94.64 |      8.06 |    338.44 | 1.000 | n/a (global) |
| alarm-gated | reset | 8 |    156.02 |     45.34 |      7.47 |    208.83 | 0.617 | 5147 / 0 |
| alarm-gated | startup | 1040 |    173.51 |     55.64 |      8.14 |    237.30 | 0.701 | 5147 / 0 |
| alarm-gated | steady | 1024 |    168.90 |     52.50 |      8.12 |    229.53 | 0.678 | 5147 / 0 |
| backpressure | reset | 8 |    155.95 |     45.21 |      7.47 |    208.64 | 0.616 | 5147 / 0 |
| backpressure | startup | 1040 |    173.90 |     55.83 |      8.11 |    237.84 | 0.703 | 5147 / 0 |
| backpressure | steady | 1024 |    184.75 |     62.05 |      8.43 |    255.23 | 0.754 | 5147 / 0 |
| conditioned-streaming | reset | 8 |    156.00 |     45.31 |      7.47 |    208.78 | 0.617 | 5147 / 0 |
| conditioned-streaming | startup | 1040 |    174.35 |     56.13 |      8.12 |    238.60 | 0.705 | 5147 / 0 |
| conditioned-streaming | steady | 1024 |    184.96 |     62.25 |      8.34 |    255.55 | 0.755 | 5147 / 0 |
| disabled-clock-running | reset | 8 |    155.11 |     44.57 |      7.47 |    207.15 | 0.612 | 5147 / 0 |
| disabled-clock-running | startup | 1040 |    159.12 |     46.53 |      7.82 |    213.47 | 0.631 | 5147 / 0 |
| disabled-clock-running | steady | 1024 |    158.95 |     46.46 |      7.82 |    213.24 | 0.630 | 5147 / 0 |
| raw-streaming | reset | 8 |    155.87 |     45.49 |      7.47 |    208.83 | 0.617 | 5147 / 0 |
| raw-streaming | startup | 1040 |    174.49 |     56.64 |      8.07 |    239.20 | 0.707 | 5147 / 0 |
| raw-streaming | steady | 1024 |    185.37 |     62.90 |      8.35 |    256.62 | 0.758 | 5147 / 0 |

- `uniform_total_w`: 3.384421e-04
- `uniform_internal_w`: 2.357414e-04
- `uniform_switching_w`: 9.464030e-05
- `uniform_leakage_w`: 8.060364e-06
- `uniform_clock_w`: 7.814744e-05
- `uniform_sequential_w`: 1.718667e-04
- `uniform_combinational_w`: 8.842787e-05
- `uniform_total_a`: 9.401169e-05
- `obs_alarm_gated_reset_total_w`: 2.088295e-04
- `obs_alarm_gated_reset_internal_w`: 1.560158e-04
- `obs_alarm_gated_reset_switching_w`: 4.534319e-05
- `obs_alarm_gated_reset_leakage_w`: 7.470516e-06
- `obs_alarm_gated_reset_clock_w`: 7.814744e-05
- `obs_alarm_gated_reset_sequential_w`: 1.227060e-04
- `obs_alarm_gated_reset_combinational_w`: 7.976140e-06
- `obs_alarm_gated_reset_total_a`: 5.800819e-05
- `obs_alarm_gated_reset_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_reset_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_startup_total_w`: 2.372972e-04
- `obs_alarm_gated_startup_internal_w`: 1.735137e-04
- `obs_alarm_gated_startup_switching_w`: 5.564084e-05
- `obs_alarm_gated_startup_leakage_w`: 8.142676e-06
- `obs_alarm_gated_startup_clock_w`: 7.814744e-05
- `obs_alarm_gated_startup_sequential_w`: 1.353801e-04
- `obs_alarm_gated_startup_combinational_w`: 2.376976e-05
- `obs_alarm_gated_startup_total_a`: 6.591589e-05
- `obs_alarm_gated_startup_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_startup_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_steady_total_w`: 2.295263e-04
- `obs_alarm_gated_steady_internal_w`: 1.688991e-04
- `obs_alarm_gated_steady_switching_w`: 5.250302e-05
- `obs_alarm_gated_steady_leakage_w`: 8.124220e-06
- `obs_alarm_gated_steady_clock_w`: 7.814744e-05
- `obs_alarm_gated_steady_sequential_w`: 1.330024e-04
- `obs_alarm_gated_steady_combinational_w`: 1.837644e-05
- `obs_alarm_gated_steady_total_a`: 6.375731e-05
- `obs_alarm_gated_steady_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_steady_unannotated_pins`: 0.000000e+00
- `obs_backpressure_reset_total_w`: 2.086354e-04
- `obs_backpressure_reset_internal_w`: 1.559510e-04
- `obs_backpressure_reset_switching_w`: 4.521387e-05
- `obs_backpressure_reset_leakage_w`: 7.470516e-06
- `obs_backpressure_reset_clock_w`: 7.814744e-05
- `obs_backpressure_reset_sequential_w`: 1.226950e-04
- `obs_backpressure_reset_combinational_w`: 7.793034e-06
- `obs_backpressure_reset_total_a`: 5.795428e-05
- `obs_backpressure_reset_annotated_pins`: 5.147000e+03
- `obs_backpressure_reset_unannotated_pins`: 0.000000e+00
- `obs_backpressure_startup_total_w`: 2.378405e-04
- `obs_backpressure_startup_internal_w`: 1.738992e-04
- `obs_backpressure_startup_switching_w`: 5.583013e-05
- `obs_backpressure_startup_leakage_w`: 8.111209e-06
- `obs_backpressure_startup_clock_w`: 7.814744e-05
- `obs_backpressure_startup_sequential_w`: 1.355289e-04
- `obs_backpressure_startup_combinational_w`: 2.416411e-05
- `obs_backpressure_startup_total_a`: 6.606681e-05
- `obs_backpressure_startup_annotated_pins`: 5.147000e+03
- `obs_backpressure_startup_unannotated_pins`: 0.000000e+00
- `obs_backpressure_steady_total_w`: 2.552275e-04
- `obs_backpressure_steady_internal_w`: 1.847476e-04
- `obs_backpressure_steady_switching_w`: 6.205292e-05
- `obs_backpressure_steady_leakage_w`: 8.426926e-06
- `obs_backpressure_steady_clock_w`: 7.814744e-05
- `obs_backpressure_steady_sequential_w`: 1.446746e-04
- `obs_backpressure_steady_combinational_w`: 3.240561e-05
- `obs_backpressure_steady_total_a`: 7.089653e-05
- `obs_backpressure_steady_annotated_pins`: 5.147000e+03
- `obs_backpressure_steady_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_reset_total_w`: 2.087798e-04
- `obs_conditioned_streaming_reset_internal_w`: 1.560013e-04
- `obs_conditioned_streaming_reset_switching_w`: 4.530797e-05
- `obs_conditioned_streaming_reset_leakage_w`: 7.470516e-06
- `obs_conditioned_streaming_reset_clock_w`: 7.814744e-05
- `obs_conditioned_streaming_reset_sequential_w`: 1.227060e-04
- `obs_conditioned_streaming_reset_combinational_w`: 7.926402e-06
- `obs_conditioned_streaming_reset_total_a`: 5.799439e-05
- `obs_conditioned_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_startup_total_w`: 2.385956e-04
- `obs_conditioned_streaming_startup_internal_w`: 1.743465e-04
- `obs_conditioned_streaming_startup_switching_w`: 5.612615e-05
- `obs_conditioned_streaming_startup_leakage_w`: 8.122919e-06
- `obs_conditioned_streaming_startup_clock_w`: 7.814744e-05
- `obs_conditioned_streaming_startup_sequential_w`: 1.358519e-04
- `obs_conditioned_streaming_startup_combinational_w`: 2.459625e-05
- `obs_conditioned_streaming_startup_total_a`: 6.627656e-05
- `obs_conditioned_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_steady_total_w`: 2.555488e-04
- `obs_conditioned_streaming_steady_internal_w`: 1.849579e-04
- `obs_conditioned_streaming_steady_switching_w`: 6.224812e-05
- `obs_conditioned_streaming_steady_leakage_w`: 8.342813e-06
- `obs_conditioned_streaming_steady_clock_w`: 7.814744e-05
- `obs_conditioned_streaming_steady_sequential_w`: 1.446952e-04
- `obs_conditioned_streaming_steady_combinational_w`: 3.270642e-05
- `obs_conditioned_streaming_steady_total_a`: 7.098578e-05
- `obs_conditioned_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_steady_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_reset_total_w`: 2.071473e-04
- `obs_disabled_clock_running_reset_internal_w`: 1.551072e-04
- `obs_disabled_clock_running_reset_switching_w`: 4.456965e-05
- `obs_disabled_clock_running_reset_leakage_w`: 7.470516e-06
- `obs_disabled_clock_running_reset_clock_w`: 7.814744e-05
- `obs_disabled_clock_running_reset_sequential_w`: 1.226450e-04
- `obs_disabled_clock_running_reset_combinational_w`: 6.354846e-06
- `obs_disabled_clock_running_reset_total_a`: 5.754092e-05
- `obs_disabled_clock_running_reset_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_reset_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_startup_total_w`: 2.134735e-04
- `obs_disabled_clock_running_startup_internal_w`: 1.591218e-04
- `obs_disabled_clock_running_startup_switching_w`: 4.652955e-05
- `obs_disabled_clock_running_startup_leakage_w`: 7.822186e-06
- `obs_disabled_clock_running_startup_clock_w`: 7.814744e-05
- `obs_disabled_clock_running_startup_sequential_w`: 1.248715e-04
- `obs_disabled_clock_running_startup_combinational_w`: 1.045461e-05
- `obs_disabled_clock_running_startup_total_a`: 5.929819e-05
- `obs_disabled_clock_running_startup_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_startup_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_steady_total_w`: 2.132355e-04
- `obs_disabled_clock_running_steady_internal_w`: 1.589479e-04
- `obs_disabled_clock_running_steady_switching_w`: 4.646484e-05
- `obs_disabled_clock_running_steady_leakage_w`: 7.822704e-06
- `obs_disabled_clock_running_steady_clock_w`: 7.814744e-05
- `obs_disabled_clock_running_steady_sequential_w`: 1.249267e-04
- `obs_disabled_clock_running_steady_combinational_w`: 1.016127e-05
- `obs_disabled_clock_running_steady_total_a`: 5.923208e-05
- `obs_disabled_clock_running_steady_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_steady_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_reset_total_w`: 2.088307e-04
- `obs_raw_streaming_reset_internal_w`: 1.558748e-04
- `obs_raw_streaming_reset_switching_w`: 4.548539e-05
- `obs_raw_streaming_reset_leakage_w`: 7.470516e-06
- `obs_raw_streaming_reset_clock_w`: 7.814744e-05
- `obs_raw_streaming_reset_sequential_w`: 1.227007e-04
- `obs_raw_streaming_reset_combinational_w`: 7.982566e-06
- `obs_raw_streaming_reset_total_a`: 5.800853e-05
- `obs_raw_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_startup_total_w`: 2.391993e-04
- `obs_raw_streaming_startup_internal_w`: 1.744926e-04
- `obs_raw_streaming_startup_switching_w`: 5.664146e-05
- `obs_raw_streaming_startup_leakage_w`: 8.065235e-06
- `obs_raw_streaming_startup_clock_w`: 7.814744e-05
- `obs_raw_streaming_startup_sequential_w`: 1.355855e-04
- `obs_raw_streaming_startup_combinational_w`: 2.546632e-05
- `obs_raw_streaming_startup_total_a`: 6.644425e-05
- `obs_raw_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_steady_total_w`: 2.566197e-04
- `obs_raw_streaming_steady_internal_w`: 1.853711e-04
- `obs_raw_streaming_steady_switching_w`: 6.290319e-05
- `obs_raw_streaming_steady_leakage_w`: 8.345465e-06
- `obs_raw_streaming_steady_clock_w`: 7.814744e-05
- `obs_raw_streaming_steady_sequential_w`: 1.446538e-04
- `obs_raw_streaming_steady_combinational_w`: 3.381858e-05
- `obs_raw_streaming_steady_total_a`: 7.128325e-05
- `obs_raw_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_steady_unannotated_pins`: 0.000000e+00

Numbers only. No spec-compliance claim is made by this record; see
`sim/characterization-digital-activity-power.md` for what the family reads
as, and what it does not establish.

## How to reproduce

```sh
python3 sim/tb/digital-sta-power/activity.py capture
python3 sim/tb/digital-sta-power/run_sta.py --activity --liberty ff_125C_3v60 --rc nom --no-write
```

Records are append-only: a re-run mints a new stem. Needs `iverilog` 13.0+,
`openroad` on `PATH` and the gf180mcu PDK.

## Caveats

- **One corner** (ff_125C_3v60, interconnect `nom`).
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
