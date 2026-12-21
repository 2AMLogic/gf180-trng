---
record: 2026-12-21-digital-sta-activity-06
date: 2026-12-21T03:52:56Z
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
  - gf180mcu_fd_sc_mcu9t5v0__ss_n40C_3v00.lib (liberty corner ss_n40C_3v00, sha256:03238cd7c39382b10bd1ff526c37c9ac3c73cc92c01cd2c249cb86978bda9de3)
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
  process: ss
  voltage: 3.00 V (nominal 3.3 V, -9.1%)
  temperature: -40
  liberty: gf180mcu_fd_sc_mcu9t5v0__ss_n40C_3v00
  interconnect: max (OpenRCX rule deck)
  liberty_operating_conditions: nom_process 1, nom_temperature -40, nom_voltage 3 (read from the deck)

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
  spef_sha256: 047e278370408ad694c231782ee15995a21eeb6b9bcd92f0a9df363950259682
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
  path: sim/records/raw/2026-12-21-digital-sta-activity-06/
  files:
    - uniform.tcl  sha256:15bd83dc9107a4a3d2b593d2832ca11c5ea091ed7abf9dfea87303f0f7aa8060
    - uniform.log  sha256:aed7a0f6cbf3bfe63b818c398ac795dcb50c1b6ff11f113eaae61bc51bcee31f
    - observed.tcl  sha256:993c3674898dc96be0612b235b097eb8c55304d6476d1af537ec345eb71b16e8
    - observed.log  sha256:b0061367f17c7a70c5b77cd29144344d21c3bdd716dff7c848305fe17f9667b9
    - activity-manifest.json  sha256:690c287c53b91cea4abc4781d538af33b825b584375851a49754b5fe95812dea
wall_time: 8.9s
---

## Result

Power in the table is OpenSTA's `report_power` total for the named capture
window, at the 1 MHz clock, over this corner's SPEF. Internal, switching and
leakage are kept as separate columns; the same terms are the bullets below.

| workload | window | cycles | internal uW | switching uW | leakage uW | total uW | vs uniform | annotated / unannotated pins |
|---|---|---:|---:|---:|---:|---:|---:|---|
| uniform (0.25 tr/net/cycle) | -- | -- |    134.80 |     67.30 |      0.18 |    202.29 | 1.000 | n/a (global) |
| alarm-gated | reset | 8 |     91.96 |     32.07 |      0.18 |    124.21 | 0.614 | 5147 / 0 |
| alarm-gated | startup | 1040 |    101.33 |     39.33 |      0.18 |    140.84 | 0.696 | 5147 / 0 |
| alarm-gated | steady | 1024 |     98.89 |     37.11 |      0.18 |    136.19 | 0.673 | 5147 / 0 |
| backpressure | reset | 8 |     91.92 |     31.98 |      0.18 |    124.08 | 0.613 | 5147 / 0 |
| backpressure | startup | 1040 |    101.53 |     39.46 |      0.18 |    141.18 | 0.698 | 5147 / 0 |
| backpressure | steady | 1024 |    107.35 |     43.88 |      0.18 |    151.41 | 0.749 | 5147 / 0 |
| conditioned-streaming | reset | 8 |     91.95 |     32.05 |      0.18 |    124.17 | 0.614 | 5147 / 0 |
| conditioned-streaming | startup | 1040 |    101.77 |     39.67 |      0.18 |    141.63 | 0.700 | 5147 / 0 |
| conditioned-streaming | steady | 1024 |    107.46 |     44.02 |      0.18 |    151.66 | 0.750 | 5147 / 0 |
| disabled-clock-running | reset | 8 |     91.50 |     31.52 |      0.18 |    123.20 | 0.609 | 5147 / 0 |
| disabled-clock-running | startup | 1040 |     93.51 |     32.88 |      0.18 |    126.57 | 0.626 | 5147 / 0 |
| disabled-clock-running | steady | 1024 |     93.42 |     32.83 |      0.18 |    126.43 | 0.625 | 5147 / 0 |
| raw-streaming | reset | 8 |     91.88 |     32.18 |      0.18 |    124.23 | 0.614 | 5147 / 0 |
| raw-streaming | startup | 1040 |    101.83 |     40.05 |      0.18 |    142.06 | 0.702 | 5147 / 0 |
| raw-streaming | steady | 1024 |    107.67 |     44.49 |      0.18 |    152.35 | 0.753 | 5147 / 0 |

