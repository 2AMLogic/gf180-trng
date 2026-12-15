# Work Log

Merged PRs and closed issues recorded from recent 30-day query windows, through 2026-12-13.
Earlier history remains available in GitHub. Entries record repository activity,
not independent verification of the claims in issue or PR titles.

## Archives

- [2026-10](work_log/WORK_LOG_2026-10.md)
- [2026-09](work_log/WORK_LOG_2026-09.md)

## Entries

### 2026-12-13

- **PR #1224**: chore(loom): resync installed Loom to v0.20.125

### 2026-12-10

- **PR #1222**: fix: strip install-local PDK store keys from committed reports
- **PR #1220**: digital+layout: re-baseline synth and layout reports under klt 0.10.0
- **Issue #1204** (closed): Refresh the inventory-levers baseline and liveness note clock wording
- **Issue #1221** (closed): provenance.pdk.install (klt 0.10.0) is install-local but not stripped from committed reports

### 2026-12-08

- **PR #1219**: chore(loom): resync installed Loom to v0.20.112

### 2026-12-07

- **PR #1216**: chore(loom): resync installed Loom to v0.20.108
- **PR #1217**: docs: replace the placeholder klt git pin in layout/README.md
- **PR #1214**: fix(sim): correct the post-route PROVISIONING_HINT install line
- **PR #1194**: ci: fold the nightly OpenROAD probe into SDF generation
- **PR #1212**: fix: declare every body's ties[] in the composed-stream ERC spec
- **PR #1211**: feat(layout): check the substrate_tap well_boxes against the stream
- **PR #1207**: docs: refresh inventory-levers table and liveness note rate wording
- **PR #1208**: fix(layout): declare analog ERC ties[] so T1 11.analog grades met
- **PR #1200**: refactor: share one PINS entry parser across the digital DEF views
- **PR #1206**: docs(signoff): state the ring1 floating-well history beside the item 7 citation
- **PR #1203**: chore(loom): resync installed Loom to v0.20.103
- **Issue #1215** (closed): layout/README.md:213 still installs klayout-tools from an unresolvable <commit> git pin
- **Issue #944** (closed): Correct the PROVISIONING_HINT install line in the post-route run_demo.py
- **Issue #1190** (closed): Fold the nightly OpenROAD probe into SDF generation
- **Issue #1210** (closed): layout/floorplan: the composed stream's ties_disclosure still gives the pre-#705 reasoning
- **Issue #1209** (closed): layout/analog: the committed combiner_sampler well_boxes assertion has no committed --check driver
- **Issue #1213** (closed): layout/tests: the klayout-gated halves of the geometry drivers' test suites never run in any CI job
- **Issue #701** (closed): T1 item 11 (power delivery, analog): make the analog well/substrate ties declarable so the klt erc supply spec carries ties[]
- **Issue #1195** (closed): Share the routed DEF pin reader across floorplan wiring and connectivity
- **Issue #412** (closed): Re-read the T1 item 7 analog citation against the well-tied result (#339)
- **PR #1202**: fix(sim): realign envelope and liveness-note figures with the rollup
- **PR #413**: feat(sim): quantify ring1 floating-well error against a well-tied extracted netlist (#339)
- **PR #1197**: test: isolate three temporary Git fixtures on TempGitRepoCase
- **PR #1198**: ci: run the harness unit suite once per check list (selftest --skip-unit-tests)
- **PR #1199**: refactor(sim): share the klt sim request tools' argparse front end in _power_cli
- **PR #1189**: feat(sim): add the measured liveness-sampler term to the power totals
- **PR #1187**: chore(loom): resync installed Loom to v0.20.101
- **Issue #1196** (closed): Reconcile idle, area, and nominal-corner figures in characterization evidence
- **Issue #411** (closed): Decide whether ring cells should draw n-well ties (floating wells make ring1 re-sims ~10-18 % too fast)
- **Issue #339** (closed): Post-layout re-sims run on floating PMOS wells; quantify against a well-tied extracted netlist
- **Issue #520** (closed): Replace ad-hoc sys.path.insert bootstraps with one import convention and a lint guard
- **Issue #1192** (closed): Finish #1171: move three remaining temporary-repository test fixtures onto TempGitRepoCase
- **Issue #991** (closed): xschem pin migration: migrate gf180-trng to the fleet 3.4.7
- **Issue #810** (closed): Power: record ring-liveness sampler (xsr1/xsr2) active current at the binding corner
- **Issue #1193** (closed): Consolidate four copy-pasted argparse front ends in sim/tools into _power_cli, as #837 did for the power tools
- **Issue #1191** (closed): sim/check.sh runs the harness unit suite twice: selftest.sh stage 1 repeats npm run test (~100 s per CI leg)

### 2026-12-06

- **PR #581**: Add shared sys.path bootstrap and sys.path.insert lint guard (#520)
- **PR #992**: ci: build the fleet-pinned xschem 3.4.7 from source in pdk-nightly

### 2026-12-05

- **PR #1183**: chore(loom): resync installed Loom to v0.20.92

### 2026-12-04

- **PR #1181**: Bump Repo Skills 0.27.3 -> 0.27.4
- **PR #1180**: chore(loom): resync installed Loom to v0.20.87

### 2026-12-03

- **PR #1172**: chore(loom): resync installed Loom to v0.20.78
- **PR #1175**: refactor(sim): reuse run_sta's OpenROAD runner in both timing probes
- **PR #1173**: test: isolate temporary Git repositories across sim checks
- **PR #1129**: refactor: split digital IR-drop build_network(), add neighbors()
- **PR #1169**: refactor(layout): extract _matching_lvs helper for shared LVS expectations
- **PR #1166**: test: isolate the ring-2 PEX command in temporary scratch
- **PR #1168**: refactor: extract entropy report CLI parsing, corner summary, and checks
- **PR #1167**: test: reuse _TempRepoCase for changed-record discovery tests
- **PR #1160**: refactor: split array_liveness_tap_phase_variants main() into report helpers
- **PR #1159**: refactor: extract the four inter-region verdicts from check_interregion()
- **PR #1158**: refactor: split array sizing main() into argument parsing, report rendering and the check gate
- **PR #1152**: refactor(pex): reuse _ntap_port_order in _ring_routed_ntap_subckt
- **PR #1153**: test: cover wrap-slot ordering across nets with mixed pin edges
- **PR #1150**: refactor: extract slot counting, anchor resolution and per-net routing from wiring_plan()
- **PR #1149**: test(pdk): isolate discovery tests from the host's PDK environment
- **PR #1143**: refactor: extract starved-cell jitter reports and share the spread check
- **Issue #1174** (closed): Reuse the STA sweep’s OpenROAD runner in both timing probes
- **Issue #1171** (closed): Consolidate seven temporary-Git-repository test fixtures onto one isolated TempGitRepoCase
- **Issue #1127** (closed): Split sim/tools/digital_supply_ir_drop.py's 185-line build_network() into focused helpers
- **Issue #1162** (closed): Consolidate 11 repeated matching LVS expectations in layout/verify.py
- **Issue #1163** (closed): Combine the ring-2 PEX command tests to prevent truncating a local response
- **Issue #1161** (closed): Decompose sim/tools/worst_corner_entropy.py main() into CLI, binding-corner summary, and --check helpers
- **Issue #1165** (closed): Reuse the checksum CLI Git fixture for five changed-record discovery tests
- **Issue #1155** (closed): Decompose array_liveness_tap_phase_variants.py main() into report sections and a shared ring-2 ratio helper
- **Issue #1154** (closed): Decompose layout/floorplan/floorplan.py's 172-line check_interregion() into focused check helpers
- **Issue #1156** (closed): Extract CLI parsing, report rendering, and --check gate from sim/tools/array_sizing.py main()
- **Issue #1148** (closed): Share the noise-tap port order between the SPICE wrapper and its banner
- **Issue #1151** (closed): Exercise cross-net wrap-slot ordering with mixed digital pin placements
- **Issue #1146** (closed): Decompose wiring_plan() in layout/floorplan/interregion.py into anchor-resolution and per-net routing helpers
- **Issue #1145** (closed): Isolate the PDK discovery test environment in one fixture
- **Issue #1142** (closed): Decompose starved_cell_jitter_energy.py main() into report sections and a shared spread-tolerance check
- **Issue #1141** (closed): Split the tool-free SPICE inventory and area-rollup model out of layout/floorplan/floorplan.py
- **PR #1144**: refactor: extract floorplan inventory and area calculations

