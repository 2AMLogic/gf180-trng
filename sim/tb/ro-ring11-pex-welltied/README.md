# Ring1 well-tie comparison

This fixture measures how ring1's period, supply current and output swing
changed when the 23 floating PMOS bodies in its October 2026 extraction
were tied to `vddr`. The four files in `floating-baseline/` come from commit
`84a135fb`, before the layout had drawn well taps. Section 9 compares the
schematic, floating and ideal-tie results at all 27 process, voltage and
temperature corners. [Per-corner results](../../characterization-post-layout-extracted.md#9-2026-10-09-delta-ring1-with-the-pmos-wells-tied-issue-339).

From the repository root, verify the extracted netlist and the self-contained
testbench against those inputs. This check runs offline.

```sh
python3 sim/tb/ro-ring11-pex-welltied/build_welltied.py --check
```

To repeat the grid on the batch fleet, use the request shipped with the
fixture. The recorded run used klt 0.6.0 and ngspice-46.

```sh
klt sim --backend batch -o welltied-run sim/tb/ro-ring11-pex-welltied/request.json --format json > welltied-report.json
```
