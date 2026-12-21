---
record: 2026-12-21-digital-sta-activity-15
date: 2026-12-21T03:54:18Z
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
  temperature: -40
  liberty: gf180mcu_fd_sc_mcu9t5v0__ff_n40C_3v60
  interconnect: max (OpenRCX rule deck)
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
  spef_sha256: fd6b3bf1623f362748372699411f1e6af0113637e352e18127bdeee7530f046a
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
  path: sim/records/raw/2026-12-21-digital-sta-activity-15/
  files:
    - uniform.tcl  sha256:a1d97480c67a262fe9decf06564a00339edc7068ed8b0a5f4242f0a403499751
    - uniform.log  sha256:ad3bd5c2a81f2a3d7febb295368acdae846537cdd752307a12ac7729565f5231
    - observed.tcl  sha256:71323efd7f1191a42cdc5b7d358c236e6914046dd5e4a69917974b07e8aa2354
    - observed.log  sha256:96eaf39cadfc7694d17b97a6449be00280b1a745f0a391bab792781498f6abd7
    - activity-manifest.json  sha256:690c287c53b91cea4abc4781d538af33b825b584375851a49754b5fe95812dea
wall_time: 9.1s
---

## Result

Power in the table is OpenSTA's `report_power` total for the named capture
window, at the 1 MHz clock, over this corner's SPEF. Internal, switching and
leakage are kept as separate columns; the same terms are the bullets below.

| workload | window | cycles | internal uW | switching uW | leakage uW | total uW | vs uniform | annotated / unannotated pins |
|---|---|---:|---:|---:|---:|---:|---:|---|
| uniform (0.25 tr/net/cycle) | -- | -- |    215.55 |     98.17 |      0.27 |    313.99 | 1.000 | n/a (global) |
| alarm-gated | reset | 8 |    144.49 |     46.86 |      0.26 |    191.61 | 0.610 | 5147 / 0 |
| alarm-gated | startup | 1040 |    159.95 |     57.48 |      0.27 |    217.70 | 0.693 | 5147 / 0 |
| alarm-gated | steady | 1024 |    155.88 |     54.25 |      0.27 |    210.40 | 0.670 | 5147 / 0 |
| backpressure | reset | 8 |    144.43 |     46.73 |      0.26 |    191.42 | 0.610 | 5147 / 0 |
| backpressure | startup | 1040 |    160.29 |     57.67 |      0.27 |    218.23 | 0.695 | 5147 / 0 |
| backpressure | steady | 1024 |    169.89 |     64.11 |      0.27 |    234.28 | 0.746 | 5147 / 0 |
| conditioned-streaming | reset | 8 |    144.48 |     46.82 |      0.26 |    191.56 | 0.610 | 5147 / 0 |
| conditioned-streaming | startup | 1040 |    160.69 |     57.98 |      0.27 |    218.93 | 0.697 | 5147 / 0 |
| conditioned-streaming | steady | 1024 |    170.08 |     64.32 |      0.27 |    234.67 | 0.747 | 5147 / 0 |
| disabled-clock-running | reset | 8 |    143.69 |     46.06 |      0.26 |    190.01 | 0.605 | 5147 / 0 |
| disabled-clock-running | startup | 1040 |    147.16 |     48.05 |      0.26 |    195.47 | 0.623 | 5147 / 0 |
| disabled-clock-running | steady | 1024 |    147.00 |     47.99 |      0.26 |    195.25 | 0.622 | 5147 / 0 |
| raw-streaming | reset | 8 |    144.36 |     47.01 |      0.26 |    191.63 | 0.610 | 5147 / 0 |
| raw-streaming | startup | 1040 |    160.81 |     58.52 |      0.27 |    219.61 | 0.699 | 5147 / 0 |
| raw-streaming | steady | 1024 |    170.44 |     65.00 |      0.27 |    235.72 | 0.751 | 5147 / 0 |