### 2026-12-02

- **Issue #1134** (closed): Split layout/floorplan/floorplan.py's 161-line main() into preflight, verdict, and artefact helpers
- **PR #1137**: refactor: split floorplan main() into preflight, verdict and artefact helpers
- **Issue #1132** (closed): Split sim/harness/runner.py's 179-line run_one() into staging, execution, and classification helpers
- **PR #1138**: refactor: split run_one() in sim/harness/runner.py into phase helpers
- **Issue #1131** (closed): Split sim/tools/digital_corner_characterization.py's 163-line report() into section helpers
- **PR #1133**: refactor: decompose digital corner characterization report formatting
- **Issue #1124** (closed): Split sim/tools/power_rollup.py's 272-line main() into focused helpers
- **PR #1126**: refactor: separate power rollup calculations from report formatting
- **Issue #1121** (closed): Split sim/harness/cli.py's 322-line run() into focused phase helpers
- **PR #1122**: refactor: split run() in sim/harness/cli.py into phase helpers
- **Issue #1119** (closed): Share the DEF reader for physical-only instances between placement and LVS
- **PR #1120**: refactor(layout): share the physical-only DEF reader between placement and LVS
- **Issue #1112** (closed): Condense the digital LVS guide and correct its comparison inputs
- **PR #1118**: docs: clarify the digital LVS and floorplan netlist inputs
- **PR #1115**: Bump Repo Skills 0.26.1 -> 0.27.3
- **PR #1110**: refactor(pex): read the full-chip extractor pins through the design netlist reader
- **Issue #1109** (closed): Remove the floorplan builder import from full-chip PEX
- **PR #1106**: refactor: split record verification into harness/report_verify.py
- **Issue #1105** (closed): Split record verification out of sim/harness/report.py into a sibling module

### 2026-12-01

- **PR #1097**: chore(loom): resync installed Loom to v0.20.59
- **PR #1100**: docs: name all six lint guards in README and re-pin signoff hashes
- **Issue #1099** (closed): README's npm run lint bullet omits workflow_yaml_guard and testimport_guard

### 2026-11-30

- **PR #1093**: test(runner): fix tmpdir false hang; assert independence structurally
- **PR #1078**: chore: resync installed Loom surfaces
- **PR #1094**: ci: name testimport_guard in the lint-guard comments and re-pin the item-10 signoff hashes
- **PR #1088**: lint: guard against sim/tests modules that do not import from the repo root
- **Issue #1096** (closed): Loom resync lane re-proposes an operator-closed, conflicting head unchanged
- **Issue #1092** (closed): test flake: test_parallel_hung_and_quick_runs_have_independent_timeouts times out on harness (python 3.10)
- **Issue #1087** (closed): ci.yml: lint-guard comments do not list testimport_guard; a comment-only edit trips the T1 item-10 signoff pins
- **Issue #1085** (closed): No check catches a sim/tests module that is unimportable from the repo root

### 2026-11-29

- **PR #1090**: refactor(pex): dedupe extraction, port lookup and routed wrappers
- **Issue #1089** (closed): Deduplicate intra-region PEX extraction, port lookup, and routed wrapper assembly across layout/pex/

### 2026-11-28

- **PR #1084**: test: put sim/tests on sys.path in four power-tool test modules
- **PR #1081**: refactor: mint supply_ripple and starved_hot_corner records through the shared header and stem allocator
- **Issue #1082** (closed): sim/tests: four power-tool test modules still fail the root-level `python3 -m unittest sim/tests/<file>.py` invocation
- **Issue #1080** (closed): Consolidate supply_ripple.py and starved_hot_corner.py record ingestion onto reserve_record_stems and _power_cli.render_header

### 2026-11-23

- **PR #1074**: docs(floorplan): point the composition note to its DRC report
- **PR #1072**: docs(floorplan): replace stale per-ring violation count with description of composition baseline
- **PR #1071**: test: add shared SPICE continuation conformance corpus
- **PR #1068**: refactor(layout): strip PDK-discovery provenance at write via one shared helper
- **PR #1067**: refactor(signoff): use shared sha256_file in publish_item6
- **PR #1066**: fix(pex): keep comment-split + continuations in DUT and header readers
- **PR #1064**: docs(sim): correct stale None-skips-the-gate comments in verdict tools
- **PR #1044**: fix: anchor SPICE continuations to the last non-comment card in export and PDK scan
- **Issue #1073** (closed): Retained composition-note comment points at reports/area.json, but the note lives in reports/floorplan.drc.json
- **Issue #1070** (closed): Drop the obsolete 49-violations-per-ring claim from compose_and_check
- **Issue #1069** (closed): Add a shared SPICE continuation regression test across readers
- **Issue #1063** (closed): Two PEX continuation folders still absorb or truncate a comment-split `+` line
- **Issue #1061** (closed): Three sim/tools RECORDED_*_VERDICT comments still say None runs the classification without gating
- **Issue #1043** (closed): Two more SPICE readers attach a continuation to a comment line (netlist.py, pdk_models.py)
- **Issue #897** (closed): Consolidate four divergent copies of the committed-PDK-provenance rule into layout/_klt.py
- **PR #1060**: refactor(sim): one strict recorded-verdict gate for four tools
- **PR #1058**: refactor(sim): share the behavioral record scaffolding across four runners
- **PR #1057**: refactor: one iverilog/vvp runner for the RTL equivalence tests
- **PR #1056**: refactor(floorplan): require an assembled GDS per region, not a square estimate
- **PR #1053**: docs(floorplan): stop calling ASSEMBLED_RING_GDS geometry DRC-clean
- **PR #1038**: docs: replace stale empty-region and DRC-clean claims in floorplan docstring
- **Issue #880** (closed): Collapse the four copy-pasted recorded-verdict gates in sim/tools into one helper (they have drifted)
- **Issue #889** (closed): Share record-writing code across four unconditional behavioral testbench runners
- **Issue #1055** (closed): Collapse the five copy-pasted Icarus Verilog _run_rtl helpers in sim/tests into one shared helper
- **Issue #1054** (closed): Remove the two hand-maintained copies of the check:spec tool list
- **Issue #1052** (closed): Floorplan: ASSEMBLED_RING_GDS comment still calls the assembled geometry DRC-clean
- **Issue #1045** (closed): Retire the square-footprint fallback for unassembled floorplan regions
- **Issue #1039** (closed): Retire the empty floorplan assembly inventory gap table
- **Issue #1035** (closed): Remove obsolete empty-region and DRC-clean claims from the floorplan builder docstring

