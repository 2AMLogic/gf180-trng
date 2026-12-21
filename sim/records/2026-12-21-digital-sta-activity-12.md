---
record: 2026-12-21-digital-sta-activity-12
date: 2026-12-21T03:53:51Z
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
  - rules.openrcx.gf180mcuD.max (OpenRCX interconnect corner max, sha256:0ee103cf2108f2fd945087551b6dd1eaf4ee55af60571de2983878c8a271515f)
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
  interconnect: max (OpenRCX rule deck)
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
  spef_sha256: ea9a08f00c72764cd1d3793355e81816ae382376191eb04005d13cdbbe67daf8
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
  path: sim/records/raw/2026-12-21-digital-sta-activity-12/
  files:
    - uniform.tcl  sha256:631adeac32d57a2eac0ac14886e0148deb7612682d0f300e2ab95ac2f4081cb2
    - uniform.log  sha256:0434b9e8abf340638ee48fe9c6680088405781fceb87f9836252e48ded413746
    - observed.tcl  sha256:ca539d6346ece9c238c3f5a84a8e0ff3bcfc6531e78c23b9766c6bb47ee7cb80
    - observed.log  sha256:cc43bdedb7138e4e67114fd66663d7b8aba563302e6850cedd62c903ba1fe55d
    - activity-manifest.json  sha256:690c287c53b91cea4abc4781d538af33b825b584375851a49754b5fe95812dea
wall_time: 9.0s
---

## Result

Power in the table is OpenSTA's `report_power` total for the named capture
window, at the 1 MHz clock, over this corner's SPEF. Internal, switching and
leakage are kept as separate columns; the same terms are the bullets below.

| workload | window | cycles | internal uW | switching uW | leakage uW | total uW | vs uniform | annotated / unannotated pins |
|---|---|---:|---:|---:|---:|---:|---:|---|
| uniform (0.25 tr/net/cycle) | -- | -- |    236.97 |     98.60 |      8.06 |    343.63 | 1.000 | n/a (global) |
| alarm-gated | reset | 8 |    156.99 |     47.10 |      7.47 |    211.56 | 0.616 | 5147 / 0 |
| alarm-gated | startup | 1040 |    174.53 |     57.76 |      8.14 |    240.42 | 0.700 | 5147 / 0 |
| alarm-gated | steady | 1024 |    169.90 |     54.51 |      8.12 |    232.53 | 0.677 | 5147 / 0 |
| backpressure | reset | 8 |    156.93 |     46.96 |      7.47 |    211.36 | 0.615 | 5147 / 0 |
| backpressure | startup | 1040 |    174.91 |     57.95 |      8.11 |    240.97 | 0.701 | 5147 / 0 |
| backpressure | steady | 1024 |    185.81 |     64.42 |      8.43 |    258.65 | 0.753 | 5147 / 0 |
| conditioned-streaming | reset | 8 |    156.98 |     47.06 |      7.47 |    211.51 | 0.616 | 5147 / 0 |
| conditioned-streaming | startup | 1040 |    175.36 |     58.26 |      8.12 |    241.74 | 0.704 | 5147 / 0 |
| conditioned-streaming | steady | 1024 |    186.02 |     64.62 |      8.34 |    258.98 | 0.754 | 5147 / 0 |
| disabled-clock-running | reset | 8 |    156.08 |     46.29 |      7.47 |    209.84 | 0.611 | 5147 / 0 |
| disabled-clock-running | startup | 1040 |    160.11 |     48.30 |      7.82 |    216.23 | 0.629 | 5147 / 0 |
| disabled-clock-running | steady | 1024 |    159.93 |     48.23 |      7.82 |    215.99 | 0.629 | 5147 / 0 |
| raw-streaming | reset | 8 |    156.85 |     47.24 |      7.47 |    211.56 | 0.616 | 5147 / 0 |
| raw-streaming | startup | 1040 |    175.51 |     58.81 |      8.07 |    242.38 | 0.705 | 5147 / 0 |
| raw-streaming | steady | 1024 |    186.44 |     65.31 |      8.35 |    260.09 | 0.757 | 5147 / 0 |

