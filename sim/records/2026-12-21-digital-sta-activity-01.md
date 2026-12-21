---
record: 2026-12-21-digital-sta-activity-01
date: 2026-12-21T03:52:11Z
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
  temperature: 125
  liberty: gf180mcu_fd_sc_mcu9t5v0__ss_125C_3v00
  interconnect: min (OpenRCX rule deck)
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
  spef_sha256: bf41724b45bed659ebea7a3a0969e8a227a3b0dc7d525689d7e2ecbdfe08972e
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
  path: sim/records/raw/2026-12-21-digital-sta-activity-01/
  files:
    - uniform.tcl  sha256:258f51112b7acc5a11382ab9a9c95459c7e332831813cf252c6f425de858debb
    - uniform.log  sha256:07dc62db0220dbcaf81f6d92b42d7991118cd25c0bf2be452697c35c393d925b
    - observed.tcl  sha256:317a3108cdd4c1e1569277aa4a94503789ee5a18219e49a4e6b76891926abe64
    - observed.log  sha256:8752c1d51b840102a126327bb712ee0c634cdd267c5adabb2253a8df588b8859
    - activity-manifest.json  sha256:690c287c53b91cea4abc4781d538af33b825b584375851a49754b5fe95812dea
wall_time: 9.0s
---

## Result

Power in the table is OpenSTA's `report_power` total for the named capture
window, at the 1 MHz clock, over this corner's SPEF. Internal, switching and
leakage are kept as separate columns; the same terms are the bullets below.

| workload | window | cycles | internal uW | switching uW | leakage uW | total uW | vs uniform | annotated / unannotated pins |
|---|---|---:|---:|---:|---:|---:|---:|---|
| uniform (0.25 tr/net/cycle) | -- | -- |    145.06 |     63.86 |      2.42 |    211.35 | 1.000 | n/a (global) |
| alarm-gated | reset | 8 |     97.77 |     30.60 |      2.41 |    130.78 | 0.619 | 5147 / 0 |
| alarm-gated | startup | 1040 |    108.15 |     37.60 |      2.42 |    148.16 | 0.701 | 5147 / 0 |
| alarm-gated | steady | 1024 |    105.45 |     35.46 |      2.42 |    143.32 | 0.678 | 5147 / 0 |
| backpressure | reset | 8 |     97.73 |     30.51 |      2.41 |    130.65 | 0.618 | 5147 / 0 |
| backpressure | startup | 1040 |    108.38 |     37.72 |      2.42 |    148.52 | 0.703 | 5147 / 0 |
| backpressure | steady | 1024 |    114.79 |     41.95 |      2.42 |    159.16 | 0.753 | 5147 / 0 |
| conditioned-streaming | reset | 8 |     97.76 |     30.57 |      2.41 |    130.75 | 0.619 | 5147 / 0 |
| conditioned-streaming | startup | 1040 |    108.64 |     37.92 |      2.42 |    148.98 | 0.705 | 5147 / 0 |
| conditioned-streaming | steady | 1024 |    114.91 |     42.08 |      2.42 |    159.41 | 0.754 | 5147 / 0 |
| disabled-clock-running | reset | 8 |     97.27 |     30.08 |      2.41 |    129.75 | 0.614 | 5147 / 0 |
| disabled-clock-running | startup | 1040 |     99.54 |     31.42 |      2.41 |    133.38 | 0.631 | 5147 / 0 |
| disabled-clock-running | steady | 1024 |     99.44 |     31.38 |      2.41 |    133.23 | 0.630 | 5147 / 0 |
| raw-streaming | reset | 8 |     97.69 |     30.70 |      2.41 |    130.80 | 0.619 | 5147 / 0 |
| raw-streaming | startup | 1040 |    108.71 |     38.27 |      2.42 |    149.40 | 0.707 | 5147 / 0 |
| raw-streaming | steady | 1024 |    115.15 |     42.52 |      2.42 |    160.09 | 0.757 | 5147 / 0 |