- `uniform_total_w`: 3.139919e-04
- `uniform_internal_w`: 2.155489e-04
- `uniform_switching_w`: 9.817182e-05
- `uniform_leakage_w`: 2.711949e-07
- `uniform_clock_w`: 7.282975e-05
- `uniform_sequential_w`: 1.596500e-04
- `uniform_combinational_w`: 8.151215e-05
- `uniform_total_a`: 8.721997e-05
- `obs_alarm_gated_reset_total_w`: 1.916116e-04
- `obs_alarm_gated_reset_internal_w`: 1.444925e-04
- `obs_alarm_gated_reset_switching_w`: 4.685888e-05
- `obs_alarm_gated_reset_leakage_w`: 2.602646e-07
- `obs_alarm_gated_reset_clock_w`: 7.282975e-05
- `obs_alarm_gated_reset_sequential_w`: 1.137175e-04
- `obs_alarm_gated_reset_combinational_w`: 5.064376e-06
- `obs_alarm_gated_reset_total_a`: 5.322544e-05
- `obs_alarm_gated_reset_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_reset_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_startup_total_w`: 2.176959e-04
- `obs_alarm_gated_startup_internal_w`: 1.599508e-04
- `obs_alarm_gated_startup_switching_w`: 5.747743e-05
- `obs_alarm_gated_startup_leakage_w`: 2.676437e-07
- `obs_alarm_gated_startup_clock_w`: 7.282975e-05
- `obs_alarm_gated_startup_sequential_w`: 1.254670e-04
- `obs_alarm_gated_startup_combinational_w`: 1.939924e-05
- `obs_alarm_gated_startup_total_a`: 6.047108e-05
- `obs_alarm_gated_startup_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_startup_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_steady_total_w`: 2.103972e-04
- `obs_alarm_gated_steady_internal_w`: 1.558787e-04
- `obs_alarm_gated_steady_switching_w`: 5.425129e-05
- `obs_alarm_gated_steady_leakage_w`: 2.672037e-07
- `obs_alarm_gated_steady_clock_w`: 7.282975e-05
- `obs_alarm_gated_steady_sequential_w`: 1.232237e-04
- `obs_alarm_gated_steady_combinational_w`: 1.434377e-05
- `obs_alarm_gated_steady_total_a`: 5.844367e-05
- `obs_alarm_gated_steady_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_steady_unannotated_pins`: 0.000000e+00
- `obs_backpressure_reset_total_w`: 1.914199e-04
- `obs_backpressure_reset_internal_w`: 1.444333e-04
- `obs_backpressure_reset_switching_w`: 4.672636e-05
- `obs_backpressure_reset_leakage_w`: 2.602646e-07
- `obs_backpressure_reset_clock_w`: 7.282975e-05
- `obs_backpressure_reset_sequential_w`: 1.137073e-04
- `obs_backpressure_reset_combinational_w`: 4.882813e-06
- `obs_backpressure_reset_total_a`: 5.317219e-05
- `obs_backpressure_reset_annotated_pins`: 5.147000e+03
- `obs_backpressure_reset_unannotated_pins`: 0.000000e+00
- `obs_backpressure_startup_total_w`: 2.182311e-04
- `obs_backpressure_startup_internal_w`: 1.602899e-04
- `obs_backpressure_startup_switching_w`: 5.767326e-05
- `obs_backpressure_startup_leakage_w`: 2.679486e-07
- `obs_backpressure_startup_clock_w`: 7.282975e-05
- `obs_backpressure_startup_sequential_w`: 1.256012e-04
- `obs_backpressure_startup_combinational_w`: 1.980047e-05
- `obs_backpressure_startup_total_a`: 6.061975e-05
- `obs_backpressure_startup_annotated_pins`: 5.147000e+03
- `obs_backpressure_startup_unannotated_pins`: 0.000000e+00
- `obs_backpressure_steady_total_w`: 2.342790e-04
- `obs_backpressure_steady_internal_w`: 1.698921e-04
- `obs_backpressure_steady_switching_w`: 6.411442e-05
- `obs_backpressure_steady_leakage_w`: 2.725067e-07
- `obs_backpressure_steady_clock_w`: 7.282975e-05
- `obs_backpressure_steady_sequential_w`: 1.340907e-04
- `obs_backpressure_steady_combinational_w`: 2.735847e-05
- `obs_backpressure_steady_total_a`: 6.507750e-05
- `obs_backpressure_steady_annotated_pins`: 5.147000e+03
- `obs_backpressure_steady_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_reset_total_w`: 1.915616e-04
- `obs_conditioned_streaming_reset_internal_w`: 1.444789e-04
- `obs_conditioned_streaming_reset_switching_w`: 4.682250e-05
- `obs_conditioned_streaming_reset_leakage_w`: 2.602646e-07
- `obs_conditioned_streaming_reset_clock_w`: 7.282975e-05
- `obs_conditioned_streaming_reset_sequential_w`: 1.137175e-04
- `obs_conditioned_streaming_reset_combinational_w`: 5.014382e-06
- `obs_conditioned_streaming_reset_total_a`: 5.321156e-05
- `obs_conditioned_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_startup_total_w`: 2.189340e-04
- `obs_conditioned_streaming_startup_internal_w`: 1.606860e-04
- `obs_conditioned_streaming_startup_switching_w`: 5.798068e-05
- `obs_conditioned_streaming_startup_leakage_w`: 2.673155e-07
- `obs_conditioned_streaming_startup_clock_w`: 7.282975e-05
- `obs_conditioned_streaming_startup_sequential_w`: 1.259268e-04
- `obs_conditioned_streaming_startup_combinational_w`: 2.017762e-05
- `obs_conditioned_streaming_startup_total_a`: 6.081500e-05
- `obs_conditioned_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_steady_total_w`: 2.346659e-04
- `obs_conditioned_streaming_steady_internal_w`: 1.700757e-04
- `obs_conditioned_streaming_steady_switching_w`: 6.431891e-05
- `obs_conditioned_streaming_steady_leakage_w`: 2.712624e-07
- `obs_conditioned_streaming_steady_clock_w`: 7.282975e-05
- `obs_conditioned_streaming_steady_sequential_w`: 1.341289e-04
- `obs_conditioned_streaming_steady_combinational_w`: 2.770740e-05
- `obs_conditioned_streaming_steady_total_a`: 6.518497e-05
- `obs_conditioned_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_steady_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_reset_total_w`: 1.900074e-04
- `obs_disabled_clock_running_reset_internal_w`: 1.436893e-04
- `obs_disabled_clock_running_reset_switching_w`: 4.605783e-05
- `obs_disabled_clock_running_reset_leakage_w`: 2.602646e-07
- `obs_disabled_clock_running_reset_clock_w`: 7.282975e-05
- `obs_disabled_clock_running_reset_sequential_w`: 1.136628e-04
- `obs_disabled_clock_running_reset_combinational_w`: 3.514660e-06
- `obs_disabled_clock_running_reset_total_a`: 5.277983e-05
- `obs_disabled_clock_running_reset_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_reset_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_startup_total_w`: 1.954716e-04
- `obs_disabled_clock_running_startup_internal_w`: 1.471550e-04
- `obs_disabled_clock_running_startup_switching_w`: 4.805370e-05
- `obs_disabled_clock_running_startup_leakage_w`: 2.628329e-07
- `obs_disabled_clock_running_startup_clock_w`: 7.282975e-05
- `obs_disabled_clock_running_startup_sequential_w`: 1.155056e-04
- `obs_disabled_clock_running_startup_combinational_w`: 7.136229e-06
- `obs_disabled_clock_running_startup_total_a`: 5.429767e-05
- `obs_disabled_clock_running_startup_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_startup_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_steady_total_w`: 1.952528e-04
- `obs_disabled_clock_running_steady_internal_w`: 1.470038e-04
- `obs_disabled_clock_running_steady_switching_w`: 4.798617e-05
- `obs_disabled_clock_running_steady_leakage_w`: 2.628327e-07
- `obs_disabled_clock_running_steady_clock_w`: 7.282975e-05
- `obs_disabled_clock_running_steady_sequential_w`: 1.155622e-04
- `obs_disabled_clock_running_steady_combinational_w`: 6.860818e-06
- `obs_disabled_clock_running_steady_total_a`: 5.423689e-05
- `obs_disabled_clock_running_steady_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_steady_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_reset_total_w`: 1.916269e-04
- `obs_raw_streaming_reset_internal_w`: 1.443595e-04
- `obs_raw_streaming_reset_switching_w`: 4.700719e-05
- `obs_raw_streaming_reset_leakage_w`: 2.602646e-07
- `obs_raw_streaming_reset_clock_w`: 7.282975e-05
- `obs_raw_streaming_reset_sequential_w`: 1.137132e-04
- `obs_raw_streaming_reset_combinational_w`: 5.083899e-06
- `obs_raw_streaming_reset_total_a`: 5.322969e-05
- `obs_raw_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_startup_total_w`: 2.196063e-04
- `obs_raw_streaming_startup_internal_w`: 1.608142e-04
- `obs_raw_streaming_startup_switching_w`: 5.852469e-05
- `obs_raw_streaming_startup_leakage_w`: 2.674115e-07
- `obs_raw_streaming_startup_clock_w`: 7.282975e-05
- `obs_raw_streaming_startup_sequential_w`: 1.256634e-04
- `obs_raw_streaming_startup_combinational_w`: 2.111329e-05
- `obs_raw_streaming_startup_total_a`: 6.100175e-05
- `obs_raw_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_steady_total_w`: 2.357197e-04
- `obs_raw_streaming_steady_internal_w`: 1.704427e-04
- `obs_raw_streaming_steady_switching_w`: 6.500464e-05
- `obs_raw_streaming_steady_leakage_w`: 2.723010e-07
- `obs_raw_streaming_steady_clock_w`: 7.282975e-05
- `obs_raw_streaming_steady_sequential_w`: 1.340755e-04
- `obs_raw_streaming_steady_combinational_w`: 2.881442e-05
- `obs_raw_streaming_steady_total_a`: 6.547769e-05
- `obs_raw_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_steady_unannotated_pins`: 0.000000e+00

Numbers only. No spec-compliance claim is made by this record; see
`sim/characterization-digital-activity-power.md` for what the family reads
as, and what it does not establish.

## How to reproduce

```sh
python3 sim/tb/digital-sta-power/activity.py capture
python3 sim/tb/digital-sta-power/run_sta.py --activity --liberty ff_n40C_3v60 --rc max --no-write
```

Records are append-only: a re-run mints a new stem. Needs `iverilog` 13.0+,
`openroad` on `PATH` and the gf180mcu PDK.

## Caveats

- **One corner** (ff_n40C_3v60, interconnect `max`).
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
