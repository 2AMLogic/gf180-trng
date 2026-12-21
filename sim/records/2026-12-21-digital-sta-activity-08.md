---
record: 2026-12-21-digital-sta-activity-08
date: 2026-12-21T03:53:14Z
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
  - rules.openrcx.gf180mcuD.nom (OpenRCX interconnect corner nom, sha256:d83a04ea28af9b74a097fb479bbab9ed52859a1e3428b33d3151cb5afae62ddf)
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
  interconnect: nom (OpenRCX rule deck)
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
  spef_sha256: 8e01660aeb8a18986f28d6af5a028559e4ef3b4497afc682654f24fc260b36db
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
  path: sim/records/raw/2026-12-21-digital-sta-activity-08/
  files:
    - uniform.tcl  sha256:be6e9ed8ce542863b7b6e22463d931f273732fb143c3822edb89276d0d3f39be
    - uniform.log  sha256:9b6ef35c7d8fc1439d9476f75b8831bdcdc67cf42dd1167a9f4e9f1a6f487a36
    - observed.tcl  sha256:0770636ee47e0e9114186cdca462bd027ae650129e349e3c1fa2791782739c37
    - observed.log  sha256:750f9217ede9d7f48bf5abdd86e79c05253208f679d2561047c8a2ff1a414c4a
    - activity-manifest.json  sha256:690c287c53b91cea4abc4781d538af33b825b584375851a49754b5fe95812dea
wall_time: 9.3s
---

## Result

Power in the table is OpenSTA's `report_power` total for the named capture
window, at the 1 MHz clock, over this corner's SPEF. Internal, switching and
leakage are kept as separate columns; the same terms are the bullets below.

| workload | window | cycles | internal uW | switching uW | leakage uW | total uW | vs uniform | annotated / unannotated pins |
|---|---|---:|---:|---:|---:|---:|---:|---|
| uniform (0.25 tr/net/cycle) | -- | -- |    174.72 |     79.12 |      0.23 |    254.08 | 1.000 | n/a (global) |
| alarm-gated | reset | 8 |    117.43 |     37.86 |      0.22 |    155.51 | 0.612 | 5147 / 0 |
| alarm-gated | startup | 1040 |    129.97 |     46.47 |      0.23 |    176.67 | 0.695 | 5147 / 0 |
| alarm-gated | steady | 1024 |    126.69 |     43.85 |      0.23 |    170.76 | 0.672 | 5147 / 0 |
| backpressure | reset | 8 |    117.38 |     37.75 |      0.22 |    155.35 | 0.611 | 5147 / 0 |
| backpressure | startup | 1040 |    130.24 |     46.63 |      0.23 |    177.10 | 0.697 | 5147 / 0 |
| backpressure | steady | 1024 |    137.99 |     51.84 |      0.23 |    190.06 | 0.748 | 5147 / 0 |
| conditioned-streaming | reset | 8 |    117.42 |     37.83 |      0.22 |    155.47 | 0.612 | 5147 / 0 |
| conditioned-streaming | startup | 1040 |    130.56 |     46.88 |      0.23 |    177.67 | 0.699 | 5147 / 0 |
| conditioned-streaming | steady | 1024 |    138.13 |     52.00 |      0.23 |    190.37 | 0.749 | 5147 / 0 |
| disabled-clock-running | reset | 8 |    116.80 |     37.22 |      0.22 |    154.23 | 0.607 | 5147 / 0 |
| disabled-clock-running | startup | 1040 |    119.58 |     38.86 |      0.22 |    158.65 | 0.624 | 5147 / 0 |
| disabled-clock-running | steady | 1024 |    119.45 |     38.80 |      0.22 |    158.48 | 0.624 | 5147 / 0 |
| raw-streaming | reset | 8 |    117.33 |     37.98 |      0.22 |    155.53 | 0.612 | 5147 / 0 |
| raw-streaming | startup | 1040 |    130.65 |     47.31 |      0.23 |    178.19 | 0.701 | 5147 / 0 |
| raw-streaming | steady | 1024 |    138.42 |     52.55 |      0.23 |    191.21 | 0.753 | 5147 / 0 |