- `uniform_total_w`: 2.113473e-04
- `uniform_internal_w`: 1.450648e-04
- `uniform_switching_w`: 6.386312e-05
- `uniform_leakage_w`: 2.419391e-06
- `uniform_clock_w`: 4.756073e-05
- `uniform_sequential_w`: 1.104432e-04
- `uniform_combinational_w`: 5.334344e-05
- `uniform_total_a`: 7.044910e-05
- `obs_alarm_gated_reset_total_w`: 1.307787e-04
- `obs_alarm_gated_reset_internal_w`: 9.777225e-05
- `obs_alarm_gated_reset_switching_w`: 3.059708e-05
- `obs_alarm_gated_reset_leakage_w`: 2.409353e-06
- `obs_alarm_gated_reset_clock_w`: 4.756073e-05
- `obs_alarm_gated_reset_sequential_w`: 7.943280e-05
- `obs_alarm_gated_reset_combinational_w`: 3.785183e-06
- `obs_alarm_gated_reset_total_a`: 4.359290e-05
- `obs_alarm_gated_reset_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_reset_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_startup_total_w`: 1.481638e-04
- `obs_alarm_gated_startup_internal_w`: 1.081500e-04
- `obs_alarm_gated_startup_switching_w`: 3.759538e-05
- `obs_alarm_gated_startup_leakage_w`: 2.418357e-06
- `obs_alarm_gated_startup_clock_w`: 4.756073e-05
- `obs_alarm_gated_startup_sequential_w`: 8.732688e-05
- `obs_alarm_gated_startup_combinational_w`: 1.327609e-05
- `obs_alarm_gated_startup_total_a`: 4.938793e-05
- `obs_alarm_gated_startup_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_startup_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_steady_total_w`: 1.433192e-04
- `obs_alarm_gated_steady_internal_w`: 1.054459e-04
- `obs_alarm_gated_steady_switching_w`: 3.545521e-05
- `obs_alarm_gated_steady_leakage_w`: 2.418027e-06
- `obs_alarm_gated_steady_clock_w`: 4.756073e-05
- `obs_alarm_gated_steady_sequential_w`: 8.580960e-05
- `obs_alarm_gated_steady_combinational_w`: 9.948830e-06
- `obs_alarm_gated_steady_total_a`: 4.777307e-05
- `obs_alarm_gated_steady_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_steady_unannotated_pins`: 0.000000e+00
- `obs_backpressure_reset_total_w`: 1.306503e-04
- `obs_backpressure_reset_internal_w`: 9.773258e-05
- `obs_backpressure_reset_switching_w`: 3.050835e-05
- `obs_backpressure_reset_leakage_w`: 2.409353e-06
- `obs_backpressure_reset_clock_w`: 4.756073e-05
- `obs_backpressure_reset_sequential_w`: 7.942544e-05
- `obs_backpressure_reset_combinational_w`: 3.664140e-06
- `obs_backpressure_reset_total_a`: 4.355010e-05
- `obs_backpressure_reset_annotated_pins`: 5.147000e+03
- `obs_backpressure_reset_unannotated_pins`: 0.000000e+00
- `obs_backpressure_startup_total_w`: 1.485224e-04
- `obs_backpressure_startup_internal_w`: 1.083804e-04
- `obs_backpressure_startup_switching_w`: 3.772349e-05
- `obs_backpressure_startup_leakage_w`: 2.418510e-06
- `obs_backpressure_startup_clock_w`: 4.756073e-05
- `obs_backpressure_startup_sequential_w`: 8.741854e-05
- `obs_backpressure_startup_combinational_w`: 1.354309e-05
- `obs_backpressure_startup_total_a`: 4.950747e-05
- `obs_backpressure_startup_annotated_pins`: 5.147000e+03
- `obs_backpressure_startup_unannotated_pins`: 0.000000e+00
- `obs_backpressure_steady_total_w`: 1.591562e-04
- `obs_backpressure_steady_internal_w`: 1.147871e-04
- `obs_backpressure_steady_switching_w`: 4.194709e-05
- `obs_backpressure_steady_leakage_w`: 2.421941e-06
- `obs_backpressure_steady_clock_w`: 4.756073e-05
- `obs_backpressure_steady_sequential_w`: 9.309384e-05
- `obs_backpressure_steady_combinational_w`: 1.850159e-05
- `obs_backpressure_steady_total_a`: 5.305207e-05
- `obs_backpressure_steady_annotated_pins`: 5.147000e+03
- `obs_backpressure_steady_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_reset_total_w`: 1.307461e-04
- `obs_conditioned_streaming_reset_internal_w`: 9.776356e-05
- `obs_conditioned_streaming_reset_switching_w`: 3.057325e-05
- `obs_conditioned_streaming_reset_leakage_w`: 2.409353e-06
- `obs_conditioned_streaming_reset_clock_w`: 4.756073e-05
- `obs_conditioned_streaming_reset_sequential_w`: 7.943280e-05
- `obs_conditioned_streaming_reset_combinational_w`: 3.752671e-06
- `obs_conditioned_streaming_reset_total_a`: 4.358203e-05
- `obs_conditioned_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_startup_total_w`: 1.489819e-04
- `obs_conditioned_streaming_startup_internal_w`: 1.086404e-04
- `obs_conditioned_streaming_startup_switching_w`: 3.792356e-05
- `obs_conditioned_streaming_startup_leakage_w`: 2.417995e-06
- `obs_conditioned_streaming_startup_clock_w`: 4.756073e-05
- `obs_conditioned_streaming_startup_sequential_w`: 8.763169e-05
- `obs_conditioned_streaming_startup_combinational_w`: 1.378942e-05
- `obs_conditioned_streaming_startup_total_a`: 4.966063e-05
- `obs_conditioned_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_steady_total_w`: 1.594053e-04
- `obs_conditioned_streaming_steady_internal_w`: 1.149065e-04
- `obs_conditioned_streaming_steady_switching_w`: 4.207815e-05
- `obs_conditioned_streaming_steady_leakage_w`: 2.420674e-06
- `obs_conditioned_streaming_steady_clock_w`: 4.756073e-05
- `obs_conditioned_streaming_steady_sequential_w`: 9.311406e-05
- `obs_conditioned_streaming_steady_combinational_w`: 1.873053e-05
- `obs_conditioned_streaming_steady_total_a`: 5.313510e-05
- `obs_conditioned_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_steady_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_reset_total_w`: 1.297511e-04
- `obs_disabled_clock_running_reset_internal_w`: 9.726617e-05
- `obs_disabled_clock_running_reset_switching_w`: 3.007564e-05
- `obs_disabled_clock_running_reset_leakage_w`: 2.409353e-06
- `obs_disabled_clock_running_reset_clock_w`: 4.756073e-05
- `obs_disabled_clock_running_reset_sequential_w`: 7.939545e-05
- `obs_disabled_clock_running_reset_combinational_w`: 2.795043e-06
- `obs_disabled_clock_running_reset_total_a`: 4.325037e-05
- `obs_disabled_clock_running_reset_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_reset_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_startup_total_w`: 1.333772e-04
- `obs_disabled_clock_running_startup_internal_w`: 9.954097e-05
- `obs_disabled_clock_running_startup_switching_w`: 3.142185e-05
- `obs_disabled_clock_running_startup_leakage_w`: 2.414401e-06
- `obs_disabled_clock_running_startup_clock_w`: 4.756073e-05
- `obs_disabled_clock_running_startup_sequential_w`: 8.063507e-05
- `obs_disabled_clock_running_startup_combinational_w`: 5.181412e-06
- `obs_disabled_clock_running_startup_total_a`: 4.445907e-05
- `obs_disabled_clock_running_startup_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_startup_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_steady_total_w`: 1.332300e-04
- `obs_disabled_clock_running_steady_internal_w`: 9.943752e-05
- `obs_disabled_clock_running_steady_switching_w`: 3.137812e-05
- `obs_disabled_clock_running_steady_leakage_w`: 2.414401e-06
- `obs_disabled_clock_running_steady_clock_w`: 4.756073e-05
- `obs_disabled_clock_running_steady_sequential_w`: 8.067320e-05
- `obs_disabled_clock_running_steady_combinational_w`: 4.996089e-06
- `obs_disabled_clock_running_steady_total_a`: 4.441000e-05
- `obs_disabled_clock_running_steady_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_steady_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_reset_total_w`: 1.307963e-04
- `obs_raw_streaming_reset_internal_w`: 9.769179e-05
- `obs_raw_streaming_reset_switching_w`: 3.069519e-05
- `obs_raw_streaming_reset_leakage_w`: 2.409353e-06
- `obs_raw_streaming_reset_clock_w`: 4.756073e-05
- `obs_raw_streaming_reset_sequential_w`: 7.943039e-05
- `obs_raw_streaming_reset_combinational_w`: 3.805282e-06
- `obs_raw_streaming_reset_total_a`: 4.359877e-05
- `obs_raw_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_startup_total_w`: 1.493984e-04
- `obs_raw_streaming_startup_internal_w`: 1.087141e-04
- `obs_raw_streaming_startup_switching_w`: 3.826634e-05
- `obs_raw_streaming_startup_leakage_w`: 2.417965e-06
- `obs_raw_streaming_startup_clock_w`: 4.756073e-05
- `obs_raw_streaming_startup_sequential_w`: 8.745994e-05
- `obs_raw_streaming_startup_combinational_w`: 1.437773e-05
- `obs_raw_streaming_startup_total_a`: 4.979947e-05
- `obs_raw_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_steady_total_w`: 1.600853e-04
- `obs_raw_streaming_steady_internal_w`: 1.151459e-04
- `obs_raw_streaming_steady_switching_w`: 4.251802e-05
- `obs_raw_streaming_steady_leakage_w`: 2.421450e-06
- `obs_raw_streaming_steady_clock_w`: 4.756073e-05
- `obs_raw_streaming_steady_sequential_w`: 9.308272e-05
- `obs_raw_streaming_steady_combinational_w`: 1.944196e-05
- `obs_raw_streaming_steady_total_a`: 5.336177e-05
- `obs_raw_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_steady_unannotated_pins`: 0.000000e+00

Numbers only. No spec-compliance claim is made by this record; see
`sim/characterization-digital-activity-power.md` for what the family reads
as, and what it does not establish.

## How to reproduce

```sh
python3 sim/tb/digital-sta-power/activity.py capture
python3 sim/tb/digital-sta-power/run_sta.py --activity --liberty ss_125C_3v00 --rc min --no-write
```

Records are append-only: a re-run mints a new stem. Needs `iverilog` 13.0+,
`openroad` on `PATH` and the gf180mcu PDK.

## Caveats

- **One corner** (ss_125C_3v00, interconnect `min`).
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
