---
record: 2026-12-21-digital-sta-activity-10
date: 2026-12-21T03:53:33Z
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
  temperature: 125
  liberty: gf180mcu_fd_sc_mcu9t5v0__ff_125C_3v60
  interconnect: min (OpenRCX rule deck)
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
  spef_sha256: 2fe627769fcc86a0b7cca7c72aa84558b935fa919ad2fc94bfe25e86a8182480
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
  path: sim/records/raw/2026-12-21-digital-sta-activity-10/
  files:
    - uniform.tcl  sha256:1299e5337c06769bfa38add0809b63d784dde3f960a9183efe92db0bca2d583c
    - uniform.log  sha256:c9200f1d016fd4e41b46a76250c814056b10fd26627a763b11871befbf53ef2e
    - observed.tcl  sha256:b31f3bedaf4dd46d79da2cb76dc01f7e5514b0b03eb0942d253898b3a1a2187d
    - observed.log  sha256:1825567bfaf49dad763386c9a034f5f83ff4764aabbd45961d6f0d9f920f3e6d
    - activity-manifest.json  sha256:690c287c53b91cea4abc4781d538af33b825b584375851a49754b5fe95812dea
wall_time: 9.3s
---

## Result

Power in the table is OpenSTA's `report_power` total for the named capture
window, at the 1 MHz clock, over this corner's SPEF. Internal, switching and
leakage are kept as separate columns; the same terms are the bullets below.

| workload | window | cycles | internal uW | switching uW | leakage uW | total uW | vs uniform | annotated / unannotated pins |
|---|---|---:|---:|---:|---:|---:|---:|---|
| uniform (0.25 tr/net/cycle) | -- | -- |    234.76 |     91.43 |      8.06 |    334.26 | 1.000 | n/a (global) |
| alarm-gated | reset | 8 |    155.24 |     43.93 |      7.47 |    206.64 | 0.618 | 5147 / 0 |
| alarm-gated | startup | 1040 |    172.71 |     53.93 |      8.14 |    234.78 | 0.702 | 5147 / 0 |
| alarm-gated | steady | 1024 |    168.11 |     50.88 |      8.12 |    227.11 | 0.679 | 5147 / 0 |
| backpressure | reset | 8 |    155.18 |     43.80 |      7.47 |    206.45 | 0.618 | 5147 / 0 |
| backpressure | startup | 1040 |    173.10 |     54.11 |      8.11 |    235.32 | 0.704 | 5147 / 0 |
| backpressure | steady | 1024 |    183.90 |     60.14 |      8.43 |    252.47 | 0.755 | 5147 / 0 |
| conditioned-streaming | reset | 8 |    155.23 |     43.89 |      7.47 |    206.59 | 0.618 | 5147 / 0 |
| conditioned-streaming | startup | 1040 |    173.54 |     54.40 |      8.12 |    236.06 | 0.706 | 5147 / 0 |
| conditioned-streaming | steady | 1024 |    184.11 |     60.33 |      8.34 |    252.78 | 0.756 | 5147 / 0 |
| disabled-clock-running | reset | 8 |    154.34 |     43.18 |      7.47 |    204.99 | 0.613 | 5147 / 0 |
| disabled-clock-running | startup | 1040 |    158.34 |     45.10 |      7.82 |    211.26 | 0.632 | 5147 / 0 |
| disabled-clock-running | steady | 1024 |    158.17 |     45.04 |      7.82 |    211.03 | 0.631 | 5147 / 0 |
| raw-streaming | reset | 8 |    155.10 |     44.07 |      7.47 |    206.64 | 0.618 | 5147 / 0 |
| raw-streaming | startup | 1040 |    173.68 |     54.89 |      8.07 |    236.64 | 0.708 | 5147 / 0 |
| raw-streaming | steady | 1024 |    184.52 |     60.95 |      8.35 |    253.82 | 0.759 | 5147 / 0 |