- `uniform_total_w`: 2.540777e-04
- `uniform_internal_w`: 1.747209e-04
- `uniform_switching_w`: 7.912479e-05
- `uniform_leakage_w`: 2.320065e-07
- `uniform_clock_w`: 5.730709e-05
- `uniform_sequential_w`: 1.316301e-04
- `uniform_combinational_w`: 6.514050e-05
- `uniform_total_a`: 7.699324e-05
- `obs_alarm_gated_reset_total_w`: 1.555102e-04
- `obs_alarm_gated_reset_internal_w`: 1.174266e-04
- `obs_alarm_gated_reset_switching_w`: 3.786289e-05
- `obs_alarm_gated_reset_leakage_w`: 2.207167e-07
- `obs_alarm_gated_reset_clock_w`: 5.730709e-05
- `obs_alarm_gated_reset_sequential_w`: 9.410907e-05
- `obs_alarm_gated_reset_combinational_w`: 4.094055e-06
- `obs_alarm_gated_reset_total_a`: 4.712430e-05
- `obs_alarm_gated_reset_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_reset_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_startup_total_w`: 1.766687e-04
- `obs_alarm_gated_startup_internal_w`: 1.299667e-04
- `obs_alarm_gated_startup_switching_w`: 4.647322e-05
- `obs_alarm_gated_startup_leakage_w`: 2.287447e-07
- `obs_alarm_gated_startup_clock_w`: 5.730709e-05
- `obs_alarm_gated_startup_sequential_w`: 1.037014e-04
- `obs_alarm_gated_startup_combinational_w`: 1.566007e-05
- `obs_alarm_gated_startup_total_a`: 5.353597e-05
- `obs_alarm_gated_startup_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_startup_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_steady_total_w`: 1.707650e-04
- `obs_alarm_gated_steady_internal_w`: 1.266870e-04
- `obs_alarm_gated_steady_switching_w`: 4.384958e-05
- `obs_alarm_gated_steady_leakage_w`: 2.283718e-07
- `obs_alarm_gated_steady_clock_w`: 5.730709e-05
- `obs_alarm_gated_steady_sequential_w`: 1.018672e-04
- `obs_alarm_gated_steady_combinational_w`: 1.159062e-05
- `obs_alarm_gated_steady_total_a`: 5.174697e-05
- `obs_alarm_gated_steady_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_steady_unannotated_pins`: 0.000000e+00
- `obs_backpressure_reset_total_w`: 1.553528e-04
- `obs_backpressure_reset_internal_w`: 1.173773e-04
- `obs_backpressure_reset_switching_w`: 3.775476e-05
- `obs_backpressure_reset_leakage_w`: 2.207167e-07
- `obs_backpressure_reset_clock_w`: 5.730709e-05
- `obs_backpressure_reset_sequential_w`: 9.410040e-05
- `obs_backpressure_reset_combinational_w`: 3.945256e-06
- `obs_backpressure_reset_total_a`: 4.707661e-05
- `obs_backpressure_reset_annotated_pins`: 5.147000e+03
- `obs_backpressure_reset_unannotated_pins`: 0.000000e+00
- `obs_backpressure_startup_total_w`: 1.771041e-04
- `obs_backpressure_startup_internal_w`: 1.302437e-04
- `obs_backpressure_startup_switching_w`: 4.663133e-05
- `obs_backpressure_startup_leakage_w`: 2.290420e-07
- `obs_backpressure_startup_clock_w`: 5.730709e-05
- `obs_backpressure_startup_sequential_w`: 1.038120e-04
- `obs_backpressure_startup_combinational_w`: 1.598498e-05
- `obs_backpressure_startup_total_a`: 5.366791e-05
- `obs_backpressure_startup_annotated_pins`: 5.147000e+03
- `obs_backpressure_startup_unannotated_pins`: 0.000000e+00
- `obs_backpressure_steady_total_w`: 1.900616e-04
- `obs_backpressure_steady_internal_w`: 1.379886e-04
- `obs_backpressure_steady_switching_w`: 5.183947e-05
- `obs_backpressure_steady_leakage_w`: 2.335379e-07
- `obs_backpressure_steady_clock_w`: 5.730709e-05
- `obs_backpressure_steady_sequential_w`: 1.107030e-04
- `obs_backpressure_steady_combinational_w`: 2.205130e-05
- `obs_backpressure_steady_total_a`: 5.759442e-05
- `obs_backpressure_steady_annotated_pins`: 5.147000e+03
- `obs_backpressure_steady_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_reset_total_w`: 1.554695e-04
- `obs_conditioned_streaming_reset_internal_w`: 1.174152e-04
- `obs_conditioned_streaming_reset_switching_w`: 3.783351e-05
- `obs_conditioned_streaming_reset_leakage_w`: 2.207167e-07
- `obs_conditioned_streaming_reset_clock_w`: 5.730709e-05
- `obs_conditioned_streaming_reset_sequential_w`: 9.410906e-05
- `obs_conditioned_streaming_reset_combinational_w`: 4.053317e-06
- `obs_conditioned_streaming_reset_total_a`: 4.711197e-05
- `obs_conditioned_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_startup_total_w`: 1.776675e-04
- `obs_conditioned_streaming_startup_internal_w`: 1.305602e-04
- `obs_conditioned_streaming_startup_switching_w`: 4.687894e-05
- `obs_conditioned_streaming_startup_leakage_w`: 2.283741e-07
- `obs_conditioned_streaming_startup_clock_w`: 5.730709e-05
- `obs_conditioned_streaming_startup_sequential_w`: 1.040733e-04
- `obs_conditioned_streaming_startup_combinational_w`: 1.628699e-05
- `obs_conditioned_streaming_startup_total_a`: 5.383864e-05
- `obs_conditioned_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_steady_total_w`: 1.903689e-04
- `obs_conditioned_streaming_steady_internal_w`: 1.381336e-04
- `obs_conditioned_streaming_steady_switching_w`: 5.200293e-05
- `obs_conditioned_streaming_steady_leakage_w`: 2.323387e-07
- `obs_conditioned_streaming_steady_clock_w`: 5.730709e-05
- `obs_conditioned_streaming_steady_sequential_w`: 1.107300e-04
- `obs_conditioned_streaming_steady_combinational_w`: 2.233181e-05
- `obs_conditioned_streaming_steady_total_a`: 5.768755e-05
- `obs_conditioned_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_steady_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_reset_total_w`: 1.542343e-04
- `obs_disabled_clock_running_reset_internal_w`: 1.167966e-04
- `obs_disabled_clock_running_reset_switching_w`: 3.721701e-05
- `obs_disabled_clock_running_reset_leakage_w`: 2.207167e-07
- `obs_disabled_clock_running_reset_clock_w`: 5.730709e-05
- `obs_disabled_clock_running_reset_sequential_w`: 9.406418e-05
- `obs_disabled_clock_running_reset_combinational_w`: 2.863019e-06
- `obs_disabled_clock_running_reset_total_a`: 4.673767e-05
- `obs_disabled_clock_running_reset_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_reset_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_startup_total_w`: 1.586544e-04
- `obs_disabled_clock_running_startup_internal_w`: 1.195752e-04
- `obs_disabled_clock_running_startup_switching_w`: 3.885517e-05
- `obs_disabled_clock_running_startup_leakage_w`: 2.240820e-07
- `obs_disabled_clock_running_startup_clock_w`: 5.730709e-05
- `obs_disabled_clock_running_startup_sequential_w`: 9.557539e-05
- `obs_disabled_clock_running_startup_combinational_w`: 5.771928e-06
- `obs_disabled_clock_running_startup_total_a`: 4.807709e-05
- `obs_disabled_clock_running_startup_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_startup_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_steady_total_w`: 1.584767e-04
- `obs_disabled_clock_running_steady_internal_w`: 1.194515e-04
- `obs_disabled_clock_running_steady_switching_w`: 3.880105e-05
- `obs_disabled_clock_running_steady_leakage_w`: 2.240825e-07
- `obs_disabled_clock_running_steady_clock_w`: 5.730709e-05
- `obs_disabled_clock_running_steady_sequential_w`: 9.562187e-05
- `obs_disabled_clock_running_steady_combinational_w`: 5.547704e-06
- `obs_disabled_clock_running_steady_total_a`: 4.802324e-05
- `obs_disabled_clock_running_steady_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_steady_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_reset_total_w`: 1.555289e-04
- `obs_raw_streaming_reset_internal_w`: 1.173254e-04
- `obs_raw_streaming_reset_switching_w`: 3.798281e-05
- `obs_raw_streaming_reset_leakage_w`: 2.207167e-07
- `obs_raw_streaming_reset_clock_w`: 5.730709e-05
- `obs_raw_streaming_reset_sequential_w`: 9.410590e-05
- `obs_raw_streaming_reset_combinational_w`: 4.115936e-06
- `obs_raw_streaming_reset_total_a`: 4.712997e-05
- `obs_raw_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_startup_total_w`: 1.781927e-04
- `obs_raw_streaming_startup_internal_w`: 1.306536e-04
- `obs_raw_streaming_startup_switching_w`: 4.731054e-05
- `obs_raw_streaming_startup_leakage_w`: 2.285392e-07
- `obs_raw_streaming_startup_clock_w`: 5.730709e-05
- `obs_raw_streaming_startup_sequential_w`: 1.038623e-04
- `obs_raw_streaming_startup_combinational_w`: 1.702323e-05
- `obs_raw_streaming_startup_total_a`: 5.399779e-05
- `obs_raw_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_steady_total_w`: 1.912097e-04
- `obs_raw_streaming_steady_internal_w`: 1.384248e-04
- `obs_raw_streaming_steady_switching_w`: 5.255155e-05
- `obs_raw_streaming_steady_leakage_w`: 2.333270e-07
- `obs_raw_streaming_steady_clock_w`: 5.730709e-05
- `obs_raw_streaming_steady_sequential_w`: 1.106898e-04
- `obs_raw_streaming_steady_combinational_w`: 2.321271e-05
- `obs_raw_streaming_steady_total_a`: 5.794233e-05
- `obs_raw_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_steady_unannotated_pins`: 0.000000e+00

Numbers only. No spec-compliance claim is made by this record; see
`sim/characterization-digital-activity-power.md` for what the family reads
as, and what it does not establish.

## How to reproduce

```sh
python3 sim/tb/digital-sta-power/activity.py capture
python3 sim/tb/digital-sta-power/run_sta.py --activity --liberty tt_025C_3v30 --rc nom --no-write
```

Records are append-only: a re-run mints a new stem. Needs `iverilog` 13.0+,
`openroad` on `PATH` and the gf180mcu PDK.

## Caveats

- **One corner** (tt_025C_3v30, interconnect `nom`).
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