### 2026-11-22

- **PR #1051**: refactor: one helper for the klt pex publication freshness checks
- **PR #1050**: Collapse parse_raw_section and parse_stored_section onto one shared scanner
- **PR #1049**: fix: guard item 6 published metadata against the pinned reports
- **PR #1042**: signoff: size the mismatch MC campaign and grade item 6 analog met
- **PR #1040**: spec: record DR-0036 keeping the grader pin at klt 0.8.0 over released 0.9.2
- **PR #1037**: fix: count comment-split instances in floorplan inventory via shared joiner
- **PR #1033**: docs: drop the obsolete no-waypoint-router claim from the rings README
- **Issue #1048** (closed): Collapse duplicated PEX publication freshness checks in signoff/check.py into one helper
- **Issue #1047** (closed): Collapse parse_raw_section and parse_stored_section in sim/harness/report.py into one shared scanner
- **Issue #1046** (closed): signoff: publication_problems() compares only some sample-set fields against the pinned reports
- **Issue #1036** (closed): Reuse the SPICE continuation helper so floorplan inventory counts split instances
- **Issue #1032** (closed): Track the klt grader pin: re-grade against a released 0.9.x, and retire the item-6 digital spec projection when the pin moves
- **Issue #1030** (closed): Remove the obsolete no-waypoints claim from the ring layout README
- **Issue #1025** (closed): T1 item 6 (analog): size the mismatch Monte Carlo campaign to the klt yield target and declare a seeded negative control

### 2026-11-21

- **PR #1034**: chore: ignore loom-daemon's codex account-ranking file
- **Issue #1028** (closed): gitignore: .loom/account-ranking.codex (daemon fleet state) is untracked and fails check-main-clean

### 2026-11-19

- **Issue #1009** (closed): Merge queue: add the merge_group trigger and adapt the PR-metadata gates

### 2026-11-18

- **PR #1014**: ci: add merge_group trigger and fail-closed queue-base arm to ci.yml
- **PR #970**: fix(sim): correct section 1.1's 1 MHz digital term to 338.1 uW and pin it
- **Issue #966** (closed): characterization-analog-summary.md contradicts itself on the digital term: 338.1 µW at line 107, 339.4 µW at line 123
- **PR #1017**: docs: narrow workflow_yaml_guard's soundness claim to three measured exceptions
- **Issue #1015** (closed): workflow_yaml_guard: three block-header shapes report findings on documents that parse
- **PR #1013**: fix: decide workflow_yaml_guard block headers from the key's own colon
- **Issue #1011** (closed): workflow_yaml_guard misses a name: trap whose value ends in a block-scalar indicator
- **PR #1010**: signoff: match the ci.yml check-list call as a whole line, not a substring
- **PR #1005**: lint: add workflow_yaml_guard for the zero-job-startup YAML name-scalar trap
- **Issue #1007** (closed): signoff: item 10's `sim/check.sh ci` literal is satisfiable by a comment and a step name, not only by the run line
- **Issue #1003** (closed): No check validates that .github/workflows/*.yml parses as YAML
- **PR #1006**: fix: anchor signoff gate needles to whole lines instead of substrings
- **PR #1002**: check: single-source the check list in sim/check.sh; retire the parity test
- **Issue #1004** (closed): signoff gate audit: 'npm run test' needle is satisfied by 'npm run test:layout', so the unit-test gate can silently leave the PR-blocking list
- **Issue #1000** (closed): Single-source the check list: one script behind check:ci, check:all and ci.yml; retire test_check_script_parity.py

### 2026-11-17

- **PR #997**: digital+layout: re-baseline the committed klt reports under the nightly's klt 0.9.2 toolchain
- **Issue #994** (closed): pdk-nightly red 12 days: design/synth.py --check says trng_top.synth.json provenance is stale
- **PR #995**: fix: lint extension-less shell scripts under .github/scripts
- **PR #988**: docs: remove duplicate [gf717] reference-link definition
- **PR #987**: chore(loom): resync installed Loom to v0.19.1306
- **PR #986**: refactor: call load_module_from_path directly, dropping seven _load pass-throughs
- **PR #985**: docs(floorplan): drop duplicate reference-link definitions for #256, #449, #717
- **PR #982**: docs: narrow job_ceiling note to the candidate the shard arithmetic leaves standing
- **PR #975**: docs: state the not-reported RUF100 rule once in unused_names
- **PR #969**: refactor: single-source the klt/PDK availability gate in layout/_klt.py
- **PR #898**: docs: state the digital and composed DRC verdicts the committed reports read
- **Issue #993** (closed): check:lint-shell selects on the .sh extension, so .github/scripts/install-xschem is unlinted
- **Issue #984** (closed): layout/digital/README.md carries a duplicate reference-link definition ([gf717])
- **Issue #983** (closed): layout/floorplan/README.md carries duplicate reference-link definitions ([#256], [#449], [#717])
- **Issue #980** (closed): Remove seven pass-through _load wrappers around load_module_from_path
- **Issue #979** (closed): job_ceiling note: two of three candidate explanations for the missing ring5 warning are ruled out by the shard arithmetic
- **Issue #971** (closed): unused_names docstring: the RUF100 cross-reference singles out the dynamic-call block, but every "Not reported" context judges its tokens the same way
- **Issue #902** (closed): Single-source the klt/PDK availability preflight hand-rolled in six layout entry points (#589 follow-up)
- **Issue #879** (closed): README claims the digital section and composed floorplan are DRC-clean; the committed reports read 2769/2750 tap-distance violations
- **PR #978**: docs: record accept decision for the nominal-beat 2329 s fleet runtime
- **Issue #976** (closed): Ripple nominal-beat fleet job runs at 2329 s, ~two-thirds of the 3600 s ceiling: decide whether to pre-split it
- **PR #977**: docs: record the advisory job_ceiling warning decision with measured runtimes
- **Issue #974** (closed): Committed klt requests declare options.timeout_s 7200 s, above the batch fleet's whole-job ceiling
- **PR #973**: fix: refuse to derive the pin-count prose when records disagree
- **Issue #965** (closed): activity_power_characterization: the pin-count prose pins use the minimum across the family, so a divergent corner would pass a universal claim
- **PR #972**: refactor: collapse the three plain-bullet Record constructors into CornerRecord
- **Issue #964** (closed): Collapse three identical Record constructors in sim/tools into one CornerRecord
- **PR #968**: unused_names: document that dynamic-call blocks still judge their noqa tokens
- **Issue #947** (closed): unused_names docstring: the RUF100 carve-out sentence does not cover the dynamic-call block
- **PR #935**: refactor: single-source the tool --version probes in report.tool_version
- **Issue #920** (closed): Single-source the tool --version probes hand-rolled in four places (two have no timeout)
- **PR #932**: Run the fs/sf capture campaign on the batch fleet
- **Issue #472** (closed): Characterize asymmetric fs/sf corners on the integrated ring-array sampler path
- **PR #895**: sim: pin the activity-power prose to its generator, and re-derive it
- **Issue #883** (closed): sim/characterization-digital-activity-power.md marks a superseded record family "(current)"

