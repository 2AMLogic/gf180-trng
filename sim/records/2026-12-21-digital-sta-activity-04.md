---
record: 2026-12-21-digital-sta-activity-04
date: 2026-12-21T03:52:38Z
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
  - rules.openrcx.gf180mcuD.min (OpenRCX interconnect corner min, sha256:5cf275c985ffd49096407d22891910fea34aff5a915db8a5b9a7c1e04b737e00)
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
  interconnect: min (OpenRCX rule deck)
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
  spef_sha256: fcc5dcec639f4128bc4aeace659b9155bc66af1b719ef8f1a9d1ef27d217c1ae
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
  path: sim/records/raw/2026-12-21-digital-sta-activity-04/
  files:
    - uniform.tcl  sha256:9695e701ae24c2b50db621b9d17676f47a0860038ca8f639c87af0ddc5943a1d
    - uniform.log  sha256:21e8b2886cb4177d73d974852fed296e3b043a30e14446d6026c31c9070f8176
    - observed.tcl  sha256:b0a7342d9b025fe606cfc669613b679e7c9bb5350af269109d8fc96411434952
    - observed.log  sha256:7afdfad5d0807365810da9bcef443b72a37858def9a9ca42b89b596222648976
    - activity-manifest.json  sha256:690c287c53b91cea4abc4781d538af33b825b584375851a49754b5fe95812dea
wall_time: 8.9s
---

## Result

Power in the table is OpenSTA's `report_power` total for the named capture
window, at the 1 MHz clock, over this corner's SPEF. Internal, switching and
leakage are kept as separate columns; the same terms are the bullets below.

| workload | window | cycles | internal uW | switching uW | leakage uW | total uW | vs uniform | annotated / unannotated pins |
|---|---|---:|---:|---:|---:|---:|---:|---|
| uniform (0.25 tr/net/cycle) | -- | -- |    134.67 |     62.33 |      0.18 |    197.18 | 1.000 | n/a (global) |
| alarm-gated | reset | 8 |     91.87 |     29.87 |      0.18 |    121.92 | 0.618 | 5147 / 0 |
| alarm-gated | startup | 1040 |    101.23 |     36.67 |      0.18 |    138.09 | 0.700 | 5147 / 0 |
| alarm-gated | steady | 1024 |     98.80 |     34.59 |      0.18 |    133.57 | 0.677 | 5147 / 0 |
| backpressure | reset | 8 |     91.83 |     29.79 |      0.18 |    121.79 | 0.618 | 5147 / 0 |
| backpressure | startup | 1040 |    101.44 |     36.80 |      0.18 |    138.42 | 0.702 | 5147 / 0 |
| backpressure | steady | 1024 |    107.25 |     40.91 |      0.18 |    148.35 | 0.752 | 5147 / 0 |
| conditioned-streaming | reset | 8 |     91.86 |     29.85 |      0.18 |    121.89 | 0.618 | 5147 / 0 |
| conditioned-streaming | startup | 1040 |    101.68 |     36.99 |      0.18 |    138.85 | 0.704 | 5147 / 0 |
| conditioned-streaming | steady | 1024 |    107.36 |     41.04 |      0.18 |    148.58 | 0.754 | 5147 / 0 |
| disabled-clock-running | reset | 8 |     91.41 |     29.36 |      0.18 |    120.95 | 0.613 | 5147 / 0 |
| disabled-clock-running | startup | 1040 |     93.42 |     30.66 |      0.18 |    124.25 | 0.630 | 5147 / 0 |
| disabled-clock-running | steady | 1024 |     93.33 |     30.61 |      0.18 |    124.12 | 0.629 | 5147 / 0 |
| raw-streaming | reset | 8 |     91.79 |     29.97 |      0.18 |    121.94 | 0.618 | 5147 / 0 |
| raw-streaming | startup | 1040 |    101.74 |     37.33 |      0.18 |    139.25 | 0.706 | 5147 / 0 |
| raw-streaming | steady | 1024 |    107.57 |     41.47 |      0.18 |    149.22 | 0.757 | 5147 / 0 |

