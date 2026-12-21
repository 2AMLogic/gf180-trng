---
record: 2026-12-21-digital-sta-activity-13
date: 2026-12-21T03:54:00Z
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
  - gf180mcu_fd_sc_mcu9t5v0__ff_n40C_3v60.lib (liberty corner ff_n40C_3v60, sha256:0b48b93d6800da325a2613ff6c0b998b230a1bbd28031f6da592e9ff30066602)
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
  process: ff
  voltage: 3.60 V (nominal 3.3 V, +9.1%)
  temperature: -40
  liberty: gf180mcu_fd_sc_mcu9t5v0__ff_n40C_3v60
  interconnect: min (OpenRCX rule deck)
  liberty_operating_conditions: nom_process 1, nom_temperature -40, nom_voltage 3.6 (read from the deck)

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
  spef_sha256: a75b19155ad84dbceb78fcf4843089504748eaf014fd9dcefa90b54410ee452e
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
  path: sim/records/raw/2026-12-21-digital-sta-activity-13/
  files:
    - uniform.tcl  sha256:6ff862766b8daa5bd042dc389185cefa07e71f09f84c5d409ffb81cf5a401f8c
    - uniform.log  sha256:219cdf6580669319f370a9b0d05ee3e012783734e54fa1ad952862b7990a0120
    - observed.tcl  sha256:35ad06d0908d25c48cd08793344ba84ce3c8fa2a693881ce71626b331f34ad79
    - observed.log  sha256:2e95bc929d9ac2dd3924e0287312e36c81523cdbaaa7a99c9618e183f3ad3a37
    - activity-manifest.json  sha256:690c287c53b91cea4abc4781d538af33b825b584375851a49754b5fe95812dea
wall_time: 9.0s
---

## Result

Power in the table is OpenSTA's `report_power` total for the named capture
window, at the 1 MHz clock, over this corner's SPEF. Internal, switching and
leakage are kept as separate columns; the same terms are the bullets below.

| workload | window | cycles | internal uW | switching uW | leakage uW | total uW | vs uniform | annotated / unannotated pins |
|---|---|---:|---:|---:|---:|---:|---:|---|
| uniform (0.25 tr/net/cycle) | -- | -- |    214.00 |     91.00 |      0.27 |    305.28 | 1.000 | n/a (global) |
| alarm-gated | reset | 8 |    143.28 |     43.69 |      0.26 |    187.24 | 0.613 | 5147 / 0 |
| alarm-gated | startup | 1040 |    158.70 |     53.65 |      0.27 |    212.62 | 0.696 | 5147 / 0 |
| alarm-gated | steady | 1024 |    154.65 |     50.62 |      0.27 |    205.53 | 0.673 | 5147 / 0 |
| backpressure | reset | 8 |    143.22 |     43.57 |      0.26 |    187.05 | 0.613 | 5147 / 0 |
| backpressure | startup | 1040 |    159.04 |     53.83 |      0.27 |    213.14 | 0.698 | 5147 / 0 |
| backpressure | steady | 1024 |    168.58 |     59.84 |      0.27 |    228.69 | 0.749 | 5147 / 0 |
| conditioned-streaming | reset | 8 |    143.27 |     43.66 |      0.26 |    187.19 | 0.613 | 5147 / 0 |
| conditioned-streaming | startup | 1040 |    159.43 |     54.12 |      0.27 |    213.82 | 0.700 | 5147 / 0 |
| conditioned-streaming | steady | 1024 |    168.77 |     60.02 |      0.27 |    229.06 | 0.750 | 5147 / 0 |
| disabled-clock-running | reset | 8 |    142.49 |     42.95 |      0.26 |    185.70 | 0.608 | 5147 / 0 |
| disabled-clock-running | startup | 1040 |    145.94 |     44.85 |      0.26 |    191.05 | 0.626 | 5147 / 0 |
| disabled-clock-running | steady | 1024 |    145.79 |     44.79 |      0.26 |    190.84 | 0.625 | 5147 / 0 |
| raw-streaming | reset | 8 |    143.15 |     43.83 |      0.26 |    187.24 | 0.613 | 5147 / 0 |
| raw-streaming | startup | 1040 |    159.55 |     54.61 |      0.27 |    214.43 | 0.702 | 5147 / 0 |
| raw-streaming | steady | 1024 |    169.13 |     60.65 |      0.27 |    230.05 | 0.754 | 5147 / 0 |