### 2026-11-16

- **PR #937**: chore(loom): resync installed Loom to v0.19.1302
- **PR #962**: fix: fail check:signoff when the manifest or tier record is not byte-canonical
- **Issue #951** (closed): No gate catches hand-mangled formatting in generated signoff/ JSON
- **PR #959**: test: pin scenario_cli's print_result injection and repo-relative record line
- **Issue #958** (closed): test_scenario_cli.py does not assert print_result or the record line's repo-relative path (two mutations survive)
- **PR #957**: test: pin scenario_cli's --scenario/--no-write contract
- **Issue #917** (closed): sim/harness/scenario_cli.py has no dedicated test module, unlike 10 of the 13 other harness modules
- **PR #955**: refactor(test): mix the shared CLI fixture into RecordedRunTests
- **Issue #928** (closed): Point test_evidence_store.py's three borrowed fixture members at _CliFixture instead of RunIntegrityTests
- **PR #954**: docs: call out superseded DRC-clean claim in post-layout characterization
- **Issue #934** (closed): sim/characterization-post-layout-extracted.md:1538 still reads the composed floorplan as DRC-clean — live prose, not struck-through history
- **PR #923**: signoff: run and publish ring2's native 27-corner paired comparison
- **Issue #921** (closed): sim/tb/trng-top-post-route/README.md asks for a klayout-tools commit pdk-nightly.yml no longer pins
- **Issue #930** (closed): Lint guard: fail when a tracked *.py defines a class or function after a module-level __main__ guard
- **PR #939**: feat: teach unused_names to flag definitions after the __main__ guard (TRNG001)
- **PR #938**: fix(sim): replace the dead klayout-tools git pin in the post-route provisioning instructions
- **Issue #915** (closed): layout/tests/test_klt.py: the shim-dir tearDown registers $PATH[0] for rmtree before validating it
- **PR #950**: test: guard the shim-dir tearDown rmtree on the klt-openroad-shim- prefix
- **Issue #941** (closed): publish_item7_analog.py does not redact client_ngspice_binary, so a /home-resolved ngspice costs a whole fleet rerun
- **PR #948**: Redact client host paths in the shared klt pex envelope loader
- **Issue #929** (closed): Audit note's block-manifest "Key count" column (38/39) is not reproducible and states no counting rule
- **PR #943**: docs: state the manifest key-count rule and correct the audit's figures
- **PR #940**: docs: correct tap-distance spec comment on curated-deck coverage
- **PR #925**: refactor: remove the dead VcdSummary.as_dict serializer in activity.py
- **PR #945**: fix: exempt F401 tokens in __init__.py from RUF100 and credit every noqa token in a span
- **PR #901**: refactor: bind both ring CLI tails with one _ring_common.ring_cli call
- **Issue #890** (closed): tap-distance-spec.json's _comment still says klt's curated deck codes no tie-distance rule; drc.json reports 2769 of them
- **Issue #906** (closed): Remove the dead VcdSummary.as_dict serializer in sim/tb/digital-sta-power/activity.py
- **Issue #926** (closed): unused_names RUF100: decide whether an __init__.py re-export token is stale
- **Issue #882** (closed): Collapse the duplicated ring CLI tail into _ring_common and delete the unused _wiring_shapes forwarder
- **PR #933**: signoff: sweep committed envelopes recursively, selected by shape
- **PR #931**: docs(floorplan): state composed-abstract DRC verdict from the committed report
- **PR #927**: chore: remove orphaned npm scripts and teach the parity test to report orphans
- **PR #924**: test: cover the lvs.py home-dir anonymisation helpers
- **PR #899**: refactor: move the OpenROAD shim provisioning into layout/_klt.py
- **PR #891**: signoff: carry the unmet-row composition in the T1 status fence, and correct the tap-distance deck-coverage disclosure
- **PR #884**: docs: roadmap as of 2026-11-13
- **Issue #936** (closed): layout/floorplan/README.md's "DRC: what actually ran" section quotes a clean verdict and a 3-layer coverage scope its own cited report contradicts
- **Issue #916** (closed): signoff step 1's uncited-envelope sweep is non-recursive, so an envelope committed under signoff/evidence/*/ is never swept
- **Issue #910** (closed): Remove two orphaned package.json script entries, and teach the parity test to report orphans
- **Issue #907** (closed): Two remaining README/record sites still read the composed floorplan DRC as clean
- **Issue #903** (closed): layout/digital/lvs.py: no unit coverage for the pin_order_sources path anonymizer
- **Issue #892** (closed): Consolidate the duplicated OpenROAD shim provisioning in layout/digital into layout/_klt.py
- **Issue #881** (closed): Verification plumbing describes the pre-0.9.0 world: the T1 marker hides row swaps, and tap-distance.json claims no deck codes a tie-distance rule

### 2026-11-15