- `uniform_total_w`: 3.342551e-04
- `uniform_internal_w`: 2.347647e-04
- `uniform_switching_w`: 9.143004e-05
- `uniform_leakage_w`: 8.060364e-06
- `uniform_clock_w`: 7.641575e-05
- `uniform_sequential_w`: 1.710992e-04
- `uniform_combinational_w`: 8.674016e-05
- `uniform_total_a`: 9.284864e-05
- `obs_alarm_gated_reset_total_w`: 2.066412e-04
- `obs_alarm_gated_reset_internal_w`: 1.552418e-04
- `obs_alarm_gated_reset_switching_w`: 4.392879e-05
- `obs_alarm_gated_reset_leakage_w`: 7.470516e-06
- `obs_alarm_gated_reset_clock_w`: 7.641575e-05
- `obs_alarm_gated_reset_sequential_w`: 1.223411e-04
- `obs_alarm_gated_reset_combinational_w`: 7.884298e-06
- `obs_alarm_gated_reset_total_a`: 5.740033e-05
- `obs_alarm_gated_reset_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_reset_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_startup_total_w`: 2.347829e-04
- `obs_alarm_gated_startup_internal_w`: 1.727104e-04
- `obs_alarm_gated_startup_switching_w`: 5.392987e-05
- `obs_alarm_gated_startup_leakage_w`: 8.142676e-06
- `obs_alarm_gated_startup_clock_w`: 7.641575e-05
- `obs_alarm_gated_startup_sequential_w`: 1.348690e-04
- `obs_alarm_gated_startup_combinational_w`: 2.349844e-05
- `obs_alarm_gated_startup_total_a`: 6.521747e-05
- `obs_alarm_gated_startup_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_startup_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_steady_total_w`: 2.271092e-04
- `obs_alarm_gated_steady_internal_w`: 1.681075e-04
- `obs_alarm_gated_steady_switching_w`: 5.087749e-05
- `obs_alarm_gated_steady_leakage_w`: 8.124220e-06
- `obs_alarm_gated_steady_clock_w`: 7.641575e-05
- `obs_alarm_gated_steady_sequential_w`: 1.325113e-04
- `obs_alarm_gated_steady_combinational_w`: 1.818221e-05
- `obs_alarm_gated_steady_total_a`: 6.308589e-05
- `obs_alarm_gated_steady_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_steady_unannotated_pins`: 0.000000e+00
- `obs_backpressure_reset_total_w`: 2.064504e-04
- `obs_backpressure_reset_internal_w`: 1.551770e-04
- `obs_backpressure_reset_switching_w`: 4.380282e-05
- `obs_backpressure_reset_leakage_w`: 7.470516e-06
- `obs_backpressure_reset_clock_w`: 7.641575e-05
- `obs_backpressure_reset_sequential_w`: 1.223301e-04
- `obs_backpressure_reset_combinational_w`: 7.704472e-06
- `obs_backpressure_reset_total_a`: 5.734733e-05
- `obs_backpressure_reset_annotated_pins`: 5.147000e+03
- `obs_backpressure_reset_unannotated_pins`: 0.000000e+00
- `obs_backpressure_startup_total_w`: 2.353196e-04
- `obs_backpressure_startup_internal_w`: 1.730952e-04
- `obs_backpressure_startup_switching_w`: 5.411322e-05
- `obs_backpressure_startup_leakage_w`: 8.111209e-06
- `obs_backpressure_startup_clock_w`: 7.641575e-05
- `obs_backpressure_startup_sequential_w`: 1.350164e-04
- `obs_backpressure_startup_combinational_w`: 2.388782e-05
- `obs_backpressure_startup_total_a`: 6.536656e-05
- `obs_backpressure_startup_annotated_pins`: 5.147000e+03
- `obs_backpressure_startup_unannotated_pins`: 0.000000e+00
- `obs_backpressure_steady_total_w`: 2.524704e-04
- `obs_backpressure_steady_internal_w`: 1.839046e-04
- `obs_backpressure_steady_switching_w`: 6.013890e-05
- `obs_backpressure_steady_leakage_w`: 8.426926e-06
- `obs_backpressure_steady_clock_w`: 7.641575e-05
- `obs_backpressure_steady_sequential_w`: 1.440704e-04
- `obs_backpressure_steady_combinational_w`: 3.198424e-05
- `obs_backpressure_steady_total_a`: 7.013067e-05
- `obs_backpressure_steady_annotated_pins`: 5.147000e+03
- `obs_backpressure_steady_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_reset_total_w`: 2.065926e-04
- `obs_conditioned_streaming_reset_internal_w`: 1.552273e-04
- `obs_conditioned_streaming_reset_switching_w`: 4.389479e-05
- `obs_conditioned_streaming_reset_leakage_w`: 7.470516e-06
- `obs_conditioned_streaming_reset_clock_w`: 7.641575e-05
- `obs_conditioned_streaming_reset_sequential_w`: 1.223411e-04
- `obs_conditioned_streaming_reset_combinational_w`: 7.835767e-06
- `obs_conditioned_streaming_reset_total_a`: 5.738683e-05
- `obs_conditioned_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_startup_total_w`: 2.360644e-04
- `obs_conditioned_streaming_startup_internal_w`: 1.735419e-04
- `obs_conditioned_streaming_startup_switching_w`: 5.439957e-05
- `obs_conditioned_streaming_startup_leakage_w`: 8.122919e-06
- `obs_conditioned_streaming_startup_clock_w`: 7.641575e-05
- `obs_conditioned_streaming_startup_sequential_w`: 1.353344e-04
- `obs_conditioned_streaming_startup_combinational_w`: 2.431453e-05
- `obs_conditioned_streaming_startup_total_a`: 6.557344e-05
- `obs_conditioned_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_steady_total_w`: 2.527835e-04
- `obs_conditioned_streaming_steady_internal_w`: 1.841144e-04
- `obs_conditioned_streaming_steady_switching_w`: 6.032627e-05
- `obs_conditioned_streaming_steady_leakage_w`: 8.342813e-06
- `obs_conditioned_streaming_steady_clock_w`: 7.641575e-05
- `obs_conditioned_streaming_steady_sequential_w`: 1.440897e-04
- `obs_conditioned_streaming_steady_combinational_w`: 3.227805e-05
- `obs_conditioned_streaming_steady_total_a`: 7.021764e-05
- `obs_conditioned_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_steady_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_reset_total_w`: 2.049882e-04
- `obs_disabled_clock_running_reset_internal_w`: 1.543371e-04
- `obs_disabled_clock_running_reset_switching_w`: 4.318062e-05
- `obs_disabled_clock_running_reset_leakage_w`: 7.470516e-06
- `obs_disabled_clock_running_reset_clock_w`: 7.641575e-05
- `obs_disabled_clock_running_reset_sequential_w`: 1.222803e-04
- `obs_disabled_clock_running_reset_combinational_w`: 6.292156e-06
- `obs_disabled_clock_running_reset_total_a`: 5.694117e-05
- `obs_disabled_clock_running_reset_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_reset_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_startup_total_w`: 2.112617e-04
- `obs_disabled_clock_running_startup_internal_w`: 1.583405e-04
- `obs_disabled_clock_running_startup_switching_w`: 4.509895e-05
- `obs_disabled_clock_running_startup_leakage_w`: 7.822186e-06
- `obs_disabled_clock_running_startup_clock_w`: 7.641575e-05
- `obs_disabled_clock_running_startup_sequential_w`: 1.244842e-04
- `obs_disabled_clock_running_startup_combinational_w`: 1.036174e-05
- `obs_disabled_clock_running_startup_total_a`: 5.868381e-05
- `obs_disabled_clock_running_startup_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_startup_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_steady_total_w`: 2.110263e-04
- `obs_disabled_clock_running_steady_internal_w`: 1.581670e-04
- `obs_disabled_clock_running_steady_switching_w`: 4.503664e-05
- `obs_disabled_clock_running_steady_leakage_w`: 7.822704e-06
- `obs_disabled_clock_running_steady_clock_w`: 7.641575e-05
- `obs_disabled_clock_running_steady_sequential_w`: 1.245384e-04
- `obs_disabled_clock_running_steady_combinational_w`: 1.007222e-05
- `obs_disabled_clock_running_steady_total_a`: 5.861842e-05
- `obs_disabled_clock_running_steady_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_steady_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_reset_total_w`: 2.066377e-04
- `obs_raw_streaming_reset_internal_w`: 1.551018e-04
- `obs_raw_streaming_reset_switching_w`: 4.406537e-05
- `obs_raw_streaming_reset_leakage_w`: 7.470516e-06
- `obs_raw_streaming_reset_clock_w`: 7.641575e-05
- `obs_raw_streaming_reset_sequential_w`: 1.223359e-04
- `obs_raw_streaming_reset_combinational_w`: 7.886000e-06
- `obs_raw_streaming_reset_total_a`: 5.739936e-05
- `obs_raw_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_startup_total_w`: 2.366395e-04
- `obs_raw_streaming_startup_internal_w`: 1.736847e-04
- `obs_raw_streaming_startup_switching_w`: 5.488954e-05
- `obs_raw_streaming_startup_leakage_w`: 8.065235e-06
- `obs_raw_streaming_startup_clock_w`: 7.641575e-05
- `obs_raw_streaming_startup_sequential_w`: 1.350723e-04
- `obs_raw_streaming_startup_combinational_w`: 2.515162e-05
- `obs_raw_streaming_startup_total_a`: 6.573319e-05
- `obs_raw_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_steady_total_w`: 2.538238e-04
- `obs_raw_streaming_steady_internal_w`: 1.845243e-04
- `obs_raw_streaming_steady_switching_w`: 6.095411e-05
- `obs_raw_streaming_steady_leakage_w`: 8.345465e-06
- `obs_raw_streaming_steady_clock_w`: 7.641575e-05
- `obs_raw_streaming_steady_sequential_w`: 1.440497e-04
- `obs_raw_streaming_steady_combinational_w`: 3.335835e-05
- `obs_raw_streaming_steady_total_a`: 7.050661e-05
- `obs_raw_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_steady_unannotated_pins`: 0.000000e+00

Numbers only. No spec-compliance claim is made by this record; see
`sim/characterization-digital-activity-power.md` for what the family reads
as, and what it does not establish.

## How to reproduce

```sh
python3 sim/tb/digital-sta-power/activity.py capture
python3 sim/tb/digital-sta-power/run_sta.py --activity --liberty ff_125C_3v60 --rc min --no-write
```

Records are append-only: a re-run mints a new stem. Needs `iverilog` 13.0+,
`openroad` on `PATH` and the gf180mcu PDK.

## Caveats

- **One corner** (ff_125C_3v60, interconnect `min`).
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