- `uniform_total_w`: 2.022885e-04
- `uniform_internal_w`: 1.348008e-04
- `uniform_switching_w`: 6.730497e-05
- `uniform_leakage_w`: 1.827390e-07
- `uniform_clock_w`: 4.538893e-05
- `uniform_sequential_w`: 1.051306e-04
- `uniform_combinational_w`: 5.176913e-05
- `uniform_total_a`: 6.742950e-05
- `obs_alarm_gated_reset_total_w`: 1.242067e-04
- `obs_alarm_gated_reset_internal_w`: 9.195722e-05
- `obs_alarm_gated_reset_switching_w`: 3.207233e-05
- `obs_alarm_gated_reset_leakage_w`: 1.770926e-07
- `obs_alarm_gated_reset_clock_w`: 4.538893e-05
- `obs_alarm_gated_reset_sequential_w`: 7.549339e-05
- `obs_alarm_gated_reset_combinational_w`: 3.324328e-06
- `obs_alarm_gated_reset_total_a`: 4.140223e-05
- `obs_alarm_gated_reset_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_reset_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_startup_total_w`: 1.408374e-04
- `obs_alarm_gated_startup_internal_w`: 1.013275e-04
- `obs_alarm_gated_startup_switching_w`: 3.932828e-05
- `obs_alarm_gated_startup_leakage_w`: 1.816961e-07
- `obs_alarm_gated_startup_clock_w`: 4.538893e-05
- `obs_alarm_gated_startup_sequential_w`: 8.317829e-05
- `obs_alarm_gated_startup_combinational_w`: 1.227024e-05
- `obs_alarm_gated_startup_total_a`: 4.694580e-05
- `obs_alarm_gated_startup_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_startup_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_steady_total_w`: 1.361876e-04
- `obs_alarm_gated_steady_internal_w`: 9.889248e-05
- `obs_alarm_gated_steady_switching_w`: 3.711374e-05
- `obs_alarm_gated_steady_leakage_w`: 1.813940e-07
- `obs_alarm_gated_steady_clock_w`: 4.538893e-05
- `obs_alarm_gated_steady_sequential_w`: 8.172145e-05
- `obs_alarm_gated_steady_combinational_w`: 9.077317e-06
- `obs_alarm_gated_steady_total_a`: 4.539587e-05
- `obs_alarm_gated_steady_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_steady_unannotated_pins`: 0.000000e+00
- `obs_backpressure_reset_total_w`: 1.240773e-04
- `obs_backpressure_reset_internal_w`: 9.191899e-05
- `obs_backpressure_reset_switching_w`: 3.198122e-05
- `obs_backpressure_reset_leakage_w`: 1.770926e-07
- `obs_backpressure_reset_clock_w`: 4.538893e-05
- `obs_backpressure_reset_sequential_w`: 7.548648e-05
- `obs_backpressure_reset_combinational_w`: 3.201906e-06
- `obs_backpressure_reset_total_a`: 4.135910e-05
- `obs_backpressure_reset_annotated_pins`: 5.147000e+03
- `obs_backpressure_reset_unannotated_pins`: 0.000000e+00
- `obs_backpressure_startup_total_w`: 1.411781e-04
- `obs_backpressure_startup_internal_w`: 1.015342e-04
- `obs_backpressure_startup_switching_w`: 3.946204e-05
- `obs_backpressure_startup_leakage_w`: 1.818443e-07
- `obs_backpressure_startup_clock_w`: 4.538893e-05
- `obs_backpressure_startup_sequential_w`: 8.326468e-05
- `obs_backpressure_startup_combinational_w`: 1.252442e-05
- `obs_backpressure_startup_total_a`: 4.705937e-05
- `obs_backpressure_startup_annotated_pins`: 5.147000e+03
- `obs_backpressure_startup_unannotated_pins`: 0.000000e+00
- `obs_backpressure_steady_total_w`: 1.514146e-04
- `obs_backpressure_steady_internal_w`: 1.073504e-04
- `obs_backpressure_steady_switching_w`: 4.388025e-05
- `obs_backpressure_steady_leakage_w`: 1.840024e-07
- `obs_backpressure_steady_clock_w`: 4.538893e-05
- `obs_backpressure_steady_sequential_w`: 8.871270e-05
- `obs_backpressure_steady_combinational_w`: 1.731300e-05
- `obs_backpressure_steady_total_a`: 5.047153e-05
- `obs_backpressure_steady_annotated_pins`: 5.147000e+03
- `obs_backpressure_steady_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_reset_total_w`: 1.241731e-04
- `obs_conditioned_streaming_reset_internal_w`: 9.194868e-05
- `obs_conditioned_streaming_reset_switching_w`: 3.204729e-05
- `obs_conditioned_streaming_reset_leakage_w`: 1.770926e-07
- `obs_conditioned_streaming_reset_clock_w`: 4.538893e-05
- `obs_conditioned_streaming_reset_sequential_w`: 7.549338e-05
- `obs_conditioned_streaming_reset_combinational_w`: 3.290774e-06
- `obs_conditioned_streaming_reset_total_a`: 4.139103e-05
- `obs_conditioned_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_startup_total_w`: 1.416275e-04
- `obs_conditioned_streaming_startup_internal_w`: 1.017738e-04
- `obs_conditioned_streaming_startup_switching_w`: 3.967218e-05
- `obs_conditioned_streaming_startup_leakage_w`: 1.815581e-07
- `obs_conditioned_streaming_startup_clock_w`: 4.538893e-05
- `obs_conditioned_streaming_startup_sequential_w`: 8.347946e-05
- `obs_conditioned_streaming_startup_combinational_w`: 1.275911e-05
- `obs_conditioned_streaming_startup_total_a`: 4.720917e-05
- `obs_conditioned_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_steady_total_w`: 1.516648e-04
- `obs_conditioned_streaming_steady_internal_w`: 1.074609e-04
- `obs_conditioned_streaming_steady_switching_w`: 4.402052e-05
- `obs_conditioned_streaming_steady_leakage_w`: 1.833469e-07
- `obs_conditioned_streaming_steady_clock_w`: 4.538893e-05
- `obs_conditioned_streaming_steady_sequential_w`: 8.873949e-05
- `obs_conditioned_streaming_steady_combinational_w`: 1.753631e-05
- `obs_conditioned_streaming_steady_total_a`: 5.055493e-05
- `obs_conditioned_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_steady_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_reset_total_w`: 1.232026e-04
- `obs_disabled_clock_running_reset_internal_w`: 9.150126e-05
- `obs_disabled_clock_running_reset_switching_w`: 3.152420e-05
- `obs_disabled_clock_running_reset_leakage_w`: 1.770926e-07
- `obs_disabled_clock_running_reset_clock_w`: 4.538893e-05
- `obs_disabled_clock_running_reset_sequential_w`: 7.545891e-05
- `obs_disabled_clock_running_reset_combinational_w`: 2.354735e-06
- `obs_disabled_clock_running_reset_total_a`: 4.106753e-05
- `obs_disabled_clock_running_reset_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_reset_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_startup_total_w`: 1.265672e-04
- `obs_disabled_clock_running_startup_internal_w`: 9.350840e-05
- `obs_disabled_clock_running_startup_switching_w`: 3.287958e-05
- `obs_disabled_clock_running_startup_leakage_w`: 1.792594e-07
- `obs_disabled_clock_running_startup_clock_w`: 4.538893e-05
- `obs_disabled_clock_running_startup_sequential_w`: 7.666716e-05
- `obs_disabled_clock_running_startup_combinational_w`: 4.511171e-06
- `obs_disabled_clock_running_startup_total_a`: 4.218907e-05
- `obs_disabled_clock_running_startup_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_startup_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_steady_total_w`: 1.264287e-04
- `obs_disabled_clock_running_steady_internal_w`: 9.341610e-05
- `obs_disabled_clock_running_steady_switching_w`: 3.283333e-05
- `obs_disabled_clock_running_steady_leakage_w`: 1.792588e-07
- `obs_disabled_clock_running_steady_clock_w`: 4.538893e-05
- `obs_disabled_clock_running_steady_sequential_w`: 7.670604e-05
- `obs_disabled_clock_running_steady_combinational_w`: 4.333765e-06
- `obs_disabled_clock_running_steady_total_a`: 4.214290e-05
- `obs_disabled_clock_running_steady_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_steady_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_reset_total_w`: 1.242335e-04
- `obs_raw_streaming_reset_internal_w`: 9.188135e-05
- `obs_raw_streaming_reset_switching_w`: 3.217506e-05
- `obs_raw_streaming_reset_leakage_w`: 1.770926e-07
- `obs_raw_streaming_reset_clock_w`: 4.538893e-05
- `obs_raw_streaming_reset_sequential_w`: 7.549134e-05
- `obs_raw_streaming_reset_combinational_w`: 3.353247e-06
- `obs_raw_streaming_reset_total_a`: 4.141117e-05
- `obs_raw_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_startup_total_w`: 1.420627e-04
- `obs_raw_streaming_startup_internal_w`: 1.018338e-04
- `obs_raw_streaming_startup_switching_w`: 4.004730e-05
- `obs_raw_streaming_startup_leakage_w`: 1.815729e-07
- `obs_raw_streaming_startup_clock_w`: 4.538893e-05
- `obs_raw_streaming_startup_sequential_w`: 8.330721e-05
- `obs_raw_streaming_startup_combinational_w`: 1.336655e-05
- `obs_raw_streaming_startup_total_a`: 4.735423e-05
- `obs_raw_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_steady_total_w`: 1.523495e-04
- `obs_raw_streaming_steady_internal_w`: 1.076730e-04
- `obs_raw_streaming_steady_switching_w`: 4.449261e-05
- `obs_raw_streaming_steady_leakage_w`: 1.839049e-07
- `obs_raw_streaming_steady_clock_w`: 4.538893e-05
- `obs_raw_streaming_steady_sequential_w`: 8.870415e-05
- `obs_raw_streaming_steady_combinational_w`: 1.825638e-05
- `obs_raw_streaming_steady_total_a`: 5.078317e-05
- `obs_raw_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_steady_unannotated_pins`: 0.000000e+00

Numbers only. No spec-compliance claim is made by this record; see
`sim/characterization-digital-activity-power.md` for what the family reads
as, and what it does not establish.

## How to reproduce

```sh
python3 sim/tb/digital-sta-power/activity.py capture
python3 sim/tb/digital-sta-power/run_sta.py --activity --liberty ss_n40C_3v00 --rc max --no-write
```

Records are append-only: a re-run mints a new stem. Needs `iverilog` 13.0+,
`openroad` on `PATH` and the gf180mcu PDK.

## Caveats

- **One corner** (ss_n40C_3v00, interconnect `max`).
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