- `uniform_total_w`: 3.052772e-04
- `uniform_internal_w`: 2.140029e-04
- `uniform_switching_w`: 9.100311e-05
- `uniform_leakage_w`: 2.711949e-07
- `uniform_clock_w`: 6.921328e-05
- `uniform_sequential_w`: 1.582084e-04
- `uniform_combinational_w`: 7.785534e-05
- `uniform_total_a`: 8.479922e-05
- `obs_alarm_gated_reset_total_w`: 1.872363e-04
- `obs_alarm_gated_reset_internal_w`: 1.432837e-04
- `obs_alarm_gated_reset_switching_w`: 4.369232e-05
- `obs_alarm_gated_reset_leakage_w`: 2.602646e-07
- `obs_alarm_gated_reset_clock_w`: 6.921328e-05
- `obs_alarm_gated_reset_sequential_w`: 1.131594e-04
- `obs_alarm_gated_reset_combinational_w`: 4.863647e-06
- `obs_alarm_gated_reset_total_a`: 5.201008e-05
- `obs_alarm_gated_reset_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_reset_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_startup_total_w`: 2.126173e-04
- `obs_alarm_gated_startup_internal_w`: 1.586982e-04
- `obs_alarm_gated_startup_switching_w`: 5.365143e-05
- `obs_alarm_gated_startup_leakage_w`: 2.676437e-07
- `obs_alarm_gated_startup_clock_w`: 6.921328e-05
- `obs_alarm_gated_startup_sequential_w`: 1.245886e-04
- `obs_alarm_gated_startup_combinational_w`: 1.881556e-05
- `obs_alarm_gated_startup_total_a`: 5.906036e-05
- `obs_alarm_gated_startup_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_startup_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_steady_total_w`: 2.055292e-04
- `obs_alarm_gated_steady_internal_w`: 1.546460e-04
- `obs_alarm_gated_steady_switching_w`: 5.061601e-05
- `obs_alarm_gated_steady_leakage_w`: 2.672037e-07
- `obs_alarm_gated_steady_clock_w`: 6.921328e-05
- `obs_alarm_gated_steady_sequential_w`: 1.223888e-04
- `obs_alarm_gated_steady_combinational_w`: 1.392704e-05
- `obs_alarm_gated_steady_total_a`: 5.709144e-05
- `obs_alarm_gated_steady_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_steady_unannotated_pins`: 0.000000e+00
- `obs_backpressure_reset_total_w`: 1.870519e-04
- `obs_backpressure_reset_internal_w`: 1.432245e-04
- `obs_backpressure_reset_switching_w`: 4.356722e-05
- `obs_backpressure_reset_leakage_w`: 2.602646e-07
- `obs_backpressure_reset_clock_w`: 6.921328e-05
- `obs_backpressure_reset_sequential_w`: 1.131492e-04
- `obs_backpressure_reset_combinational_w`: 4.689429e-06
- `obs_backpressure_reset_total_a`: 5.195886e-05
- `obs_backpressure_reset_annotated_pins`: 5.147000e+03
- `obs_backpressure_reset_unannotated_pins`: 0.000000e+00
- `obs_backpressure_startup_total_w`: 2.131389e-04
- `obs_backpressure_startup_internal_w`: 1.590367e-04
- `obs_backpressure_startup_switching_w`: 5.383426e-05
- `obs_backpressure_startup_leakage_w`: 2.679486e-07
- `obs_backpressure_startup_clock_w`: 6.921328e-05
- `obs_backpressure_startup_sequential_w`: 1.247199e-04
- `obs_backpressure_startup_combinational_w`: 1.920595e-05
- `obs_backpressure_startup_total_a`: 5.920525e-05
- `obs_backpressure_startup_annotated_pins`: 5.147000e+03
- `obs_backpressure_startup_unannotated_pins`: 0.000000e+00
- `obs_backpressure_steady_total_w`: 2.286920e-04
- `obs_backpressure_steady_internal_w`: 1.685833e-04
- `obs_backpressure_steady_switching_w`: 5.983622e-05
- `obs_backpressure_steady_leakage_w`: 2.725067e-07
- `obs_backpressure_steady_clock_w`: 6.921328e-05
- `obs_backpressure_steady_sequential_w`: 1.330114e-04
- `obs_backpressure_steady_combinational_w`: 2.646735e-05
- `obs_backpressure_steady_total_a`: 6.352556e-05
- `obs_backpressure_steady_annotated_pins`: 5.147000e+03
- `obs_backpressure_steady_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_reset_total_w`: 1.871890e-04
- `obs_conditioned_streaming_reset_internal_w`: 1.432701e-04
- `obs_conditioned_streaming_reset_switching_w`: 4.365864e-05
- `obs_conditioned_streaming_reset_leakage_w`: 2.602646e-07
- `obs_conditioned_streaming_reset_clock_w`: 6.921328e-05
- `obs_conditioned_streaming_reset_sequential_w`: 1.131594e-04
- `obs_conditioned_streaming_reset_combinational_w`: 4.816332e-06
- `obs_conditioned_streaming_reset_total_a`: 5.199694e-05
- `obs_conditioned_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_startup_total_w`: 2.138190e-04
- `obs_conditioned_streaming_startup_internal_w`: 1.594316e-04
- `obs_conditioned_streaming_startup_switching_w`: 5.412006e-05
- `obs_conditioned_streaming_startup_leakage_w`: 2.673155e-07
- `obs_conditioned_streaming_startup_clock_w`: 6.921328e-05
- `obs_conditioned_streaming_startup_sequential_w`: 1.250341e-04
- `obs_conditioned_streaming_startup_combinational_w`: 1.957163e-05
- `obs_conditioned_streaming_startup_total_a`: 5.939417e-05
- `obs_conditioned_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_steady_total_w`: 2.290606e-04
- `obs_conditioned_streaming_steady_internal_w`: 1.687663e-04
- `obs_conditioned_streaming_steady_switching_w`: 6.002311e-05
- `obs_conditioned_streaming_steady_leakage_w`: 2.712624e-07
- `obs_conditioned_streaming_steady_clock_w`: 6.921328e-05
- `obs_conditioned_streaming_steady_sequential_w`: 1.330465e-04
- `obs_conditioned_streaming_steady_combinational_w`: 2.680091e-05
- `obs_conditioned_streaming_steady_total_a`: 6.362794e-05
- `obs_conditioned_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_steady_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_reset_total_w`: 1.856956e-04
- `obs_disabled_clock_running_reset_internal_w`: 1.424880e-04
- `obs_disabled_clock_running_reset_switching_w`: 4.294735e-05
- `obs_disabled_clock_running_reset_leakage_w`: 2.602646e-07
- `obs_disabled_clock_running_reset_clock_w`: 6.921328e-05
- `obs_disabled_clock_running_reset_sequential_w`: 1.131050e-04
- `obs_disabled_clock_running_reset_combinational_w`: 3.377334e-06
- `obs_disabled_clock_running_reset_total_a`: 5.158211e-05
- `obs_disabled_clock_running_reset_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_reset_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_startup_total_w`: 1.910511e-04
- `obs_disabled_clock_running_startup_internal_w`: 1.459368e-04
- `obs_disabled_clock_running_startup_switching_w`: 4.485147e-05
- `obs_disabled_clock_running_startup_leakage_w`: 2.628329e-07
- `obs_disabled_clock_running_startup_clock_w`: 6.921328e-05
- `obs_disabled_clock_running_startup_sequential_w`: 1.149007e-04
- `obs_disabled_clock_running_startup_combinational_w`: 6.937036e-06
- `obs_disabled_clock_running_startup_total_a`: 5.306975e-05
- `obs_disabled_clock_running_startup_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_startup_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_steady_total_w`: 1.908383e-04
- `obs_disabled_clock_running_steady_internal_w`: 1.457861e-04
- `obs_disabled_clock_running_steady_switching_w`: 4.478934e-05
- `obs_disabled_clock_running_steady_leakage_w`: 2.628327e-07
- `obs_disabled_clock_running_steady_clock_w`: 6.921328e-05
- `obs_disabled_clock_running_steady_sequential_w`: 1.149550e-04
- `obs_disabled_clock_running_steady_combinational_w`: 6.669926e-06
- `obs_disabled_clock_running_steady_total_a`: 5.301064e-05
- `obs_disabled_clock_running_steady_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_steady_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_reset_total_w`: 1.872414e-04
- `obs_raw_streaming_reset_internal_w`: 1.431534e-04
- `obs_raw_streaming_reset_switching_w`: 4.382781e-05
- `obs_raw_streaming_reset_leakage_w`: 2.602646e-07
- `obs_raw_streaming_reset_clock_w`: 6.921328e-05
- `obs_raw_streaming_reset_sequential_w`: 1.131553e-04
- `obs_raw_streaming_reset_combinational_w`: 4.872862e-06
- `obs_raw_streaming_reset_total_a`: 5.201150e-05
- `obs_raw_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_startup_total_w`: 2.144287e-04
- `obs_raw_streaming_startup_internal_w`: 1.595540e-04
- `obs_raw_streaming_startup_switching_w`: 5.460732e-05
- `obs_raw_streaming_startup_leakage_w`: 2.674115e-07
- `obs_raw_streaming_startup_clock_w`: 6.921328e-05
- `obs_raw_streaming_startup_sequential_w`: 1.247805e-04
- `obs_raw_streaming_startup_combinational_w`: 2.043497e-05
- `obs_raw_streaming_startup_total_a`: 5.956353e-05
- `obs_raw_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_steady_total_w`: 2.300480e-04
- `obs_raw_streaming_steady_internal_w`: 1.691277e-04
- `obs_raw_streaming_steady_switching_w`: 6.064801e-05
- `obs_raw_streaming_steady_leakage_w`: 2.723010e-07
- `obs_raw_streaming_steady_clock_w`: 6.921328e-05
- `obs_raw_streaming_steady_sequential_w`: 1.329967e-04
- `obs_raw_streaming_steady_combinational_w`: 2.783800e-05
- `obs_raw_streaming_steady_total_a`: 6.390222e-05
- `obs_raw_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_steady_unannotated_pins`: 0.000000e+00

Numbers only. No spec-compliance claim is made by this record; see
`sim/characterization-digital-activity-power.md` for what the family reads
as, and what it does not establish.

## How to reproduce

```sh
python3 sim/tb/digital-sta-power/activity.py capture
python3 sim/tb/digital-sta-power/run_sta.py --activity --liberty ff_n40C_3v60 --rc min --no-write
```

Records are append-only: a re-run mints a new stem. Needs `iverilog` 13.0+,
`openroad` on `PATH` and the gf180mcu PDK.

## Caveats

- **One corner** (ff_n40C_3v60, interconnect `min`).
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