- `uniform_total_w`: 3.436284e-04
- `uniform_internal_w`: 2.369692e-04
- `uniform_switching_w`: 9.859880e-05
- `uniform_leakage_w`: 8.060364e-06
- `uniform_clock_w`: 8.030456e-05
- `uniform_sequential_w`: 1.728211e-04
- `uniform_combinational_w`: 9.050281e-05
- `uniform_total_a`: 9.545233e-05
- `obs_alarm_gated_reset_total_w`: 2.115576e-04
- `obs_alarm_gated_reset_internal_w`: 1.569918e-04
- `obs_alarm_gated_reset_switching_w`: 4.709534e-05
- `obs_alarm_gated_reset_leakage_w`: 7.470516e-06
- `obs_alarm_gated_reset_clock_w`: 8.030456e-05
- `obs_alarm_gated_reset_sequential_w`: 1.231644e-04
- `obs_alarm_gated_reset_combinational_w`: 8.088621e-06
- `obs_alarm_gated_reset_total_a`: 5.876600e-05
- `obs_alarm_gated_reset_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_reset_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_startup_total_w`: 2.404240e-04
- `obs_alarm_gated_startup_internal_w`: 1.745255e-04
- `obs_alarm_gated_startup_switching_w`: 5.775586e-05
- `obs_alarm_gated_startup_leakage_w`: 8.142676e-06
- `obs_alarm_gated_startup_clock_w`: 8.030456e-05
- `obs_alarm_gated_startup_sequential_w`: 1.360174e-04
- `obs_alarm_gated_startup_combinational_w`: 2.410224e-05
- `obs_alarm_gated_startup_total_a`: 6.678444e-05
- `obs_alarm_gated_startup_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_startup_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_steady_total_w`: 2.325338e-04
- `obs_alarm_gated_steady_internal_w`: 1.698968e-04
- `obs_alarm_gated_steady_switching_w`: 5.451277e-05
- `obs_alarm_gated_steady_leakage_w`: 8.124220e-06
- `obs_alarm_gated_steady_clock_w`: 8.030456e-05
- `obs_alarm_gated_steady_sequential_w`: 1.336150e-04
- `obs_alarm_gated_steady_combinational_w`: 1.861410e-05
- `obs_alarm_gated_steady_total_a`: 6.459272e-05
- `obs_alarm_gated_steady_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_steady_unannotated_pins`: 0.000000e+00
- `obs_backpressure_reset_total_w`: 2.113596e-04
- `obs_backpressure_reset_internal_w`: 1.569271e-04
- `obs_backpressure_reset_switching_w`: 4.696194e-05
- `obs_backpressure_reset_leakage_w`: 7.470516e-06
- `obs_backpressure_reset_clock_w`: 8.030456e-05
- `obs_backpressure_reset_sequential_w`: 1.231534e-04
- `obs_backpressure_reset_combinational_w`: 7.901507e-06
- `obs_backpressure_reset_total_a`: 5.871100e-05
- `obs_backpressure_reset_annotated_pins`: 5.147000e+03
- `obs_backpressure_reset_unannotated_pins`: 0.000000e+00
- `obs_backpressure_startup_total_w`: 2.409749e-04
- `obs_backpressure_startup_internal_w`: 1.749114e-04
- `obs_backpressure_startup_switching_w`: 5.795231e-05
- `obs_backpressure_startup_leakage_w`: 8.111209e-06
- `obs_backpressure_startup_clock_w`: 8.030456e-05
- `obs_backpressure_startup_sequential_w`: 1.361678e-04
- `obs_backpressure_startup_combinational_w`: 2.450268e-05
- `obs_backpressure_startup_total_a`: 6.693747e-05
- `obs_backpressure_startup_annotated_pins`: 5.147000e+03
- `obs_backpressure_startup_unannotated_pins`: 0.000000e+00
- `obs_backpressure_steady_total_w`: 2.586526e-04
- `obs_backpressure_steady_internal_w`: 1.858086e-04
- `obs_backpressure_steady_switching_w`: 6.441707e-05
- `obs_backpressure_steady_leakage_w`: 8.426926e-06
- `obs_backpressure_steady_clock_w`: 8.030456e-05
- `obs_backpressure_steady_sequential_w`: 1.454270e-04
- `obs_backpressure_steady_combinational_w`: 3.292119e-05
- `obs_backpressure_steady_total_a`: 7.184794e-05
- `obs_backpressure_steady_annotated_pins`: 5.147000e+03
- `obs_backpressure_steady_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_reset_total_w`: 2.115064e-04
- `obs_conditioned_streaming_reset_internal_w`: 1.569773e-04
- `obs_conditioned_streaming_reset_switching_w`: 4.705865e-05
- `obs_conditioned_streaming_reset_leakage_w`: 7.470516e-06
- `obs_conditioned_streaming_reset_clock_w`: 8.030456e-05
- `obs_conditioned_streaming_reset_sequential_w`: 1.231643e-04
- `obs_conditioned_streaming_reset_combinational_w`: 8.037426e-06
- `obs_conditioned_streaming_reset_total_a`: 5.875178e-05
- `obs_conditioned_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_startup_total_w`: 2.417430e-04
- `obs_conditioned_streaming_startup_internal_w`: 1.753598e-04
- `obs_conditioned_streaming_startup_switching_w`: 5.826028e-05
- `obs_conditioned_streaming_startup_leakage_w`: 8.122919e-06
- `obs_conditioned_streaming_startup_clock_w`: 8.030456e-05
- `obs_conditioned_streaming_startup_sequential_w`: 1.364970e-04
- `obs_conditioned_streaming_startup_combinational_w`: 2.494147e-05
- `obs_conditioned_streaming_startup_total_a`: 6.715083e-05
- `obs_conditioned_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_steady_total_w`: 2.589845e-04
- `obs_conditioned_streaming_steady_internal_w`: 1.860196e-04
- `obs_conditioned_streaming_steady_switching_w`: 6.462207e-05
- `obs_conditioned_streaming_steady_leakage_w`: 8.342813e-06
- `obs_conditioned_streaming_steady_clock_w`: 8.030456e-05
- `obs_conditioned_streaming_steady_sequential_w`: 1.454493e-04
- `obs_conditioned_streaming_steady_combinational_w`: 3.323056e-05
- `obs_conditioned_streaming_steady_total_a`: 7.194014e-05
- `obs_conditioned_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_steady_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_reset_total_w`: 2.098398e-04
- `obs_disabled_clock_running_reset_internal_w`: 1.560782e-04
- `obs_disabled_clock_running_reset_switching_w`: 4.629109e-05
- `obs_disabled_clock_running_reset_leakage_w`: 7.470516e-06
- `obs_disabled_clock_running_reset_clock_w`: 8.030456e-05
- `obs_disabled_clock_running_reset_sequential_w`: 1.231032e-04
- `obs_disabled_clock_running_reset_combinational_w`: 6.431930e-06
- `obs_disabled_clock_running_reset_total_a`: 5.828883e-05
- `obs_disabled_clock_running_reset_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_reset_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_startup_total_w`: 2.162300e-04
- `obs_disabled_clock_running_startup_internal_w`: 1.601066e-04
- `obs_disabled_clock_running_startup_switching_w`: 4.830116e-05
- `obs_disabled_clock_running_startup_leakage_w`: 7.822186e-06
- `obs_disabled_clock_running_startup_clock_w`: 8.030456e-05
- `obs_disabled_clock_running_startup_sequential_w`: 1.253572e-04
- `obs_disabled_clock_running_startup_combinational_w`: 1.056820e-05
- `obs_disabled_clock_running_startup_total_a`: 6.006389e-05
- `obs_disabled_clock_running_startup_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_startup_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_steady_total_w`: 2.159885e-04
- `obs_disabled_clock_running_steady_internal_w`: 1.599323e-04
- `obs_disabled_clock_running_steady_switching_w`: 4.823347e-05
- `obs_disabled_clock_running_steady_leakage_w`: 7.822704e-06
- `obs_disabled_clock_running_steady_clock_w`: 8.030456e-05
- `obs_disabled_clock_running_steady_sequential_w`: 1.254137e-04
- `obs_disabled_clock_running_steady_combinational_w`: 1.027017e-05
- `obs_disabled_clock_running_steady_total_a`: 5.999681e-05
- `obs_disabled_clock_running_steady_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_steady_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_reset_total_w`: 2.115647e-04
- `obs_raw_streaming_reset_internal_w`: 1.568494e-04
- `obs_raw_streaming_reset_switching_w`: 4.724474e-05
- `obs_raw_streaming_reset_leakage_w`: 7.470516e-06
- `obs_raw_streaming_reset_clock_w`: 8.030456e-05
- `obs_raw_streaming_reset_sequential_w`: 1.231589e-04
- `obs_raw_streaming_reset_combinational_w`: 8.101129e-06
- `obs_raw_streaming_reset_total_a`: 5.876797e-05
- `obs_raw_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_startup_total_w`: 2.423820e-04
- `obs_raw_streaming_startup_internal_w`: 1.755098e-04
- `obs_raw_streaming_startup_switching_w`: 5.880692e-05
- `obs_raw_streaming_startup_leakage_w`: 8.065235e-06
- `obs_raw_streaming_startup_clock_w`: 8.030456e-05
- `obs_raw_streaming_startup_sequential_w`: 1.362252e-04
- `obs_raw_streaming_startup_combinational_w`: 2.585230e-05
- `obs_raw_streaming_startup_total_a`: 6.732833e-05
- `obs_raw_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_steady_total_w`: 2.600926e-04
- `obs_raw_streaming_steady_internal_w`: 1.864363e-04
- `obs_raw_streaming_steady_switching_w`: 6.531080e-05
- `obs_raw_streaming_steady_leakage_w`: 8.345465e-06
- `obs_raw_streaming_steady_clock_w`: 8.030456e-05
- `obs_raw_streaming_steady_sequential_w`: 1.454059e-04
- `obs_raw_streaming_steady_combinational_w`: 3.438209e-05
- `obs_raw_streaming_steady_total_a`: 7.224794e-05
- `obs_raw_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_steady_unannotated_pins`: 0.000000e+00

Numbers only. No spec-compliance claim is made by this record; see
`sim/characterization-digital-activity-power.md` for what the family reads
as, and what it does not establish.

## How to reproduce

```sh
python3 sim/tb/digital-sta-power/activity.py capture
python3 sim/tb/digital-sta-power/run_sta.py --activity --liberty ff_125C_3v60 --rc max --no-write
```

Records are append-only: a re-run mints a new stem. Needs `iverilog` 13.0+,
`openroad` on `PATH` and the gf180mcu PDK.

## Caveats

- **One corner** (ff_125C_3v60, interconnect `max`).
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
