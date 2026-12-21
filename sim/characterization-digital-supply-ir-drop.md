# DC voltage loss on the digital supply and return: docking path and power grid

Status: derivation complete for issue [#464]. This document quantifies how
much DC voltage the placed digital section loses between the chip pins and
its standard-cell rails, on both `vddd` and `vss`. It covers the external
docking path the composed floorplan draws into `digital` ([#224]) and the
parallel paths of the section's own power grid. It changes no spec row, no
decision record and no signoff item.

**Verdict at the ratified rate: not material.** At DR-0003's 1 MHz rate the
cross-corner upper bound on local supply collapse (the `vddd` drop plus the
`vss` rise that the cells see together) is **6.4 mV**. The worst per-corner
estimate is **2.8 mV** (`ff_125C_3v60/rc-max`). Both are below the 33 mV
yardstick the analog return analysis already uses. Idle (leakage only) is
about 0.14 mV. The digital load adds at most **0.14 mV** to the offset the
analog taps see on the shared `vss` trunk.

**Not covered at the 20 MHz implementation clock.** The place-and-route
clock constraint is not an operating rate this design ratifies. At 20 MHz
the same records give about 1.8 mA, a 51 mV estimate and a 120 mV bound.
That result is kept below and labelled as failed. Any proposal to run the
digital section near its implementation clock would have to revisit the
docking path first.

The numbers come from the generated block below. `--check` fails if that
block no longer matches its inputs. If the block changes, re-read this prose
against it.

## 1. Why the digital section needs its own model

`sim/tools/vss_trunk_ir_drop.py` ([#234],
[`characterization-vss-trunk-ir-drop.md`](characterization-vss-trunk-ir-drop.md))
prices the shared `vss` return as a series chain: one trunk segment and one
riser per analog tap. It deliberately excludes `digital` because that
region's power grid is a mesh, and a chain would misstate it. This document
does not change that analysis or its coverage. It adds the model that the
analog tool declined to approximate: a nodal resistor-network solve
(`sim/tools/_resistor_network.py`) over the real mesh, joined to the real
docking path.

## 2. What the network contains

Each net is one network, built at run time from committed geometry. Nothing
in it is transcribed by hand.

- **External feed.** This is every Metal3/Metal4/Metal5 rectangle and every
  Via3/Via4 cut that `layout.floorplan.interregion.wiring_plan()` draws for
  the net. `vss_trunk_ir_drop.py` already evaluates the same function over
  the committed `reports/compose.json` and `area.json`. The path runs from
  the chip pin along the Metal4 trunk to the `digital` riser. From there it
  goes through a four-cut Via3 row, the 2 um wide Metal3 riser on the stack's
  east flank ([#803]), a 16-cut Via3 and a 16-cut Via4 array at the riser
  top, and the Metal5 dock onto the east end of the net's lowest strap.
- **Internal grid.** This is every `SPECIALNETS` wire and via of the net in
  `layout/digital/trng_top.def`. Per net that is 4 Metal5 straps, 8 Metal4
  straps and 38 Metal1 follow-pin rails. The vias are a 16-cut Via4 array at
  each of the 32 strap crossings, plus a 16-cut Via1/Via2/Via3 stack at each
  of the 304 rail-to-strap crossings. Each array is priced per cut from the
  DEF's own `VIAS ... ROWCOL`.
- **Joins** are geometric. A via joins the conductors of its two layers that
  contain its centre. Two same-layer conductors join where they overlap,
  which is how the Metal5 dock meets its strap. The network must be a single
  connected piece. A missing via, a missing dock or a rail without vias is
  rejected (section 6).

The block below lists the external feed element by element. On both nets it
is dominated by the Metal3 riser and the four-cut Via3 row at the trunk.
Together with the rest of the feed that is about 9 ohm nominal and 15 ohm in
the high-resistance variant for `vddd` (about 8 and 12 ohm for `vss`), against
a grid whose internal share is about 1-2 ohm under uniform allocation. The
plan tags each cut of one landing with a shared `_array` id, and the model
prices the cuts of one id as n parallel cuts at their centroid.

## 3. Resistance sources and assumptions

- **Sheet and via resistance** come from the gf180mcu magic technology
  file's extraction tables (`libs.tech/magic/gf180mcuD.tech`, at the PDK
  revision every digital record here pins; its sha256 is in the provenance
  block). Two variants are used. The nominal one is `variants ()`: 0.090
  ohm/sq for Metal1-4, 0.060 ohm/sq for Metal5 and 4.5 ohm per via cut. Its
  metal values are identical to the `klt` gf180mcu deck's curated
  `PARASITICS`. The high-resistance one is `variants (hrhc),(hrlc)`: 0.104
  and 0.070 ohm/sq, and 15 ohm per cut. The low-resistance variant prices
  vias at 0 ohm. It is not used: a zero-ohm via cannot be priced, and it is
  not the conservative direction in any case.
- **Temperature.** The tech file carries no temperature coefficient. The
  analysis therefore applies an *assumed* 0.004/K above 25 C (a typical
  aluminium-interconnect figure, not a PDK value). This gives a 1.40x factor
  at +125 C. No credit is taken below 25 C.
- The `klt` deck carries no via resistance or resistance corners. That gap
  is filed generically upstream as klayout-tools#3053, so these values are
  restated here with their source rather than read from the tool.

## 4. Current sources and allocations

- **Digital load.** The current-DEF `digital-sta-power` family supplies the
  digital load: 15 corners at gate level (DR-0021), selected through
  `digital_corner_characterization.load()`, which refuses records of any
  other DEF revision. *Active* is the record's 1 MHz total power at uniform
  0.25 activity, divided by that corner's deck voltage. *Idle* is the
  record's leakage current. *Stress* is the record's 20 MHz total. The
  measured workloads of [#453]
  ([`characterization-digital-activity-power.md`](characterization-digital-activity-power.md))
  stay at or below 0.759x the uniform baseline at every corner, so the
  uniform figure is the conservative one.
- **Where the current is drawn** inside the grid is not known at cell
  resolution, so two allocations are reported, and neither is a per-cell
  measurement:
  - *Uniform.* Every standard-cell row draws the same current, spread
    evenly along the row, from the rail on each of its edges. The
    distributed load along each rail segment is solved exactly, with no
    lumping error.
  - *Allocation-free bound.* The whole current is drawn at the one point on
    the rails with the highest effective resistance to the pin. In a
    resistor network no node's offset can exceed the total current times
    that resistance, so this bound holds for any allocation with the same
    total.
- **Analog load on the shared `vss` trunk.** This is
  `vss_trunk_ir_drop.py`'s own current profile, injected at the three analog
  taps. The profile and its corners are in the provenance block. The
  profile's own allocation assumptions are disclosed in that tool and are
  not repeated here.
- **Cross-corner bound.** The bound combines the high-resistance variant,
  the largest derating factor and the family's largest current. It is
  labelled as a bound because no single PVT corner produces it.

## 5. Results

<!-- digital-supply-ir-drop:begin (generated by sim/tools/digital_supply_ir_drop.py; do not edit) -->

### Provenance (pinned inputs; any change stales this block)

```json
{
 "connectivity": {
  "erc_status": "clean",
  "klt_version": "0.10.9",
  "nets_checked": [
   "vddd",
   "vss"
  ],
  "report": "layout/floorplan/reports/erc-supply.json"
 },
 "current": {
  "activity": "uniform 0.25 transitions/net/cycle, duty 0.5",
  "analog_profile": {
   "active_corner": {
    "process": "ff",
    "temperature_c": -40,
    "voltage_v": 3.63
   },
   "active_uw": {
    "liveness_taps_uw": 81.0,
    "ring_pair_uw": 489.9,
    "sampler_flops_uw": 16.88
   },
   "idle_corner": {
    "process": "ff",
    "temperature_c": 125,
    "voltage_v": 3.63
   },
   "idle_total_na": 136.8,
   "source": "sim/tools/vss_trunk_ir_drop.py"
  },
  "family": "digital-sta-power (gate level, DR-0021), current DEF only",
  "rates": {
   "active": "1 MHz",
   "idle": "leakage",
   "stress": "20 MHz"
  },
  "records": [
   {
    "corner": "ff_125C_3v60/rc-max",
    "record": "2026-12-21-digital-sta-power-12",
    "sha256": "a405eccd1ccd3a508670f2ad4192f9ab314892032c5c332af70466484de6884d"
   },
   {
    "corner": "ff_125C_3v60/rc-min",
    "record": "2026-12-21-digital-sta-power-10",
    "sha256": "49dc32d5f263ff4eb62cf25ed579a0bf0b4c30b8f09116345f8c3b73a3234931"
   },
   {
    "corner": "ff_125C_3v60/rc-nom",
    "record": "2026-12-21-digital-sta-power-11",
    "sha256": "13092d6f51c7f1727a5488fc7df88e5e5881536315509bfc36b8dae35a564964"
   },
   {
    "corner": "ff_n40C_3v60/rc-max",
    "record": "2026-12-21-digital-sta-power-15",
    "sha256": "aaa36ca6c27312f0b22dcbaf3da7353db3e3ed0f82ed15ae4b38c986ed0547f9"
   },
   {
    "corner": "ff_n40C_3v60/rc-min",
    "record": "2026-12-21-digital-sta-power-13",
    "sha256": "0056703aa435600d7be5a684173c274bbd031423117666b2726d23c5a34658aa"
   },
   {
    "corner": "ff_n40C_3v60/rc-nom",
    "record": "2026-12-21-digital-sta-power-14",
    "sha256": "f0f15f5bc599c4622e8f76355c57dbcfeb003d362a14eacdcd72ccd394f9125a"
   },
   {
    "corner": "ss_125C_3v00/rc-max",
    "record": "2026-12-21-digital-sta-power-03",
    "sha256": "c2fbe59606744ed60ea628de5aedbfe433e90b70f74c6414dc5f5a8ebe086f09"
   },
   {
    "corner": "ss_125C_3v00/rc-min",
    "record": "2026-12-21-digital-sta-power-01",
    "sha256": "eb7c0985510295617fced98c62123dcbf297e7512333deea37e50954c5c070eb"
   },
   {
    "corner": "ss_125C_3v00/rc-nom",
    "record": "2026-12-21-digital-sta-power-02",
    "sha256": "3114e29afa3f0a2171fb84e0d99bcd52e583a516158c0ed0a261e50134e73e25"
   },
   {
    "corner": "ss_n40C_3v00/rc-max",
    "record": "2026-12-21-digital-sta-power-06",
    "sha256": "6555b46b36a2ce5b556eeb24a31cf3bf67d781b8cf431f833195c440a266363d"
   },
   {
    "corner": "ss_n40C_3v00/rc-min",
    "record": "2026-12-21-digital-sta-power-04",
    "sha256": "c9472a09e06f86f8b3dcf3ca7be30c8b8484261be2929a1aec4617cb546ffe1d"
   },
   {
    "corner": "ss_n40C_3v00/rc-nom",
    "record": "2026-12-21-digital-sta-power-05",
    "sha256": "e6ad63a3e9c7164229cdd50ddf019f82365fe5a5d4f7380d13736bc6e6c189a4"
   },
   {
    "corner": "tt_025C_3v30/rc-max",
    "record": "2026-12-21-digital-sta-power-09",
    "sha256": "7dfbc5d0ed37213b635a8963f44400296614ec8de7f7a8b91419f817069202fc"
   },
   {
    "corner": "tt_025C_3v30/rc-min",
    "record": "2026-12-21-digital-sta-power-07",
    "sha256": "a788d89fc8039f7a5b5a573d104fed0d519c10baf1338636ce5ce4eb16c96344"
   },
   {
    "corner": "tt_025C_3v30/rc-nom",
    "record": "2026-12-21-digital-sta-power-08",
    "sha256": "923d46c714c10e206627e2bd26486fddc6004b8e0290f0b35f610ed1f6226563"
   }
  ]
 },
 "geometry": {
  "layout/digital/trng_top.def": {
   "git_blob_sha": "e09f4ec0fe0a85dab1f5ac827b171fba03ef8497"
  },
  "layout/floorplan/reports/area.json": {
   "sha256": "ce595d39ddbe154a66d704c1253c78882a89f51917028ec93b1d3bfd320524c8"
  },
  "layout/floorplan/reports/compose.json": {
   "sha256": "a4b044bbaa935acf10a57c425a0861298072c3fe05c9ff2cfba4e5df8a4e00bf"
  },
  "layout/floorplan/reports/interregion.json": {
   "sha256": "baf7e5f7908107100760216858fd62237f010a4477818648bdec06488ee58c3d"
  },
  "layout/floorplan/trng_floorplan.gds": {
   "sha256": "0eeae574b103963f3712762c4a17fb2680c0205b7707dfd4777751e75dd0972e"
  },
  "wiring_plan(vddd, vss) shapes+routes": {
   "sha256": "f09b5218335bf2ee8c8a95660f61e7b388e94a33c7645a4cef01324d3e4984e5"
  }
 },
 "resistance": {
  "assumed_tcr_per_k": 0.004,
  "source": {
   "file": "libs.tech/magic/gf180mcuD.tech",
   "pdk": "gf180mcuD @ c6d73a35f524070e85faff4a6a9eef49553ebc2b",
   "sha256": "9340f8c2f97407281edc089363eda2ad369cdf5d2db8df6afcbf862162e4eafa"
  },
  "tcr_reference_c": 25.0,
  "variants": {
   "high": {
    "sheet_ohm_sq": {
     "Metal1": 0.104,
     "Metal2": 0.104,
     "Metal3": 0.104,
     "Metal4": 0.104,
     "Metal5": 0.07
    },
    "tech_block": "variants (hrhc),(hrlc)",
    "via_ohm_per_cut": {
     "Via1": 15.0,
     "Via2": 15.0,
     "Via3": 15.0,
     "Via4": 15.0
    }
   },
   "nominal": {
    "sheet_ohm_sq": {
     "Metal1": 0.09,
     "Metal2": 0.09,
     "Metal3": 0.09,
     "Metal4": 0.09,
     "Metal5": 0.06
    },
    "tech_block": "variants ()",
    "via_ohm_per_cut": {
     "Via1": 4.5,
     "Via2": 4.5,
     "Via3": 4.5,
     "Via4": 4.5
    }
   }
  }
 }
}
```

### Network and unit response (per ampere of digital current, 25 C)

| net | resistance variant | external feed (ohm) | internal, uniform (ohm) | internal, allocation-free bound (ohm) | rails | Metal4 / Metal5 straps | DEF via arrays | nodes |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `vddd` | nominal | 9.590 | 1.036 | 7.294 | 37 | 8 / 4 | 920 | 1255 |
| `vddd` | high | 14.759 | 1.409 | 9.670 | 37 | 8 / 4 | 920 | 1255 |
| `vss` | nominal | 7.565 | 1.425 | 7.176 | 38 | 8 / 4 | 944 | 1293 |
| `vss` | high | 12.419 | 1.854 | 9.514 | 38 | 8 / 4 | 944 | 1293 |

External feed, element by element, chip pin first (nominal / high, ohm):

| net | element | nominal | high |
|---|---|---:|---:|
| `vddd` | metal4 wiring-plan rect, 3.00 um x 0.30 um | 0.900 | 1.040 |
| `vddd` | via3 array x4 | 1.125 | 3.750 |
| `vddd` | metal3 wiring-plan rect, 150.18 um x 2.00 um | 6.758 | 7.809 |
| `vddd` | via3 array x16 | 0.281 | 0.938 |
| `vddd` | via4 array x16 | 0.281 | 0.938 |
| `vddd` | metal5 wiring-plan rect, 18.23 um x 4.48 um | 0.244 | 0.285 |
| `vss` | metal4 wiring-plan rect, 3.00 um x 0.30 um | 0.900 | 1.040 |
| `vss` | via3 array x4 | 1.125 | 3.750 |
| `vss` | metal3 wiring-plan rect, 106.08 um x 2.00 um | 4.774 | 5.516 |
| `vss` | via3 array x16 | 0.281 | 0.938 |
| `vss` | via4 array x16 | 0.281 | 0.938 |
| `vss` | metal5 wiring-plan rect, 15.23 um x 4.48 um | 0.204 | 0.238 |

Worst points (composed frame, um): `vddd` uniform at [147.99, 418.2], bound at [147.99, 418.2]; `vss` uniform at [147.99, 413.16], bound at [522.07, 423.24].

Analog return's own offset at the `digital` dock on the shared `vss` trunk: nominal active 0.146 mV, nominal idle 0.000 mV, high active 0.168 mV, high idle 0.000 mV.

### Scenario: active, 1 MHz (DR-0003 ratified rate), uniform 0.25 activity

Estimate per corner -- nominal resistance, uniform allocation, derated to the corner's own temperature (mV):

| corner | I digital (uA) | vddd ext | vddd int | vss ext | vss int | vss analog share | local collapse | shift at analog taps |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ff_125C_3v60/rc-max | 95.452 | 1.282 | 0.138 | 1.011 | 0.190 | 0.204 | 2.825 | 0.120 |
| ff_125C_3v60/rc-min | 92.849 | 1.247 | 0.135 | 0.983 | 0.185 | 0.204 | 2.754 | 0.117 |
| ff_125C_3v60/rc-nom | 94.012 | 1.262 | 0.136 | 0.996 | 0.188 | 0.204 | 2.786 | 0.118 |
| ff_n40C_3v60/rc-max | 87.220 | 0.836 | 0.090 | 0.660 | 0.124 | 0.146 | 1.857 | 0.078 |
| ff_n40C_3v60/rc-min | 84.799 | 0.813 | 0.088 | 0.642 | 0.121 | 0.146 | 1.809 | 0.076 |
| ff_n40C_3v60/rc-nom | 85.879 | 0.824 | 0.089 | 0.650 | 0.122 | 0.146 | 1.830 | 0.077 |
| ss_125C_3v00/rc-max | 72.233 | 0.970 | 0.105 | 0.765 | 0.144 | 0.204 | 2.188 | 0.091 |
| ss_125C_3v00/rc-min | 70.449 | 0.946 | 0.102 | 0.746 | 0.141 | 0.204 | 2.139 | 0.089 |
| ss_125C_3v00/rc-nom | 71.248 | 0.957 | 0.103 | 0.755 | 0.142 | 0.204 | 2.161 | 0.090 |
| ss_n40C_3v00/rc-max | 67.430 | 0.647 | 0.070 | 0.510 | 0.096 | 0.146 | 1.468 | 0.061 |
| ss_n40C_3v00/rc-min | 65.727 | 0.630 | 0.068 | 0.497 | 0.094 | 0.146 | 1.435 | 0.059 |
| ss_n40C_3v00/rc-nom | 66.489 | 0.638 | 0.069 | 0.503 | 0.095 | 0.146 | 1.450 | 0.060 |
| tt_025C_3v30/rc-max | 78.135 | 0.749 | 0.081 | 0.591 | 0.111 | 0.146 | 1.678 | 0.070 |
| tt_025C_3v30/rc-min | 76.067 | 0.729 | 0.079 | 0.575 | 0.108 | 0.146 | 1.638 | 0.068 |
| tt_025C_3v30/rc-nom | 76.993 | 0.738 | 0.080 | 0.582 | 0.110 | 0.146 | 1.656 | 0.069 |

**Cross-corner upper bound** (a bound, not a corner: high-resistance variant x 1.40 temperature derating x the family's largest current, 95.452 uA at ff_125C_3v60/rc-max, allocation-free): vddd external 1.972 + internal 1.292, vss external 1.660 + internal 1.271 + analog share 0.236 = **6.431 mV** local supply collapse; shift the digital load adds at the analog `vss` taps <= 0.139 mV.

Worst per-corner estimate: 2.825 mV at ff_125C_3v60/rc-max. Effective local supply over the 2.97-3.63 V pin envelope: 2.9636-3.6286 V. Against the 33.000 mV yardstick: **not material**.

### Scenario: idle, leakage only

Estimate per corner -- nominal resistance, uniform allocation, derated to the corner's own temperature (mV):

| corner | I digital (uA) | vddd ext | vddd int | vss ext | vss int | vss analog share | local collapse | shift at analog taps |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ff_125C_3v60/rc-max | 2.239 | 0.030 | 0.003 | 0.024 | 0.004 | 0.000 | 0.062 | 0.003 |
| ff_125C_3v60/rc-min | 2.239 | 0.030 | 0.003 | 0.024 | 0.004 | 0.000 | 0.062 | 0.003 |
| ff_125C_3v60/rc-nom | 2.239 | 0.030 | 0.003 | 0.024 | 0.004 | 0.000 | 0.062 | 0.003 |
| ff_n40C_3v60/rc-max | 0.075 | 0.001 | 0.000 | 0.001 | 0.000 | 0.000 | 0.002 | 0.000 |
| ff_n40C_3v60/rc-min | 0.075 | 0.001 | 0.000 | 0.001 | 0.000 | 0.000 | 0.002 | 0.000 |
| ff_n40C_3v60/rc-nom | 0.075 | 0.001 | 0.000 | 0.001 | 0.000 | 0.000 | 0.002 | 0.000 |
| ss_125C_3v00/rc-max | 0.806 | 0.011 | 0.001 | 0.009 | 0.002 | 0.000 | 0.022 | 0.001 |
| ss_125C_3v00/rc-min | 0.806 | 0.011 | 0.001 | 0.009 | 0.002 | 0.000 | 0.022 | 0.001 |
| ss_125C_3v00/rc-nom | 0.806 | 0.011 | 0.001 | 0.009 | 0.002 | 0.000 | 0.022 | 0.001 |
| ss_n40C_3v00/rc-max | 0.061 | 0.001 | 0.000 | 0.000 | 0.000 | 0.000 | 0.001 | 0.000 |
| ss_n40C_3v00/rc-min | 0.061 | 0.001 | 0.000 | 0.000 | 0.000 | 0.000 | 0.001 | 0.000 |
| ss_n40C_3v00/rc-nom | 0.061 | 0.001 | 0.000 | 0.000 | 0.000 | 0.000 | 0.001 | 0.000 |
| tt_025C_3v30/rc-max | 0.070 | 0.001 | 0.000 | 0.001 | 0.000 | 0.000 | 0.002 | 0.000 |
| tt_025C_3v30/rc-min | 0.070 | 0.001 | 0.000 | 0.001 | 0.000 | 0.000 | 0.002 | 0.000 |
| tt_025C_3v30/rc-nom | 0.070 | 0.001 | 0.000 | 0.001 | 0.000 | 0.000 | 0.002 | 0.000 |

**Cross-corner upper bound** (a bound, not a corner: high-resistance variant x 1.40 temperature derating x the family's largest current, 2.239 uA at ff_125C_3v60/rc-max, allocation-free): vddd external 0.046 + internal 0.030, vss external 0.039 + internal 0.030 + analog share 0.000 = **0.146 mV** local supply collapse; shift the digital load adds at the analog `vss` taps <= 0.003 mV.

Worst per-corner estimate: 0.062 mV at ff_125C_3v60/rc-max. Effective local supply over the 2.97-3.63 V pin envelope: 2.9699-3.6300 V. Against the 33.000 mV yardstick: **not material**.

### Scenario: stress, 20 MHz (place-and-route clock constraint; informational)

Estimate per corner -- nominal resistance, uniform allocation, derated to the corner's own temperature (mV):

| corner | I digital (uA) | vddd ext | vddd int | vss ext | vss int | vss analog share | local collapse | shift at analog taps |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ff_125C_3v60/rc-max | 1866.506 | 25.059 | 2.708 | 19.768 | 3.723 | 0.204 | 51.463 | 2.352 |
| ff_125C_3v60/rc-min | 1814.432 | 24.360 | 2.632 | 19.217 | 3.619 | 0.204 | 50.032 | 2.286 |
| ff_125C_3v60/rc-nom | 1837.692 | 24.672 | 2.666 | 19.463 | 3.666 | 0.204 | 50.671 | 2.315 |
| ff_n40C_3v60/rc-max | 1742.968 | 16.715 | 1.806 | 13.186 | 2.483 | 0.146 | 34.336 | 1.569 |
| ff_n40C_3v60/rc-min | 1694.553 | 16.250 | 1.756 | 12.819 | 2.414 | 0.146 | 33.386 | 1.525 |
| ff_n40C_3v60/rc-nom | 1716.145 | 16.457 | 1.778 | 12.983 | 2.445 | 0.146 | 33.809 | 1.545 |
| ss_125C_3v00/rc-max | 1429.335 | 19.190 | 2.074 | 15.138 | 2.851 | 0.204 | 39.457 | 1.801 |
| ss_125C_3v00/rc-min | 1393.661 | 18.711 | 2.022 | 14.760 | 2.780 | 0.204 | 38.477 | 1.756 |
| ss_125C_3v00/rc-nom | 1409.630 | 18.925 | 2.045 | 14.930 | 2.812 | 0.204 | 38.916 | 1.776 |
| ss_n40C_3v00/rc-max | 1347.433 | 12.922 | 1.396 | 10.193 | 1.920 | 0.146 | 26.577 | 1.213 |
| ss_n40C_3v00/rc-min | 1313.379 | 12.595 | 1.361 | 9.936 | 1.871 | 0.146 | 25.909 | 1.182 |
| ss_n40C_3v00/rc-nom | 1328.614 | 12.741 | 1.377 | 10.051 | 1.893 | 0.146 | 26.208 | 1.196 |
| tt_025C_3v30/rc-max | 1561.357 | 14.973 | 1.618 | 11.812 | 2.225 | 0.146 | 30.773 | 1.405 |
| tt_025C_3v30/rc-min | 1520.006 | 14.576 | 1.575 | 11.499 | 2.166 | 0.146 | 29.962 | 1.368 |
| tt_025C_3v30/rc-nom | 1538.529 | 14.754 | 1.594 | 11.639 | 2.192 | 0.146 | 30.325 | 1.385 |

**Cross-corner upper bound** (a bound, not a corner: high-resistance variant x 1.40 temperature derating x the family's largest current, 1866.506 uA at ff_125C_3v60/rc-max, allocation-free): vddd external 38.567 + internal 25.269, vss external 32.453 + internal 24.860 + analog share 0.236 = **121.385 mV** local supply collapse; shift the digital load adds at the analog `vss` taps <= 2.718 mV.

Worst per-corner estimate: 51.463 mV at ff_125C_3v60/rc-max. Effective local supply over the 2.97-3.63 V pin envelope: 2.8486-3.6041 V. Against the 33.000 mV yardstick: **MATERIAL (informational: not a ratified operating rate)**.

### The shared `vss` return, analog side

`vss_trunk_ir_drop.py`'s own conservative bound (analog load only, nominal sheet): 23.136 mV. Adding the digital load's active-rate shift bound at the analog taps (0.139 mV): 23.275 mV against 33.000 mV.

<!-- digital-supply-ir-drop:end -->


## 6. Refusals: what never becomes a zero-drop pass

- **No complete current-DEF record family, or a non-positive or non-finite
  current.** The derivation stops with "UNKNOWN (not a pass)" and
  `--check` exits 2.
- **A floating grid.** An omitted Via4, an omitted Metal5 dock, a rail with
  no vias or a broken via stack leaves part of the network unable to reach
  the pin, and the result is rejected (`ConnectivityError`). It is not
  solved with that part at 0 V.
- **Unproven structural connectivity.** The composed-floorplan `klt erc`
  supply report (`layout/floorplan/reports/erc-supply.json`) must describe
  the committed composed stream byte for byte. It must also report `vddd`
  and `vss` checked and finding-free. If not, the derivation stops.
- **A stale document.** Any change to the DEF, the composed stream, the
  floorplan reports, the drawn shapes of the two nets, a record of the
  family or the analog profile changes the provenance block. `--check` then
  fails until the block is regenerated and this prose is re-read.

`sim/tests/test_resistor_network.py` checks the solver against hand-computed
series, parallel and bridge networks and an independent dense solve.
`sim/tests/test_digital_supply_ir_drop.py` checks each refusal above, and
checks that raising a feed resistance raises the drop by exactly that amount.

## 7. What this is and is not

- **Not structural ERC.** The `klt erc` supply check answers whether each
  supply is one connected island. Here that is a precondition. This
  document answers how many millivolts the conductors cost on the way.
- **Not the analog return analysis.** `characterization-vss-trunk-ir-drop.md`
  remains the analysis of the analog taps. This document only adds the
  digital load's share of the trunk segment it shares with them.
- **Not supply-ripple characterization.** [#414]
  ([`characterization-array-supply-ripple.md`](characterization-array-supply-ripple.md))
  studies time-varying ripple at the analog array. This document is DC only:
  it covers no transient ground bounce, no di/dt and no decoupling.
- **No electromigration verdict, and no package or bond-wire resistance.**
  The chip pin is the reference node.
- **No signoff effect.** Nothing here promotes a T1 item or edits a README
  row. A verdict stated here is characterization only.

## 8. Explicit unknowns

- The per-cell current allocation is unknown. The uniform figure is an
  estimate, and the bound covers every allocation with the same total.
- The temperature coefficient is assumed.
- The high-resistance variant is a process interconnect corner. It is not
  jointly characterized with the liberty corners.
- Metal2/Metal3 signal routing and the well and substrate ties carry no
  supply current in this model. Leaving out these possible parallel paths
  can only overstate the drop.
- Currents are time-averaged, so the same caveat as `vss_trunk_ir_drop.py`
  applies: this is not an instantaneous peak.

## 9. Reproduce

```sh
python3 sim/tools/digital_supply_ir_drop.py            # the report
python3 sim/tools/digital_supply_ir_drop.py --json     # the full result
python3 sim/tools/digital_supply_ir_drop.py --check    # part of npm run check:spec
```

No PDK, no `klt` and no simulator are needed. The derivation reads committed
geometry, reports and records only.

[#224]: https://github.com/2AMLogic/gf180-trng/issues/224
[#234]: https://github.com/2AMLogic/gf180-trng/issues/234
[#414]: https://github.com/2AMLogic/gf180-trng/issues/414
[#453]: https://github.com/2AMLogic/gf180-trng/issues/453
[#464]: https://github.com/2AMLogic/gf180-trng/issues/464
[#803]: https://github.com/2AMLogic/gf180-trng/issues/803