- **PR #922**: docs: audit conflict-resolution merges a395d6e1, 742bb2af, d870871b for discarded content
- **PR #919**: feat: teach unused_names to report stale F401/F841 noqa tokens (RUF100)
- **PR #918**: docs: name the klt release the analog layout reports actually record
- **PR #914**: test: share one _CliFixture mixin instead of three fixture-sharing mechanisms in test_cli.py
- **PR #911**: fix(signoff): cite the committed klt yield response as 6.analog again
- **PR #909**: test: move eight stray mid-file __main__ guards to end of file
- **PR #896**: refactor: hoist the shared scenario-runner CLI into sim/harness/scenario_cli
- **PR #893**: refactor: drop four test-only helpers for the functions they wrapped
- **Issue #913** (closed): signoff/README.md names klt 0.6.0 as the analog reports' producer; the committed reports record 0.9.1
- **Issue #908** (closed): Remove two stale `# noqa: F401` suppressions, and teach unused_names.py to report them
- **Issue #904** (closed): Remove eight stray mid-file __main__ guards in sim/tests that hide 47 tests from direct execution
- **Issue #894** (closed): Collapse the three ways sim/tests/test_cli.py shares one fixture into one mixin (its cancellation list already leaks a 5x-run test)
- **Issue #888** (closed): The --scenario/--no-write runner CLI is hand-rolled once per behavioral testbench in sim/tb; move it behind a sim/harness entry point
- **Issue #887** (closed): Audit merges a395d6e1, 742bb2af and d870871b for content lost in conflict resolution
- **Issue #885** (closed): Restore the 6.analog citation that merge d870871b dropped from signoff/block-manifest.json
- **Issue #877** (closed): Remove four test-only helpers: allocate_record_stem, parse_measurements, parse_non_finite_measurements, tone_detected

### 2026-11-14

- **PR #912**: docs: state the committed tapped-layout reports in layout and signoff prose
- **PR #878**: digital: re-run the chain under the nightly's Yosys 0.69 / klt 0.9.1 toolchain
- **Issue #900** (closed): Remove three unused sim/harness wrappers: no production caller, and one offers the documented-unsafe allocator
- **Issue #886** (closed): Layout and signoff READMEs still describe floating analog bodies; the committed LVS and PEX reports read verified and biased
- **PR #875**: refactor: read every frontmatter block through one shared scanner
- **PR #873**: refactor: load the committed wiring plan once, shared by both IR-drop tools
- **PR #876**: refactor: read the digital-sta-power family through its one shared reader
- **Issue #868** (closed): Collapse the four copy-pasted frontmatter block readers in sim/tools into one
- **Issue #865** (closed): Load the committed wiring plan once: vss_trunk_ir_drop.py and its sibling each re-read it
- **Issue #867** (closed): Remove run_sta.py's hand-rolled record_slacks reader: digital-sta-power has one

### 2026-11-13

- **PR #874**: sim/tools: select the sampler-offset record with the shared corner selector
- **Issue #861** (closed): Remove the hand-rolled corner selection in worst_corner_entropy.py
- **PR #870**: layout: regenerate 45 reports under the pinned KLayout engine and guard the recorded engine
- **PR #864**: docs(floorplan): drop the hand-maintained net count above the inter-region table
- **PR #862**: docs(floorplan): retire the pre-#224 framing from the vddd and vss net rows
- **PR #860**: refactor(floorplan): split build() into per-stage functions
- **PR #857**: refactor(floorplan): drop the vsubs filter, its vacuous test and its prose
- **PR #856**: refactor(sim): read a record's seeds: from its frontmatter, drop field() and NUMBER_PATTERN
- **Issue #858** (closed): Committed layout and floorplan reports record KLayout 0.30.13, not the pinned 0.30.10: regenerate under the pin and guard the recorded engine
- **Issue #863** (closed): layout/floorplan/README.md calls the inter-region net table sixteen nets; the declaration has fifteen
- **Issue #859** (closed): layout/floorplan/README.md: the vddd row of the net table still describes the pre-#224 SPECIALNETS-only state
- **Issue #854** (closed): Split floorplan.py's 493-line build() into per-stage functions along its own numbered banners
- **Issue #852** (closed): Remove vsubs/guard_ring_tap leftovers: a vacuous test and an always-true filter in the inter-region router
- **Issue #853** (closed): Remove the one-caller field() helper and the unused NUMBER_PATTERN from sim/tools/_record_parsing.py
- **PR #851**: refactor(pex): move the full-chip delta path into layout/pex/fullchip.py
- **PR #849**: chore: drop package.json worktree:return script entry pointing at a deleted file
- **Issue #848** (closed): Split layout/pex/build.py: move the full-chip delta path into a sibling module
- **Issue #846** (closed): Remove broken worktree:return npm script: its target script no longer exists
- **PR #844**: refactor: delete seven unread module-level constants, three with comments describing absent behaviour
- **PR #845**: refactor(sim): build the power tools' klt requests from one shared skeleton
- **PR #843**: sim: hold the study's sizing constant to the shared derivation, not a private copy
- **PR #842**: sim: render the power record front matter from one shared skeleton
- **PR #838**: refactor(sim): move the power tools' argparse front end into _power_cli
- **PR #836**: sim: publish combiner/sampler 27-corner schematic-vs-extracted evidence
- **Issue #366** (closed): Guard telemetry: process substitution misclassified as worktree write
- **Issue #839** (closed): Remove 7 unused module-level constants (dead bindings, two with misleading comments)
- **Issue #840** (closed): Share the power tools' request-builder slice through _power_cli
- **Issue #841** (closed): Simplify higher_rate_options.py: drop its private copy of the sizing-constant check and the stale 'array_sizing still carries 1.79' claim
- **Issue #834** (closed): Consolidate duplicated record renderers in power tools into _power_cli
- **Issue #837** (closed): Consolidate duplicated power-tool main() and cmd_* wrappers into _power_cli
- **Issue #418** (closed): Verify assembled combiner/sampler reset and capture with native post-layout comparison
- **PR #833**: sim: measure starved-ring jitter at 3.30 V and 2.97 V ring supply
- **Issue #831** (closed): Measure starved-ring jitter at reduced ring supply (3.30 V, 2.97 V) against a = 10.932
- **Issue #816** (closed): Operator decision: reduced ring supply against the Operating envelope row

### 2026-11-12

- **PR #829**: Bump Repo Skills 0.25.10 -> 0.26.1

### 2026-11-10

- **Issue #705** (closed): Bump klayout-tools pin 0.6.0 → 0.8.0
- **PR #826**: layout: tap every cell, track klayout-tools 0.9.0, and re-derive the vsubs-free PEX and item 7 citation
- **Issue #823** (closed): Remove 8 unused imports left by the _power_cli refactor (ruff F401)
- **PR #824**: refactor: remove unused imports from power retention/switch tools

### 2026-11-09

