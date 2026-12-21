---
record: 2026-12-21-digital-sta-activity-05
date: 2026-12-21T03:52:47Z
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
  temperature: -40
  liberty: gf180mcu_fd_sc_mcu9t5v0__ss_n40C_3v00
  interconnect: nom (OpenRCX rule deck)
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
  spef_sha256: 75da165b35805a083dd98258d1ef3287b80e5508513eb4748c336a2391c45a93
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
  path: sim/records/raw/2026-12-21-digital-sta-activity-05/
  files:
    - uniform.tcl  sha256:2380cf2b6c1d4c9268943bbb92f94774ed0e25560ec2f44b3583e7ca0f6a2b0d
    - uniform.log  sha256:974f518e4d079a064ee342fbe01bdf6e093d2e9938ebd78056a7b8e9e2c7303f
    - observed.tcl  sha256:0b1b9135fefd00574ad14ae8d4f59fdb27c65fe6fee25cfa3cf05848ce9fea68
    - observed.log  sha256:7f264d0d9c4eae22bad8639436f2c35d5c3a5cad63f8d8ea59121eb35206f33c
    - activity-manifest.json  sha256:690c287c53b91cea4abc4781d538af33b825b584375851a49754b5fe95812dea
wall_time: 9.0s
---

## Result

Power in the table is OpenSTA's `report_power` total for the named capture
window, at the 1 MHz clock, over this corner's SPEF. Internal, switching and
leakage are kept as separate columns; the same terms are the bullets below.

| workload | window | cycles | internal uW | switching uW | leakage uW | total uW | vs uniform | annotated / unannotated pins |
|---|---|---:|---:|---:|---:|---:|---:|---|
| uniform (0.25 tr/net/cycle) | -- | -- |    134.73 |     64.56 |      0.18 |    199.47 | 1.000 | n/a (global) |
| alarm-gated | reset | 8 |     91.91 |     30.86 |      0.18 |    122.94 | 0.616 | 5147 / 0 |
| alarm-gated | startup | 1040 |    101.27 |     37.86 |      0.18 |    139.32 | 0.698 | 5147 / 0 |
| alarm-gated | steady | 1024 |     98.84 |     35.72 |      0.18 |    134.74 | 0.676 | 5147 / 0 |
| backpressure | reset | 8 |     91.87 |     30.77 |      0.18 |    122.81 | 0.616 | 5147 / 0 |
| backpressure | startup | 1040 |    101.48 |     37.99 |      0.18 |    139.65 | 0.700 | 5147 / 0 |
| backpressure | steady | 1024 |    107.29 |     42.24 |      0.18 |    149.72 | 0.751 | 5147 / 0 |
| conditioned-streaming | reset | 8 |     91.90 |     30.83 |      0.18 |    122.91 | 0.616 | 5147 / 0 |
| conditioned-streaming | startup | 1040 |    101.72 |     38.19 |      0.18 |    140.09 | 0.702 | 5147 / 0 |
| conditioned-streaming | steady | 1024 |    107.40 |     42.37 |      0.18 |    149.96 | 0.752 | 5147 / 0 |
| disabled-clock-running | reset | 8 |     91.45 |     30.33 |      0.18 |    121.96 | 0.611 | 5147 / 0 |
| disabled-clock-running | startup | 1040 |     93.46 |     31.65 |      0.18 |    125.29 | 0.628 | 5147 / 0 |
| disabled-clock-running | steady | 1024 |     93.36 |     31.61 |      0.18 |    125.15 | 0.627 | 5147 / 0 |
| raw-streaming | reset | 8 |     91.83 |     30.95 |      0.18 |    122.96 | 0.616 | 5147 / 0 |
| raw-streaming | startup | 1040 |    101.78 |     38.54 |      0.18 |    140.50 | 0.704 | 5147 / 0 |
| raw-streaming | steady | 1024 |    107.62 |     42.82 |      0.18 |    150.62 | 0.755 | 5147 / 0 |

