---
record: 2026-12-21-digital-sta-activity-02
date: 2026-12-21T03:52:20Z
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
  - gf180mcu_fd_sc_mcu9t5v0__ss_125C_3v00.lib (liberty corner ss_125C_3v00, sha256:d83917f827021eadb159f6011905bf20de632533b2953abba89266a88c2b24af)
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
  process: ss
  voltage: 3.00 V (nominal 3.3 V, -9.1%)
  temperature: 125
  liberty: gf180mcu_fd_sc_mcu9t5v0__ss_125C_3v00
  interconnect: nom (OpenRCX rule deck)
  liberty_operating_conditions: nom_process 1, nom_temperature 125, nom_voltage 3 (read from the deck)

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
  spef_sha256: e896a059cefd456e087c5ff41bc80608b7b165a80ae37658149343ce71313499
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
  path: sim/records/raw/2026-12-21-digital-sta-activity-02/
  files:
    - uniform.tcl  sha256:d854c8f1b420446657e546806a16ef100104759f6059563c0fc6e109b551c7ca
    - uniform.log  sha256:02a44bf42cd478f29b872d98ac4683887f88b512506eb087486313bc3809a3e9
    - observed.tcl  sha256:d6d02d9b4142eadae202fa076920c391a912aeef0273418705399ae92c64ac6d
    - observed.log  sha256:f514860accfbb6c48351687ae6ef4e692c18bf03287274eb786dd06effc7a888
    - activity-manifest.json  sha256:690c287c53b91cea4abc4781d538af33b825b584375851a49754b5fe95812dea
wall_time: 9.0s
---

## Result

Power in the table is OpenSTA's `report_power` total for the named capture
window, at the 1 MHz clock, over this corner's SPEF. Internal, switching and
leakage are kept as separate columns; the same terms are the bullets below.

| workload | window | cycles | internal uW | switching uW | leakage uW | total uW | vs uniform | annotated / unannotated pins |
|---|---|---:|---:|---:|---:|---:|---:|---|
| uniform (0.25 tr/net/cycle) | -- | -- |    145.23 |     66.09 |      2.42 |    213.74 | 1.000 | n/a (global) |
| alarm-gated | reset | 8 |     97.90 |     31.58 |      2.41 |    131.89 | 0.617 | 5147 / 0 |
| alarm-gated | startup | 1040 |    108.28 |     38.78 |      2.42 |    149.48 | 0.699 | 5147 / 0 |
| alarm-gated | steady | 1024 |    105.58 |     36.58 |      2.42 |    144.58 | 0.676 | 5147 / 0 |
| backpressure | reset | 8 |     97.86 |     31.49 |      2.41 |    131.76 | 0.616 | 5147 / 0 |
| backpressure | startup | 1040 |    108.51 |     38.92 |      2.42 |    149.85 | 0.701 | 5147 / 0 |
| backpressure | steady | 1024 |    114.93 |     43.28 |      2.42 |    160.62 | 0.751 | 5147 / 0 |
| conditioned-streaming | reset | 8 |     97.89 |     31.55 |      2.41 |    131.86 | 0.617 | 5147 / 0 |
| conditioned-streaming | startup | 1040 |    108.77 |     39.12 |      2.42 |    150.31 | 0.703 | 5147 / 0 |
| conditioned-streaming | steady | 1024 |    115.05 |     43.41 |      2.42 |    160.88 | 0.753 | 5147 / 0 |
| disabled-clock-running | reset | 8 |     97.39 |     31.04 |      2.41 |    130.84 | 0.612 | 5147 / 0 |
| disabled-clock-running | startup | 1040 |     99.67 |     32.42 |      2.41 |    134.50 | 0.629 | 5147 / 0 |
| disabled-clock-running | steady | 1024 |     99.57 |     32.37 |      2.41 |    134.35 | 0.629 | 5147 / 0 |
| raw-streaming | reset | 8 |     97.82 |     31.68 |      2.41 |    131.91 | 0.617 | 5147 / 0 |
| raw-streaming | startup | 1040 |    108.85 |     39.48 |      2.42 |    150.75 | 0.705 | 5147 / 0 |
| raw-streaming | steady | 1024 |    115.29 |     43.87 |      2.42 |    161.58 | 0.756 | 5147 / 0 |