- **PR #785**: docs: record Power and Area gap accounting after the power-gating and floorplan work
- **PR #772**: docs(sim): record measured ring2 paired PEX grid under klt 0.9.0, unpublished pending pin decision
- **Issue #808** (closed): Re-run extracted full-chip PEX simulations and the digital STA interface-load sweep on the stacked floorplan
- **PR #819**: pex+sim: refresh full-chip parasitics and post-layout evidence on the stacked floorplan
- **Issue #811** (closed): Power: separate ring-buffer power from XOR-combiner power in the array record
- **PR #818**: sim: split the array's buffer and XOR power with a split-rail probe
- **Issue #821** (closed): Dedupe liveness_sampler_power's adapter layer onto sim/tools/_power_cli.py
- **PR #822**: refactor(sim): route liveness_sampler_power and siblings through _power_cli
- **Issue #812** (closed): Power: replace the uniform-activity digital power model with toggle-based (VCD) activity for the active-power breakdown
- **PR #820**: feat(power): per-sub-block VCD-activity power at 1 MHz and 2 kHz
- **Issue #813** (closed): Power: quantify the entropy-rate cost of a reduced ring supply against the active power it returns
- **PR #817**: docs: quantify ring-supply power returned against modelled entropy cost
- **Issue #805** (closed): Consolidate copy-pasted CLI/record scaffolding across the power_switch, power_switch_decay and power_retention tools
- **PR #815**: refactor(sim): share power-switch tools' adapter layer in _power_cli
- **Issue #809** (closed): Power: rank active-power levers and scope follow-ups (no spec change)
- **PR #814**: docs: rank active-power levers and scope follow-ups
- **Issue #803** (closed): Floorplan: redesign the digital PDN tie so a stacked arrangement can land (reclaims ~39% of the composed bbox)
- **PR #807**: feat(floorplan): stack digital above the analog strip with a wide multi-cut PDN tie
- **Issue #793** (closed): Area recovery: ranked follow-up proposals from the area accounting
- **Issue #798** (closed): Digital P&R: evaluate higher placement density and smaller die-to-core margin
- **PR #806**: docs: record dense-placement and die-margin P&R evidence, composed LVS cause
- **Issue #797** (closed): Floorplan arrangement: reclaim the empty area beside the analog row (up to 211 884 um^2)
- **PR #804**: docs: record stacked-floorplan trial measurements and blockers
- **Issue #790** (closed): Power: design retention for the gated domain so idle is measured, and break active power down by sub-block
- **PR #796**: sim: measure gated-domain idle with the retained set held across 45 PVT points
- **Issue #799** (closed): Digital cell area: quantify candidate RTL reductions toward the 50 000 um^2 budget
- **PR #802**: docs: rank digital cell-area reduction candidates against the area gap
- **Issue #800** (closed): Sampler geometry: isolate why each sampler flip-flop occupies 573 um^2 of bbox
- **PR #801**: docs: record cause of the 573 um^2 sampler flip-flop box (negative finding)
- **Issue #789** (closed): Area: measure each sub-block against a lower bound with klt economy and name the overruns
- **PR #795**: docs: area economy accounting record for the committed layout
- **Issue #656** (closed): T1 item 6: produce a klt yield report over the existing mismatch Monte Carlo campaign
- **PR #791**: feat(signoff): ratify mismatch MC limits and cite klt yield as item 6 analog
- **PR #794**: sim: break whole-block active power down by sub-block at the binding corner

### 2026-11-07

- **PR #787**: Bump Repo Skills 0.25.1 -> 0.25.10

### 2026-11-06

- **PR #783**: sim: measure gated-rail decay after the power switch opens
- **Issue #782** (closed): Power switch: measure gated-rail decay time and replace the t_rail_decay placeholder
- **PR #776**: docs: replace rail-settle placeholder in power intent with evidenced figure
- **Issue #708** (closed): Power gating: define and verify the power-intent flow for a gated digital domain
- **PR #780**: refactor: derive request-generator process sections from the CORNERS registry
- **Issue #778** (closed): Remove duplicated PROCESS_SECTIONS tables in sim/tools request generators

### 2026-11-05

- **PR #775**: refactor: share one SPICE continuation joiner and .SUBCKT pin reader
- **Issue #774** (closed): Consolidate duplicated SPICE continuation-join and .SUBCKT pin-list readers
- **PR #771**: docs(signoff): record working klt yield install route and the missing limit blocking item 6
- **Issue #707** (closed): Power gating: design a custom power-switch cell for the digital section

### 2026-11-04

- **Issue #734** (closed): Refresh extracted/routed ro-array startup records on the 30 um tapcell geometry
- **PR #737**: docs: record measured DR-0029 follow-up for the extracted ro-array startup family
- **PR #732**: evidence: refresh digital STA, activity and post-route records on the 30 um tapcell geometry
- **Issue #710** (closed): Area: rework floorplan utilisation and isolation channels toward < 0.05 mm^2
- **PR #768**: docs(floorplan): re-run the utilisation sweep on the post-709 inventory
- **Issue #730** (closed): Reconcile README/spec-row-status whole-block active figure (758.2 uW) with re-measured 749.4 uW
- **PR #765**: docs: quote post-#729 active power figure and regenerate signoff citations
- **PR #729**: feat(interface): drop raw_shift reset and size raw_bit_count from RAW_PACK_BITS, with measured digital chain
- **Issue #709** (closed): Area and power: FIFO and cell-inventory reductions toward the ratified bounds

### 2026-11-03

- **PR #763**: refactor: share record provenance derivation via harness.report
- **Issue #762** (closed): Consolidate duplicated record-provenance code in sim/tools into sim/harness/report.py

### 2026-11-02

- **Issue #654** (closed): T1 item 5.analog: klayout-tools#2533 is fixed; emit the ratified analog rows as klt sim envelopes

### 2026-11-01

- **Issue #414** (closed): Characterize deterministic supply-ripple sensitivity of the buffered RO array
- **PR #755**: Bump Repo Skills 0.24.7 -> 0.25.1

### 2026-10-30

- **PR #753**: refactor(sim): share pex DUT generator helpers and honour KLT in ring11
- **Issue #751** (closed): Consolidate helpers duplicated between the two pex build_dut.py generators
- **PR #749**: fix(harness): stream sha256_file in 1 MiB chunks
- **Issue #748** (closed): sim.harness.report.sha256_file reads whole file into memory; callers hash large artifacts
- **PR #747**: refactor: use the shared sha256_file in place of local digest helpers
- **Issue #744** (closed): Consolidate ~11 duplicated file-sha256 helpers onto the existing shared one
- **PR #746**: refactor(layout): share the ro_stage generator between ring1 and ring2
- **Issue #733** (closed): Share ro_stage build_shapes between ring1 and ring2 (as ro_nand2 already does)
- **PR #742**: sim: supersede the eight extracted-fullchip records after the PEX netlist refresh
- **Issue #739** (closed): Follow-on from PR #738: re-run extracted-fullchip PVT sims with refreshed cload values
- **PR #743**: fix: exempt pdk-models.json and declared netlist dependencies from the stored-bytes check
- **Issue #741** (closed): check:artifact-manifests rejects stored dependency snapshots and pdk-models.json that equal committed files
- **PR #738**: pex: resolve full-chip nets via DEF net name; refresh PEX evidence
- **Issue #736** (closed): pex: --fullchip-extract fails on main (inter-region label merge) and --check cache is stale
- **PR #728**: refactor: share cmd_run/cmd_record scaffold between power tools
- **PR #712**: sim: add power-intent spec and gate-level isolation/sequencing check for a gated digital section
- **Issue #727** (closed): ci: all jobs fail within 2s with no steps on a docs-only PR (runner startup failure?)
- **Issue #726** (closed): Dedupe cmd_run/cmd_record/_sanitize between power_switch.py and liveness_sampler_power.py