- `uniform_total_w`: 1.994655e-04
- `uniform_internal_w`: 1.347267e-04
- `uniform_switching_w`: 6.455603e-05
- `uniform_leakage_w`: 1.827390e-07
- `uniform_clock_w`: 4.419876e-05
- `uniform_sequential_w`: 1.047961e-04
- `uniform_combinational_w`: 5.047069e-05
- `uniform_total_a`: 6.648850e-05
- `obs_alarm_gated_reset_total_w`: 1.229389e-04
- `obs_alarm_gated_reset_internal_w`: 9.190625e-05
- `obs_alarm_gated_reset_switching_w`: 3.085555e-05
- `obs_alarm_gated_reset_leakage_w`: 1.770926e-07
- `obs_alarm_gated_reset_clock_w`: 4.419876e-05
- `obs_alarm_gated_reset_sequential_w`: 7.548881e-05
- `obs_alarm_gated_reset_combinational_w`: 3.251299e-06
- `obs_alarm_gated_reset_total_a`: 4.097963e-05
- `obs_alarm_gated_reset_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_reset_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_startup_total_w`: 1.393152e-04
- `obs_alarm_gated_startup_internal_w`: 1.012741e-04
- `obs_alarm_gated_startup_switching_w`: 3.785950e-05
- `obs_alarm_gated_startup_leakage_w`: 1.816961e-07
- `obs_alarm_gated_startup_clock_w`: 4.419876e-05
- `obs_alarm_gated_startup_sequential_w`: 8.305272e-05
- `obs_alarm_gated_startup_combinational_w`: 1.206380e-05
- `obs_alarm_gated_startup_total_a`: 4.643840e-05
- `obs_alarm_gated_startup_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_startup_unannotated_pins`: 0.000000e+00
- `obs_alarm_gated_steady_total_w`: 1.347396e-04
- `obs_alarm_gated_steady_internal_w`: 9.884007e-05
- `obs_alarm_gated_steady_switching_w`: 3.571810e-05
- `obs_alarm_gated_steady_leakage_w`: 1.813940e-07
- `obs_alarm_gated_steady_clock_w`: 4.419876e-05
- `obs_alarm_gated_steady_sequential_w`: 8.161176e-05
- `obs_alarm_gated_steady_combinational_w`: 8.929061e-06
- `obs_alarm_gated_steady_total_a`: 4.491320e-05
- `obs_alarm_gated_steady_annotated_pins`: 5.147000e+03
- `obs_alarm_gated_steady_unannotated_pins`: 0.000000e+00
- `obs_backpressure_reset_total_w`: 1.228124e-04
- `obs_backpressure_reset_internal_w`: 9.186802e-05
- `obs_backpressure_reset_switching_w`: 3.076728e-05
- `obs_backpressure_reset_leakage_w`: 1.770926e-07
- `obs_backpressure_reset_clock_w`: 4.419876e-05
- `obs_backpressure_reset_sequential_w`: 7.548190e-05
- `obs_backpressure_reset_combinational_w`: 3.131707e-06
- `obs_backpressure_reset_total_a`: 4.093747e-05
- `obs_backpressure_reset_annotated_pins`: 5.147000e+03
- `obs_backpressure_reset_unannotated_pins`: 0.000000e+00
- `obs_backpressure_startup_total_w`: 1.396508e-04
- `obs_backpressure_startup_internal_w`: 1.014807e-04
- `obs_backpressure_startup_switching_w`: 3.798830e-05
- `obs_backpressure_startup_leakage_w`: 1.818443e-07
- `obs_backpressure_startup_clock_w`: 4.419876e-05
- `obs_backpressure_startup_sequential_w`: 8.313799e-05
- `obs_backpressure_startup_combinational_w`: 1.231406e-05
- `obs_backpressure_startup_total_a`: 4.655027e-05
- `obs_backpressure_startup_annotated_pins`: 5.147000e+03
- `obs_backpressure_startup_unannotated_pins`: 0.000000e+00
- `obs_backpressure_steady_total_w`: 1.497163e-04
- `obs_backpressure_steady_internal_w`: 1.072938e-04
- `obs_backpressure_steady_switching_w`: 4.223842e-05
- `obs_backpressure_steady_leakage_w`: 1.840024e-07
- `obs_backpressure_steady_clock_w`: 4.419876e-05
- `obs_backpressure_steady_sequential_w`: 8.851348e-05
- `obs_backpressure_steady_combinational_w`: 1.700404e-05
- `obs_backpressure_steady_total_a`: 4.990543e-05
- `obs_backpressure_steady_annotated_pins`: 5.147000e+03
- `obs_backpressure_steady_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_reset_total_w`: 1.229064e-04
- `obs_conditioned_streaming_reset_internal_w`: 9.189773e-05
- `obs_conditioned_streaming_reset_switching_w`: 3.083154e-05
- `obs_conditioned_streaming_reset_leakage_w`: 1.770926e-07
- `obs_conditioned_streaming_reset_clock_w`: 4.419876e-05
- `obs_conditioned_streaming_reset_sequential_w`: 7.548880e-05
- `obs_conditioned_streaming_reset_combinational_w`: 3.218768e-06
- `obs_conditioned_streaming_reset_total_a`: 4.096880e-05
- `obs_conditioned_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_startup_total_w`: 1.400919e-04
- `obs_conditioned_streaming_startup_internal_w`: 1.017202e-04
- `obs_conditioned_streaming_startup_switching_w`: 3.819016e-05
- `obs_conditioned_streaming_startup_leakage_w`: 1.815581e-07
- `obs_conditioned_streaming_startup_clock_w`: 4.419876e-05
- `obs_conditioned_streaming_startup_sequential_w`: 8.334846e-05
- `obs_conditioned_streaming_startup_combinational_w`: 1.254471e-05
- `obs_conditioned_streaming_startup_total_a`: 4.669730e-05
- `obs_conditioned_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_conditioned_streaming_steady_total_w`: 1.499595e-04
- `obs_conditioned_streaming_steady_internal_w`: 1.074043e-04
- `obs_conditioned_streaming_steady_switching_w`: 4.237186e-05
- `obs_conditioned_streaming_steady_leakage_w`: 1.833469e-07
- `obs_conditioned_streaming_steady_clock_w`: 4.419876e-05
- `obs_conditioned_streaming_steady_sequential_w`: 8.853903e-05
- `obs_conditioned_streaming_steady_combinational_w`: 1.722170e-05
- `obs_conditioned_streaming_steady_total_a`: 4.998650e-05
- `obs_conditioned_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_conditioned_streaming_steady_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_reset_total_w`: 1.219566e-04
- `obs_disabled_clock_running_reset_internal_w`: 9.145074e-05
- `obs_disabled_clock_running_reset_switching_w`: 3.032877e-05
- `obs_disabled_clock_running_reset_leakage_w`: 1.770926e-07
- `obs_disabled_clock_running_reset_clock_w`: 4.419876e-05
- `obs_disabled_clock_running_reset_sequential_w`: 7.545433e-05
- `obs_disabled_clock_running_reset_combinational_w`: 2.303499e-06
- `obs_disabled_clock_running_reset_total_a`: 4.065220e-05
- `obs_disabled_clock_running_reset_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_reset_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_startup_total_w`: 1.252857e-04
- `obs_disabled_clock_running_startup_internal_w`: 9.345719e-05
- `obs_disabled_clock_running_startup_switching_w`: 3.164928e-05
- `obs_disabled_clock_running_startup_leakage_w`: 1.792594e-07
- `obs_disabled_clock_running_startup_clock_w`: 4.419876e-05
- `obs_disabled_clock_running_startup_sequential_w`: 7.664513e-05
- `obs_disabled_clock_running_startup_combinational_w`: 4.441873e-06
- `obs_disabled_clock_running_startup_total_a`: 4.176190e-05
- `obs_disabled_clock_running_startup_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_startup_unannotated_pins`: 0.000000e+00
- `obs_disabled_clock_running_steady_total_w`: 1.251494e-04
- `obs_disabled_clock_running_steady_internal_w`: 9.336496e-05
- `obs_disabled_clock_running_steady_switching_w`: 3.160513e-05
- `obs_disabled_clock_running_steady_leakage_w`: 1.792588e-07
- `obs_disabled_clock_running_steady_clock_w`: 4.419876e-05
- `obs_disabled_clock_running_steady_sequential_w`: 7.668310e-05
- `obs_disabled_clock_running_steady_combinational_w`: 4.267475e-06
- `obs_disabled_clock_running_steady_total_a`: 4.171647e-05
- `obs_disabled_clock_running_steady_annotated_pins`: 5.147000e+03
- `obs_disabled_clock_running_steady_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_reset_total_w`: 1.229609e-04
- `obs_raw_streaming_reset_internal_w`: 9.183054e-05
- `obs_raw_streaming_reset_switching_w`: 3.095331e-05
- `obs_raw_streaming_reset_leakage_w`: 1.770926e-07
- `obs_raw_streaming_reset_clock_w`: 4.419876e-05
- `obs_raw_streaming_reset_sequential_w`: 7.548679e-05
- `obs_raw_streaming_reset_combinational_w`: 3.275379e-06
- `obs_raw_streaming_reset_total_a`: 4.098697e-05
- `obs_raw_streaming_reset_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_reset_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_startup_total_w`: 1.405047e-04
- `obs_raw_streaming_startup_internal_w`: 1.017796e-04
- `obs_raw_streaming_startup_switching_w`: 3.854351e-05
- `obs_raw_streaming_startup_leakage_w`: 1.815729e-07
- `obs_raw_streaming_startup_clock_w`: 4.419876e-05
- `obs_raw_streaming_startup_sequential_w`: 8.317990e-05
- `obs_raw_streaming_startup_combinational_w`: 1.312612e-05
- `obs_raw_streaming_startup_total_a`: 4.683490e-05
- `obs_raw_streaming_startup_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_startup_unannotated_pins`: 0.000000e+00
- `obs_raw_streaming_steady_total_w`: 1.506204e-04
- `obs_raw_streaming_steady_internal_w`: 1.076158e-04
- `obs_raw_streaming_steady_switching_w`: 4.282067e-05
- `obs_raw_streaming_steady_leakage_w`: 1.839049e-07
- `obs_raw_streaming_steady_clock_w`: 4.419876e-05
- `obs_raw_streaming_steady_sequential_w`: 8.850499e-05
- `obs_raw_streaming_steady_combinational_w`: 1.791657e-05
- `obs_raw_streaming_steady_total_a`: 5.020680e-05
- `obs_raw_streaming_steady_annotated_pins`: 5.147000e+03
- `obs_raw_streaming_steady_unannotated_pins`: 0.000000e+00

Numbers only. No spec-compliance claim is made by this record; see
`sim/characterization-digital-activity-power.md` for what the family reads
as, and what it does not establish.

## How to reproduce

```sh
python3 sim/tb/digital-sta-power/activity.py capture
python3 sim/tb/digital-sta-power/run_sta.py --activity --liberty ss_n40C_3v00 --rc nom --no-write
```

Records are append-only: a re-run mints a new stem. Needs `iverilog` 13.0+,
`openroad` on `PATH` and the gf180mcu PDK.

## Caveats

- **One corner** (ss_n40C_3v00, interconnect `nom`).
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