- `uniform_total_w`: 1.971805e-04
- `uniform_internal_w`: 1.346711e-04
- `uniform_switching_w`: 6.232665e-05
- `uniform_leakage_w`: 1.827390e-07
- `uniform_clock_w`: 4.323837e-05
- `uniform_sequential_w`: 1.045275e-04
- `uniform_combinational_w`: 4.941463e-05
- `uniform_total_a`: 6.572683e-05
- `obs_alarm_gated_reset_total_w`: 1.219189e-04
- `obs_alarm_gated_reset_internal_w`: 9.186850e-05
- `obs_alarm_gated_reset_switching_w`: 2.987332e-05
- `obs_alarm_gated_reset_leakage_w`: 1.770926e-07
- `obs_alarm_gated_reset_clock_w`: 4.323837e-05
- `obs_alarm_gated_reset_sequential_w`: 7.548884e-05
- `obs_alarm_gated_reset_combinational_w`: 3.191790e-06
- `obs_alarm_gated_reset_total_a`: 4.063963e-05
- `obs_alarm_gated_reset_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_reset_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_startup_total_w`: 1.380878e-04
- `obs_alarm_gated_startup_internal_w`: 1.012348e-04
- `obs_alarm_gated_startup_switching_w`: 3.667128e-05
- `obs_alarm_gated_startup_leakage_w`: 1.816961e-07
- `obs_alarm_gated_startup_clock_w`: 4.323837e-05
- `obs_alarm_gated_startup_sequential_w`: 8.295391e-05
- `obs_alarm_gated_startup_combinational_w`: 1.189557e-05
- `obs_alarm_gated_startup_total_a`: 4.602927e-05
- `obs_alarm_gated_startup_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_startup_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_steady_total_w`: 1.335723e-04
- `obs_alarm_gated_steady_internal_w`: 9.880169e-05
- `obs_alarm_gated_steady_switching_w`: 3.458924e-05
- `obs_alarm_gated_steady_leakage_w`: 1.813940e-07
- `obs_alarm_gated_steady_clock_w`: 4.323837e-05
- `obs_alarm_gated_steady_sequential_w`: 8.152600e-05
- `obs_alarm_gated_steady_combinational_w`: 8.807985e-06
- `obs_alarm_gated_steady_total_a`: 4.452410e-05
- `obs_alarm_gated_steady_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_steady_unannotated_pins`: 0.000000e+00
- `obs_backpressure_reset_total_w`: 1.217947e-04
- `obs_backpressure_reset_internal_w`: 9.183028e-05
- `obs_backpressure_reset_switching_w`: 2.978736e-05
- `obs_backpressure_reset_leakage_w`: 1.770926e-07
- `obs_backpressure_reset_clock_w`: 4.323837e-05
- `obs_backpressure_reset_sequential_w`: 7.548193e-05
- `obs_backpressure_reset_combinational_w`: 3.074514e-06
- `obs_backpressure_reset_total_a`: 4.059823e-05
- `obs_backpressure_reset_annotated_pins`: 5.147000e+03
- `obs_backpressure_reset_unannotated_pins`: 0.000000e+00
- `obs_backpressure_startup_total_w`: 1.384193e-04
- `obs_backpressure_startup_internal_w`: 1.014415e-04
- `obs_backpressure_startup_switching_w`: 3.679599e-05
- `obs_backpressure_startup_leakage_w`: 1.818443e-07
- `obs_backpressure_startup_clock_w`: 4.323837e-05
- `obs_backpressure_startup_sequential_w`: 8.303828e-05
- `obs_backpressure_startup_combinational_w`: 1.214265e-05
- `obs_backpressure_startup_total_a`: 4.613977e-05
- `obs_backpressure_startup_annotated_pins`: 5.147000e+03
- `obs_backpressure_startup_unannotated_pins`: 0.000000e+00
- `obs_backpressure_steady_total_w`: 1.483454e-04
- `obs_backpressure_steady_internal_w`: 1.072521e-04
- `obs_backpressure_steady_switching_w`: 4.090928e-05
- `obs_backpressure_steady_leakage_w`: 1.840024e-07
- `obs_backpressure_steady_clock_w`: 4.323837e-05
- `obs_backpressure_steady_sequential_w`: 8.835534e-05
- `obs_backpressure_steady_combinational_w`: 1.675156e-05
- `obs_backpressure_steady_total_a`: 4.944847e-05
- `obs_backpressure_steady_annotated_pins`: 5.147000e+03
- `obs_backpressure_steady_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_reset_total_w`: 1.218872e-04
- `obs_conditioned_streaming_reset_internal_w`: 9.185999e-05
- `obs_conditioned_streaming_reset_switching_w`: 2.985015e-05
- `obs_conditioned_streaming_reset_leakage_w`: 1.770926e-07
- `obs_conditioned_streaming_reset_clock_w`: 4.323837e-05
- `obs_conditioned_streaming_reset_sequential_w`: 7.548884e-05
- `obs_conditioned_streaming_reset_combinational_w`: 3.160106e-06
- `obs_conditioned_streaming_reset_total_a`: 4.062907e-05
- `obs_conditioned_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_startup_total_w`: 1.388536e-04
- `obs_conditioned_streaming_startup_internal_w`: 1.016809e-04
- `obs_conditioned_streaming_startup_switching_w`: 3.699115e-05
- `obs_conditioned_streaming_startup_leakage_w`: 1.815581e-07
- `obs_conditioned_streaming_startup_clock_w`: 4.323837e-05
- `obs_conditioned_streaming_startup_sequential_w`: 8.324522e-05
- `obs_conditioned_streaming_startup_combinational_w`: 1.236999e-05
- `obs_conditioned_streaming_startup_total_a`: 4.628453e-05
- `obs_conditioned_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_steady_total_w`: 1.485830e-04
- `obs_conditioned_streaming_steady_internal_w`: 1.073624e-04
- `obs_conditioned_streaming_steady_switching_w`: 4.103730e-05
- `obs_conditioned_streaming_steady_leakage_w`: 1.833469e-07
- `obs_conditioned_streaming_steady_clock_w`: 4.323837e-05
- `obs_conditioned_streaming_steady_sequential_w`: 8.837993e-05
- `obs_conditioned_streaming_steady_combinational_w`: 1.696463e-05
- `obs_conditioned_streaming_steady_total_a`: 4.952767e-05
- `obs_conditioned_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_steady_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_reset_total_w`: 1.209547e-04
- `obs_disabled_clock_running_reset_internal_w`: 9.141348e-05
- `obs_disabled_clock_running_reset_switching_w`: 2.936416e-05
- `obs_disabled_clock_running_reset_leakage_w`: 1.770926e-07
- `obs_disabled_clock_running_reset_clock_w`: 4.323837e-05
- `obs_disabled_clock_running_reset_sequential_w`: 7.545437e-05
- `obs_disabled_clock_running_reset_combinational_w`: 2.262002e-06
- `obs_disabled_clock_running_reset_total_a`: 4.031823e-05
- `obs_disabled_clock_running_reset_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_reset_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_startup_total_w`: 1.242548e-04
- `obs_disabled_clock_running_startup_internal_w`: 9.341972e-05
- `obs_disabled_clock_running_startup_switching_w`: 3.065580e-05
- `obs_disabled_clock_running_startup_leakage_w`: 1.792594e-07
- `obs_disabled_clock_running_startup_clock_w`: 4.323837e-05
- `obs_disabled_clock_running_startup_sequential_w`: 7.663103e-05
- `obs_disabled_clock_running_startup_combinational_w`: 4.385395e-06
- `obs_disabled_clock_running_startup_total_a`: 4.141827e-05
- `obs_disabled_clock_running_startup_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_startup_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_steady_total_w`: 1.241200e-04
- `obs_disabled_clock_running_steady_internal_w`: 9.332746e-05
- `obs_disabled_clock_running_steady_switching_w`: 3.061331e-05
- `obs_disabled_clock_running_steady_leakage_w`: 1.792588e-07
- `obs_disabled_clock_running_steady_clock_w`: 4.323837e-05
- `obs_disabled_clock_running_steady_sequential_w`: 7.666825e-05
- `obs_disabled_clock_running_steady_combinational_w`: 4.213431e-06
- `obs_disabled_clock_running_steady_total_a`: 4.137333e-05
- `obs_disabled_clock_running_steady_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_steady_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_reset_total_w`: 1.219372e-04
- `obs_raw_streaming_reset_internal_w`: 9.179296e-05
- `obs_raw_streaming_reset_switching_w`: 2.996716e-05
- `obs_raw_streaming_reset_leakage_w`: 1.770926e-07
- `obs_raw_streaming_reset_clock_w`: 4.323837e-05
- `obs_raw_streaming_reset_sequential_w`: 7.548682e-05
- `obs_raw_streaming_reset_combinational_w`: 3.212049e-06
- `obs_raw_streaming_reset_total_a`: 4.064573e-05
- `obs_raw_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_startup_total_w`: 1.392484e-04
- `obs_raw_streaming_startup_internal_w`: 1.017400e-04
- `obs_raw_streaming_startup_switching_w`: 3.732686e-05
- `obs_raw_streaming_startup_leakage_w`: 1.815729e-07
- `obs_raw_streaming_startup_clock_w`: 4.323837e-05
- `obs_raw_streaming_startup_sequential_w`: 8.307979e-05
- `obs_raw_streaming_startup_combinational_w`: 1.293038e-05
- `obs_raw_streaming_startup_total_a`: 4.641613e-05
- `obs_raw_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_steady_total_w`: 1.492247e-04
- `obs_raw_streaming_steady_internal_w`: 1.075737e-04
- `obs_raw_streaming_steady_switching_w`: 4.146709e-05
- `obs_raw_streaming_steady_leakage_w`: 1.839049e-07
- `obs_raw_streaming_steady_clock_w`: 4.323837e-05
- `obs_raw_streaming_steady_sequential_w`: 8.834709e-05
- `obs_raw_streaming_steady_combinational_w`: 1.763915e-05
- `obs_raw_streaming_steady_total_a`: 4.974157e-05
- `obs_raw_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_steady_unannotated_pins`: 0.000000e+00

Numbers only. No spec-compliance claim is made by this record; see
`sim/characterization-digital-activity-power.md` for what the family reads
as, and what it does not establish.

## How to reproduce

```sh
python3 sim/tb/digital-sta-power/activity.py capture
python3 sim/tb/digital-sta-power/run_sta.py --activity --liberty ss_n40C_3v00 --rc min --no-write
```

Records are append-only: a re-run mints a new stem. Needs `iverilog` 13.0+,
`openroad` on `PATH` and the gf180mcu PDK.

## Caveats

- **One corner** (ss_n40C_3v00, interconnect `min`).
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