### 2026-10-29

- **PR #716**: evidence: price digital inventory levers against idle and area rows
- **PR #722**: refactor: share one git ls-files wrapper across sim/tools scripts
- **Issue #721** (closed): Consolidate duplicated git ls-files and file-SHA-256 helpers in sim/tools

### 2026-10-28

- **PR #714**: docs: record floorplan utilisation sweep toward the Area row
- **PR #713**: feat: add a 400 um PMOS header cell for the digital supply, with 45-point sizing evidence

### 2026-10-27

- **PR #703**: signoff: cite klt sta and functional envelopes for T1 item 5 digital
- **Issue #699** (closed): T1 item 5 (corner verification, digital): klt functional-verification envelope now, and the 15-point STA sweep as klt sta once klayout-tools#2858/#2739 close

### 2026-10-24

- **PR #696**: sim: record stored-evidence smoke-op run with verified artifact manifests
- **PR #694**: fix: exempt harness input snapshots from the committed-bytes manifest check
- **PR #692**: test: exempt generated WORK_LOG/WORK_PLAN from the DR citation gate
- **PR #688**: feat(sim): store raw output of new recorded runs in the artifact store
- **PR #471**: Disambiguate colliding DR-0011/DR-0012 citations and guard them
- **Issue #689** (closed): Confirm first full stored run_corners.py run: klt artifact verify exits 0 on a fleet worker
- **Issue #693** (closed): check:artifact-manifests fails on any recorded run: stored spinit equals committed harness files
- **Issue #691** (closed): Generated WORK_LOG/WORK_PLAN can reintroduce bare colliding DR citations from issue titles
- **Issue #686** (closed): Adopt the common artifact store for sim evidence (manifests in git, bytes via klt artifact)
- **Issue #468** (closed): Disambiguate the colliding DR-0011/DR-0012 citations (README links the wrong DR-0012) and guard them

### 2026-10-22

- **PR #684**: fix(signoff): re-pin item 9/10 inventories after README and ci.yml edits
- **Issue #683** (closed): main CI red after #433: signoff freshness and citation inventories 9/10 stale
- **PR #433**: Give the strict record-checksum CI step an npm check entry and parity coverage
- **Issue #432** (closed): Give the strict record-checksum CI step an npm check entry and parity coverage

### 2026-10-21

- **PR #679**: chore(digital): trim per-gate antenna tables from the committed ERC report
- **Issue #677** (closed): Trim 10 MB of per-gate tables from the committed digital ERC report
- **PR #675**: Bump Repo Skills 0.24.3 -> 0.24.7

### 2026-10-20

- **Issue #663** (closed): Remove run_array_liveness_tap_phase.py: finished one-experiment launcher (~600 LOC)
- **PR #672**: docs(sim): assess retiring the array tap-phase launcher; keep it pending replacement

### 2026-10-17

- **PR #667**: refactor(signoff): share the klt pex publish pipeline across publishers
- **PR #666**: refactor(sim): share behavioral record frontmatter across six runners
- **PR #646**: ci(nightly): pin yowasp-yosys to 0.69.0.0.post1233
- **Issue #665** (closed): Deduplicate signoff publish scripts: combiner_sampler and ring2 share one pipeline
- **Issue #660** (closed): Consolidate duplicated behavioral-record frontmatter across six sim/tb runners
- **Issue #630** (closed): PDK nightly red: Yosys 0.70 (yowasp-yosys, unpinned) makes trng_top.synth.{v,json} STALE
- **PR #664**: lvs: compare digital layout to trng_top.pnr.v as gate-level Verilog
- **PR #661**: signoff: cite hashed inventories for T1 items 1, 2, 9 and 10 on both partitions
- **PR #659**: docs(signoff): enumerate analog spec rows against klt 0.7.0 expr, declare no citable row
- **PR #658**: signoff: cite item 11 as a compound evidence set so both partitions grade
- **PR #657**: docs(signoff): record that no reproducible klt yield install route exists for item 6
- **Issue #662** (closed): T1 item 11 digital: compute LVS power_connectivity from a gate-level Verilog reference
- **Issue #655** (closed): T1 item 11: cite the ERC, LVS and P&R evidence as one compound set so the row grades for real instead of wrong_kind
- **Issue #653** (closed): T1 items 1, 2, 9 and 10: cite artifact-anchored evidence in both partitions

### 2026-10-16

- **PR #651**: Bump Repo Skills 0.24.1 -> 0.24.3

### 2026-10-15

- **PR #648**: refactor(layout): share ring NAND2 and ring assembly generators across ring1/ring2
- **Issue #346** (closed): Collapse duplicated ring1/ring2 layout generators (ro_nand2, ro_ring11) onto shared code
- **PR #647**: sim: report binding-corner jitter constant beside the stated sizing constant
- **Issue #628** (closed): Measure starved-cell jitter energy at the entropy-binding corner ss/+125C/3.63V (sizing currently applies the -40C value)
- **PR #641**: sim: run 2 MHz supply-ripple points as split fleet requests and record results
- **PR #640**: design: default digital_power_estimate to the ratified 2000 bps raw rate
- **Issue #639** (closed): Follow-on from PR #638: digital_power_estimate.py still cites DR-0010 as proposed and defaults to 1 Mbps
- **PR #638**: sim: carry ratified 2 kbps rate through rollup tools and docs; mark older rates historical
- **PR #637**: sim: supply-ripple susceptibility results, beat + convergence (part of #414)
- **Issue #585** (closed): Carry the 2 kbps Raw rate into the tools and documents #491 left at 1 Mbps / 500 bps
- **PR #586**: feat(spec): move the Raw rate row to 2 kbps and size the array at a = 7.32
- **Issue #491** (closed): Apply the mechanical edit set directed by ratified DR-0010 and DR-0011-rate (Raw rate row, sizing constant, derived figures)
- **PR #634**: Bump Repo Skills 0.19.5 -> 0.24.1

### 2026-10-13

- **PR #633**: sim: starved-cell jitter-energy at ss/+125C/3.63V on the batch fleet (Part A of #628)
- **PR #631**: Design study: price higher raw-rate entropy-source options from existing evidence (#629)
- **Issue #629** (closed): Design study: a higher-rate entropy source (multi-RO / metastability hybrid tap) if Mbps-class rates are needed

### 2026-10-11