- `uniform_total_w`: 2.137427e-04
- `uniform_internal_w`: 1.452309e-04
- `uniform_switching_w`: 6.609241e-05
- `uniform_leakage_w`: 2.419391e-06
- `uniform_clock_w`: 4.856260e-05
- `uniform_sequential_w`: 1.107617e-04
- `uniform_combinational_w`: 5.441858e-05
- `uniform_total_a`: 7.124757e-05
- `obs_alarm_gated_reset_total_w`: 1.318900e-04
- `obs_alarm_gated_reset_internal_w`: 9.790131e-05
- `obs_alarm_gated_reset_switching_w`: 3.157930e-05
- `obs_alarm_gated_reset_leakage_w`: 2.409353e-06
- `obs_alarm_gated_reset_clock_w`: 4.856260e-05
- `obs_alarm_gated_reset_sequential_w`: 7.948183e-05
- `obs_alarm_gated_reset_combinational_w`: 3.845596e-06
- `obs_alarm_gated_reset_total_a`: 4.396333e-05
- `obs_alarm_gated_reset_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_reset_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_startup_total_w`: 1.494843e-04
- `obs_alarm_gated_startup_internal_w`: 1.082825e-04
- `obs_alarm_gated_startup_switching_w`: 3.878352e-05
- `obs_alarm_gated_startup_leakage_w`: 2.418357e-06
- `obs_alarm_gated_startup_clock_w`: 4.856260e-05
- `obs_alarm_gated_startup_sequential_w`: 8.747484e-05
- `obs_alarm_gated_startup_combinational_w`: 1.344689e-05
- `obs_alarm_gated_startup_total_a`: 4.982810e-05
- `obs_alarm_gated_startup_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_startup_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_steady_total_w`: 1.445796e-04
- `obs_alarm_gated_steady_internal_w`: 1.055775e-04
- `obs_alarm_gated_steady_switching_w`: 3.658409e-05
- `obs_alarm_gated_steady_leakage_w`: 2.418027e-06
- `obs_alarm_gated_steady_clock_w`: 4.856260e-05
- `obs_alarm_gated_steady_sequential_w`: 8.594453e-05
- `obs_alarm_gated_steady_combinational_w`: 1.007249e-05
- `obs_alarm_gated_steady_total_a`: 4.819320e-05
- `obs_alarm_gated_steady_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_steady_unannotated_pins`: 0.000000e+00
- `obs_backpressure_reset_total_w`: 1.317593e-04
- `obs_backpressure_reset_internal_w`: 9.786165e-05
- `obs_backpressure_reset_switching_w`: 3.148826e-05
- `obs_backpressure_reset_leakage_w`: 2.409353e-06
- `obs_backpressure_reset_clock_w`: 4.856260e-05
- `obs_backpressure_reset_sequential_w`: 7.947447e-05
- `obs_backpressure_reset_combinational_w`: 3.722243e-06
- `obs_backpressure_reset_total_a`: 4.391977e-05
- `obs_backpressure_reset_annotated_pins`: 5.147000e+03
- `obs_backpressure_reset_unannotated_pins`: 0.000000e+00
- `obs_backpressure_startup_total_w`: 1.498471e-04
- `obs_backpressure_startup_internal_w`: 1.085128e-04
- `obs_backpressure_startup_switching_w`: 3.891575e-05
- `obs_backpressure_startup_leakage_w`: 2.418510e-06
- `obs_backpressure_startup_clock_w`: 4.856260e-05
- `obs_backpressure_startup_sequential_w`: 8.756740e-05
- `obs_backpressure_startup_combinational_w`: 1.371708e-05
- `obs_backpressure_startup_total_a`: 4.994903e-05
- `obs_backpressure_startup_annotated_pins`: 5.147000e+03
- `obs_backpressure_startup_unannotated_pins`: 0.000000e+00
- `obs_backpressure_steady_total_w`: 1.606240e-04
- `obs_backpressure_steady_internal_w`: 1.149258e-04
- `obs_backpressure_steady_switching_w`: 4.327630e-05
- `obs_backpressure_steady_leakage_w`: 2.421941e-06
- `obs_backpressure_steady_clock_w`: 4.856260e-05
- `obs_backpressure_steady_sequential_w`: 9.330181e-05
- `obs_backpressure_steady_combinational_w`: 1.875962e-05
- `obs_backpressure_steady_total_a`: 5.354133e-05
- `obs_backpressure_steady_annotated_pins`: 5.147000e+03
- `obs_backpressure_steady_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_reset_total_w`: 1.318566e-04
- `obs_conditioned_streaming_reset_internal_w`: 9.789263e-05
- `obs_conditioned_streaming_reset_switching_w`: 3.155463e-05
- `obs_conditioned_streaming_reset_leakage_w`: 2.409353e-06
- `obs_conditioned_streaming_reset_clock_w`: 4.856260e-05
- `obs_conditioned_streaming_reset_sequential_w`: 7.948183e-05
- `obs_conditioned_streaming_reset_combinational_w`: 3.812237e-06
- `obs_conditioned_streaming_reset_total_a`: 4.395220e-05
- `obs_conditioned_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_startup_total_w`: 1.503134e-04
- `obs_conditioned_streaming_startup_internal_w`: 1.087729e-04
- `obs_conditioned_streaming_startup_switching_w`: 3.912249e-05
- `obs_conditioned_streaming_startup_leakage_w`: 2.417995e-06
- `obs_conditioned_streaming_startup_clock_w`: 4.856260e-05
- `obs_conditioned_streaming_startup_sequential_w`: 8.778399e-05
- `obs_conditioned_streaming_startup_combinational_w`: 1.396676e-05
- `obs_conditioned_streaming_startup_total_a`: 5.010447e-05
- `obs_conditioned_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_steady_total_w`: 1.608787e-04
- `obs_conditioned_streaming_steady_internal_w`: 1.150453e-04
- `obs_conditioned_streaming_steady_switching_w`: 4.341279e-05
- `obs_conditioned_streaming_steady_leakage_w`: 2.420674e-06
- `obs_conditioned_streaming_steady_clock_w`: 4.856260e-05
- `obs_conditioned_streaming_steady_sequential_w`: 9.332297e-05
- `obs_conditioned_streaming_steady_combinational_w`: 1.899320e-05
- `obs_conditioned_streaming_steady_total_a`: 5.362623e-05
- `obs_conditioned_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_steady_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_reset_total_w`: 1.308437e-04
- `obs_disabled_clock_running_reset_internal_w`: 9.739414e-05
- `obs_disabled_clock_running_reset_switching_w`: 3.104024e-05
- `obs_disabled_clock_running_reset_leakage_w`: 2.409353e-06
- `obs_disabled_clock_running_reset_clock_w`: 4.856260e-05
- `obs_disabled_clock_running_reset_sequential_w`: 7.944446e-05
- `obs_disabled_clock_running_reset_combinational_w`: 2.836699e-06
- `obs_disabled_clock_running_reset_total_a`: 4.361457e-05
- `obs_disabled_clock_running_reset_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_reset_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_startup_total_w`: 1.344988e-04
- `obs_disabled_clock_running_startup_internal_w`: 9.966908e-05
- `obs_disabled_clock_running_startup_switching_w`: 3.241533e-05
- `obs_disabled_clock_running_startup_leakage_w`: 2.414401e-06
- `obs_disabled_clock_running_startup_clock_w`: 4.856260e-05
- `obs_disabled_clock_running_startup_sequential_w`: 8.069805e-05
- `obs_disabled_clock_running_startup_combinational_w`: 5.238178e-06
- `obs_disabled_clock_running_startup_total_a`: 4.483293e-05
- `obs_disabled_clock_running_startup_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_startup_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_steady_total_w`: 1.343499e-04
- `obs_disabled_clock_running_steady_internal_w`: 9.956562e-05
- `obs_disabled_clock_running_steady_switching_w`: 3.236993e-05
- `obs_disabled_clock_running_steady_leakage_w`: 2.414401e-06
- `obs_disabled_clock_running_steady_clock_w`: 4.856260e-05
- `obs_disabled_clock_running_steady_sequential_w`: 8.073694e-05
- `obs_disabled_clock_running_steady_combinational_w`: 5.050435e-06
- `obs_disabled_clock_running_steady_total_a`: 4.478330e-05
- `obs_disabled_clock_running_steady_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_steady_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_reset_total_w`: 1.319111e-04
- `obs_raw_streaming_reset_internal_w`: 9.782038e-05
- `obs_raw_streaming_reset_switching_w`: 3.168133e-05
- `obs_raw_streaming_reset_leakage_w`: 2.409353e-06
- `obs_raw_streaming_reset_clock_w`: 4.856260e-05
- `obs_raw_streaming_reset_sequential_w`: 7.947938e-05
- `obs_raw_streaming_reset_combinational_w`: 3.869112e-06
- `obs_raw_streaming_reset_total_a`: 4.397037e-05
- `obs_raw_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_startup_total_w`: 1.507482e-04
- `obs_raw_streaming_startup_internal_w`: 1.088473e-04
- `obs_raw_streaming_startup_switching_w`: 3.948295e-05
- `obs_raw_streaming_startup_leakage_w`: 2.417965e-06
- `obs_raw_streaming_startup_clock_w`: 4.856260e-05
- `obs_raw_streaming_startup_sequential_w`: 8.760924e-05
- `obs_raw_streaming_startup_combinational_w`: 1.457643e-05
- `obs_raw_streaming_startup_total_a`: 5.024940e-05
- `obs_raw_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_steady_total_w`: 1.615785e-04
- `obs_raw_streaming_steady_internal_w`: 1.152854e-04
- `obs_raw_streaming_steady_switching_w`: 4.387165e-05
- `obs_raw_streaming_steady_leakage_w`: 2.421450e-06
- `obs_raw_streaming_steady_clock_w`: 4.856260e-05
- `obs_raw_streaming_steady_sequential_w`: 9.329050e-05
- `obs_raw_streaming_steady_combinational_w`: 1.972533e-05
- `obs_raw_streaming_steady_total_a`: 5.385950e-05
- `obs_raw_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_steady_unannotated_pins`: 0.000000e+00

Numbers only. No spec-compliance claim is made by this record; see
`sim/characterization-digital-activity-power.md` for what the family reads
as, and what it does not establish.

## How to reproduce

```sh
python3 sim/tb/digital-sta-power/activity.py capture
python3 sim/tb/digital-sta-power/run_sta.py --activity --liberty ss_125C_3v00 --rc nom --no-write
```

Records are append-only: a re-run mints a new stem. Needs `iverilog` 13.0+,
`openroad` on `PATH` and the gf180mcu PDK.

## Caveats

- **One corner** (ss_125C_3v00, interconnect `nom`).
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