- **PR #625**: test: skip changed-record end-to-end case when origin/main is not fetched
- **PR #624**: test: pin RCT/APT cutoff boundaries in RTL equivalence tests
- **PR #622**: test: require simulator-gated unit tests in the nightly
- **Issue #621** (closed): test_report end-to-end case errors when origin/main is not fetched (nightly dispatched on a branch)
- **Issue #620** (closed): RTL equivalence tests for rct_apt.v do not pin the APT cutoff boundary (>= vs > survives)
- **Issue #618** (closed): Make tool-gated RTL/ngspice tests runnable-and-required in at least one CI environment (iverilog tests skip everywhere in CI today)
- **Issue #614** (closed): Add unit tests for the shared layout generator check/main factories in layout/cells/_build_cli.py
- **PR #619**: test: cover signoff publishers (refusals, --backend argv, publication fields)
- **Issue #611** (closed): Add unit tests for the signoff publication scripts (publish_item7_analog, publish_combiner_sampler_pex) and dedupe their shared run_pex
- **PR #616**: Reserve klt output destinations before submission (#610)
- **PR #615**: chore: remove dead clk_at, contract_rows, convergence_text, unused ctrl
- **PR #613**: test: pin the _build_cli.py message contract with direct unit tests
- **PR #612**: Guard tran-noise records against duplicated noise realizations (#605)
- **PR #609**: fix: isolate each hostile-init sanity launch to the startup source it names
- **PR #608**: Share one klt-request emit/run scaffold across the sim evidence tools
- **PR #606**: Record that trnoise waveforms are not seed-reproducible on ngspice-46 (#574)
- **PR #604**: Add shellcheck lint:shell step (#591)
- **PR #600**: Replace hand-copied path-based module loaders with one helper (#553)
- **Issue #610** (closed): Reserve klt simulation output destinations before submission to preserve prior responses
- **Issue #605** (closed): Guard tran-noise records against duplicated noise realizations when runs share a process id
- **Issue #603** (closed): Remove dead functions clk_at, contract_rows, convergence_text (and dead local ctrl)
- **Issue #601** (closed): Add direct unit tests for layout/cells/_build_cli.py message contract
- **Issue #591** (closed): Run shellcheck over tracked shell scripts in lint and CI (bash -n is the only check today)
- **Issue #590** (closed): Share one klt-request emit/run scaffold across the sim tools and enforce the no-full-grid-local rule once
- **Issue #584** (closed): test_hostile_init_fixtures_affect_plain_batch_but_not_the_policy fails on hosts with ngspice-46
- **Issue #574** (closed): ngspice-46 transient-noise (trnoise) draws are not reproduced by the recorded seed
- **Issue #553** (closed): Replace 24 hand-copied path-based module loaders with one helper

- **PR #599**: refactor: dedupe the layout generators' gds_path/check/main tail into _build_cli
- **PR #598**: docs: record the second-pass LU.3/LU.4 source re-check in DR-0030
- **PR #597**: spec: DR-0020 status note, FIFO_DEPTH = 2 holds at the 2 kbps raw rate
- **PR #596**: Reject tracked raw simulation artifacts with no evidence record
- **PR #595**: Migrate sim/tests loaders to load_module_from_path (#553, batch 2)
- **Issue #593** (closed): Reject tracked raw simulation artifacts with no evidence record
- **Issue #589** (closed): Dedup the gds_path/check/main boilerplate repeated in every layout generator
- **Issue #583** (closed): DR-0020 revisit trigger fired: re-examine output FIFO_DEPTH at the 2 kbps raw rate
- **PR #592**: Redact absolute parameterized PDK paths from model manifest diagnostics
- **PR #588**: Freeze ngspice startup-script bytes before sweeps and preserve them in raw evidence
- **PR #587**: Add load_module_from_path helper and migrate production loaders (batch 1 of #553)
- **PR #580**: docs: correct what the Area row's 351.6 % figure is (#495)
- **PR #579**: Control ambient ngspice start-up configuration in harness runs
- **PR #578**: Reject DUT includes that collide with generated simulation artifacts
- **PR #577**: Record the outcome of the LU.3/LU.4 controlled-DRM source search (#486)
- **PR #576**: Add a relative markdown link guard to npm run lint (and fix existing broken links)
- **PR #573**: Enforce harness ownership of stochastic simulation seed controls
- **PR #572**: Reject nonpositive simulation timeout bounds before launching ngspice
- **PR #567**: Deduplicate git blob SHA-1 helper onto sim/harness/report.py (#557)
- **Issue #582** (closed): Freeze ngspice startup-script bytes before sweeps and preserve them in raw evidence
- **Issue #575** (closed): Control ambient ngspice startup configuration in evidence-producing harness runs
- **Issue #570** (closed): Add a relative markdown link guard to npm run lint (and fix existing broken links)
- **Issue #569** (closed): Redact absolute parameterized PDK paths from model manifest diagnostics
- **Issue #566** (closed): Enforce harness ownership of stochastic simulation seed controls
- **Issue #565** (closed): Reject DUT include filenames that collide with generated simulation artifacts
- **Issue #563** (closed): Reject nonpositive simulation timeout bounds before launching ngspice
- **Issue #557** (closed): Deduplicate git blob SHA-1 helper: 4 copies across sim/harness and sim/tools
- **Issue #495** (closed): Area row status text predates the composed layout
- **PR #568**: Record PDK model-content identity in new simulation evidence
- **PR #564**: Bound the default concurrency of sim/characterize.py
- **PR #560**: ci: pin GitHub Actions to verified commit SHAs and guard against mutable refs
- **PR #559**: Publish SPICE evidence records with exclusive creation
- **PR #555**: Centralise the superseded-record filter and latest-record selection (#554)
- **Issue #562** (closed): Record PDK model-content fingerprints in new simulation evidence
- **Issue #561** (closed): Auditor Capability Request: Python interpreter unavailable for repository checks
- **Issue #558** (closed): Bound the default concurrency of sim/characterize.py instead of using every core
- **Issue #554** (closed): Centralise the superseded-record filter and latest-record selection in one shared reader
- **Issue #544** (closed): Pin GitHub Actions to commit SHAs and guard against mutable refs
- **Issue #539** (closed): Use exclusive publication for SPICE evidence Markdown
- **PR #552**: Scope whole-record measurement readers to the primary Result section
- **PR #551**: Validate multi-seed summary bullets in the shared record parser
- **PR #550**: Freeze SPICE inputs per invocation and hash the captured bytes
- **PR #549**: Pin the OpenROAD image that produced the committed artefacts (#507)
- **PR #545**: Validate raw-artifact path containment before verifying evidence
- **PR #543**: Require final-tree CI-gate validation in verification guidance
- **PR #535**: Validate numeric exponent tokens and finiteness in evidence bullets (#529)
- **Issue #548** (closed): Scope whole-record measurement readers to primary Result sections
- **Issue #547** (closed): Validate finite means, spreads, and seed counts in multi-seed evidence summaries
- **Issue #515** (closed): Freeze SPICE source inputs for consistent multi-corner evidence
- **Issue #507** (closed): Build/runtime failure on main: nightly SDF freshness fails on engine_version
- **Issue #541** (closed): Validate raw-artifact path containment before verifying evidence
- **Issue #508** (closed): Builder validation omits repository CI gates before review
- **Issue #529** (closed): Validate numeric exponent tokens and finiteness when reading evidence Markdown

