#!/usr/bin/env python3
"""Unit tests for `layout/pex/build.py`'s full-chip (inter-region) delta
composition (issue #232, DR-0025).

DR-0025 authorises pricing the `ro1`/`ro2` inter-region trunks as a DELTA
over what `layout/pex/ro_ring11(_ring2).routed.extracted.spice` and
`layout/pex/combiner_sampler.routed.extracted.spice` already carry for that
same physical net -- summing the full-chip extraction's own merged value on
top of those would double-count. `_reconcile_delta` is the one function that
arithmetic runs through, and it must raise (compose nothing) rather than
silently return a number that does not close.

These tests hold that claim two ways:

1. **The arithmetic itself** (`_reconcile_delta`), directly, with synthetic
   inputs -- including a deliberately mismatched one that must raise. This
   needs no `klt` and no PDK.
2. **The committed report and netlist**, if `--fullchip-extract` has been
   run at least once (`layout/pex/reports/fullchip_parasitics.json` and
   `layout/pex/sampler_core.fullchip.extracted.spice` both exist): the
   report's own recorded `fullchip`/`ring_intra_region`/
   `combiner_sampler_intra_region`/`delta` figures must reconcile with each
   other, and the composed netlist's inserted `R`/`C` values must equal the
   report's own `delta` figures -- so the JSON report and the SPICE artefact
   it fed can never silently drift apart. Skipped (not failed) if that
   report does not exist yet, the same convention
   `layout/tests/test_verify.py` uses for a machine-local PDK absence --
   see `layout/pex/build.py`'s own docstring for why the full-chip
   extraction is never run unconditionally.

A third group (issue #1109) holds `_fullchip_extract_args` to reading its
declared pin list through the public design reader without loading the
floorplan builder, keeps its argument list identical to the one the
committed report records, and holds the two unreadable-reference cases to
the `FlowError` the CLI catches.
"""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

LAYOUT_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = LAYOUT_DIR.parent
PEX_DIR = LAYOUT_DIR / "pex"
FULLCHIP_REPORT = PEX_DIR / "reports" / "fullchip_parasitics.json"
FULLCHIP_NETLIST = PEX_DIR / "sampler_core.fullchip.extracted.spice"

sys.path.insert(0, str(REPO_ROOT))

from layout.pex import build as pex_build  # noqa: E402
from layout.pex import fullchip  # noqa: E402
from layout.pex.fullchip import (  # noqa: E402
    FlowError,
    _coupling_total_ff,
    _fullchip_cache_key,
    _label_aliases,
    _net_labels,
    _parasitics_entry_by_label,
    _parasitics_entry_for_port,
    _reconcile_cached_report,
    _reconcile_delta,
    compute_fullchip_report,
)


class NetLabelResolutionTests(unittest.TestCase):
    """`_parasitics_entry_by_label` in isolation.

    Flat extraction of the composed stream joins every drawn label on a net
    into one name, so the inter-region net `design/floorplan_netlist.py`
    calls `ro1` arrives as `a|ro1|y`. Resolving it by exact name silently
    finds nothing; resolving it by substring would match `ro10` or
    `foo_ro1`. These tests hold the middle ground -- label-component
    matching -- and, more importantly, hold the failure modes to a raise
    rather than a guess.
    """

    @staticmethod
    def _payload(*names):
        return {
            "parasitics": {
                "nets": [
                    {"net": n, "net_id": i, "resistance_ohm": 1.0, "capacitance_ff": 1.0}
                    for i, n in enumerate(names)
                ]
            }
        }

    def test_splits_on_both_label_separators(self):
        self.assertEqual(_net_labels("a|ro1|y"), {"a", "ro1", "y"})
        self.assertEqual(_net_labels("q,raw_bit"), {"q", "raw_bit"})
        self.assertEqual(_net_labels("clk"), {"clk"})

    def test_resolves_a_label_inside_a_joined_name(self):
        entry = _parasitics_entry_by_label(self._payload("a|ro1|y", "a|ro2|y", "clk"), "ro1")
        self.assertEqual(entry["net"], "a|ro1|y")

    def test_a_label_that_is_only_a_substring_does_not_match(self):
        """`ro1` must not resolve against `ro10`, and must not resolve
        against a net merely because some other label contains it."""
        with self.assertRaises(FlowError):
            _parasitics_entry_by_label(self._payload("a|ro10|y", "ro1x"), "ro1")

    def test_an_ambiguous_label_raises_rather_than_picking_one(self):
        with self.assertRaises(FlowError):
            _parasitics_entry_by_label(self._payload("a|ro1|y", "ro1|z"), "ro1")

    def test_resolves_through_a_def_net_name_alias(self):
        """`--def-net-names` drops the drawn labels from a net carrying
        `digital`'s DEF routing: `ring_bit1` arrives as bare `ring_bit[0]`."""
        payload = self._payload("raw_bit", "ring_bit[0]", "ring_bit[1]")
        entry = _parasitics_entry_by_label(payload, "ring_bit1", {"ring_bit[0]"})
        self.assertEqual(entry["net"], "ring_bit[0]")

    def test_an_alias_cannot_hide_a_split_net(self):
        """Joined is one net; the drawn label and the DEF name on two
        different nets is an open and must raise, not pick one."""
        payload = self._payload("q|ring_bit1", "ring_bit[0]")
        with self.assertRaises(FlowError):
            _parasitics_entry_by_label(payload, "ring_bit1", {"ring_bit[0]"})

    def test_label_aliases_come_from_the_digital_endpoint(self):
        from design.floorplan_netlist import INTER_REGION_NETS

        by_name = {n["name"]: n for n in INTER_REGION_NETS}
        self.assertEqual(_label_aliases(by_name["ring_bit1"]), {"ring_bit[0]"})
        self.assertEqual(_label_aliases(by_name["ro1"]), set())

    def test_an_extraction_without_parasitics_raises(self):
        with self.assertRaises(FlowError):
            _parasitics_entry_by_label({"parasitics": None}, "ro1")


class CouplingTotalTests(unittest.TestCase):
    """Coupling capacitance is reported beside the delta, never folded into
    it -- see `layout/pex/build.py`'s docstring. A net with no `coupled[]`
    entry at all must read 0.0, not raise."""

    def test_sums_every_coupled_pair(self):
        entry = {"coupled": [{"capacitance_ff": 0.04}, {"capacitance_ff": 0.0373}]}
        self.assertAlmostEqual(_coupling_total_ff(entry), 0.0773)

    def test_no_coupling_reads_zero(self):
        self.assertEqual(_coupling_total_ff({}), 0.0)
        self.assertEqual(_coupling_total_ff({"coupled": []}), 0.0)


class FullchipCacheKeyTests(unittest.TestCase):
    """The iteration cache is keyed on the invocation, minus `-o`.

    A flag, a pin or an input path that changes what the extractor computes
    MUST miss the cache -- composing tens-of-minutes-old numbers from a
    different run is exactly the failure this cache could cause. The output
    path is the one argument that changes nothing about the result, and
    keying on it would cost a full re-extraction for a scratch-directory
    move."""

    def test_output_path_is_not_part_of_the_key(self):
        a = ["extract", "x.gds", "--parasitics", "-o", "one/place.spice"]
        b = ["extract", "x.gds", "--parasitics", "-o", "another/place.spice"]
        self.assertEqual(_fullchip_cache_key(a), _fullchip_cache_key(b))
        self.assertEqual(_fullchip_cache_key(a), ["extract", "x.gds", "--parasitics"])

    def test_the_long_output_flag_is_dropped_too(self):
        self.assertEqual(
            _fullchip_cache_key(["extract", "--output", "p.spice", "--parasitics"]),
            ["extract", "--parasitics"],
        )

    def test_any_other_argument_change_changes_the_key(self):
        base = ["extract", "x.gds", "--parasitics", "--pins", "a,b"]
        self.assertNotEqual(
            _fullchip_cache_key(base),
            _fullchip_cache_key(["extract", "x.gds", "--parasitics", "--pins", "a,b,c"]),
        )
        self.assertNotEqual(
            _fullchip_cache_key(base),
            _fullchip_cache_key(["extract", "y.gds", "--parasitics", "--pins", "a,b"]),
        )


#: What a fresh `import layout.pex.fullchip` must NOT pull in (issue #1109).
#: Reaching into the floorplan builder for its private `_reference_top_pins`
#: loaded all five: the builder itself, digital LVS, both the area and the
#: digital power estimators, and the floorplan supply ERC. None has anything
#: to do with parasitic extraction.
FLOORPLAN_BUILDER_MODULES = (
    "layout.floorplan.floorplan",
    "layout.digital.lvs",
    "area_estimate",
    "digital_power_estimate",
    "layout.floorplan.erc_supply",
)

_FRESH_IMPORT_PROBE = (
    "import json, sys\n"
    "sys.path.insert(0, %r)\n"
    "import layout.pex.fullchip\n"
    "args = layout.pex.fullchip._fullchip_extract_args(layout.pex.fullchip.FULLCHIP_WORK_DIR)\n"
    "print(json.dumps({'args': args,\n"
    "                  'loaded': sorted(m for m in sys.modules if m in %r)}))\n"
) % (str(REPO_ROOT), FLOORPLAN_BUILDER_MODULES)


def _fresh_import_probe() -> dict:
    """Import full-chip PEX in a fresh interpreter and build its extractor
    argument list there.

    `sys.modules` is the only witness to what an import loads, and this
    process has already loaded the floorplan builder through sibling test
    modules -- so the probe has to run in a subprocess, or it would report
    this process's history rather than the import's own footprint."""
    done = subprocess.run(
        [sys.executable, "-c", _FRESH_IMPORT_PROBE],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=120,
    )
    if done.returncode != 0:
        raise AssertionError(f"fresh-import probe failed:\n{done.stderr}")
    return json.loads(done.stdout)


class FullchipImportFootprintTests(unittest.TestCase):
    """`_fullchip_extract_args` reads the declared pin list through
    `design/floorplan_netlist.reference_top_pins` -- the public reader PEX
    already reaches through -- not the floorplan builder's private
    `_reference_top_pins`, and its argument list does not change."""

    def test_a_fresh_import_does_not_load_the_floorplan_builder(self):
        self.assertEqual(_fresh_import_probe()["loaded"], [])

    @unittest.skipUnless(
        FULLCHIP_REPORT.is_file(),
        f"{FULLCHIP_REPORT.relative_to(REPO_ROOT)} does not exist yet -- its "
        "recorded `extraction.command` is the baseline for this test",
    )
    def test_the_argument_list_is_the_one_the_committed_report_records(self):
        """The committed report's own `extraction.command` was written from
        the argument list the floorplan-builder path built: every pin, in
        header order. The design reader must build that same list."""
        recorded = json.loads(FULLCHIP_REPORT.read_text())["extraction"]["command"]
        self.assertEqual("klt " + " ".join(_fresh_import_probe()["args"]), recorded)


class FullchipExtractArgsErrorTests(unittest.TestCase):
    """A reference whose top header cannot be read surfaces as the
    `FlowError` `layout/pex/build.py`'s `main()` catches, naming both the
    reference and the requested top -- not as the design reader's own
    `FloorplanNetlistError`, and not as a bare `FileNotFoundError` for a
    file that is not there at all."""

    @staticmethod
    def _args_under(reference: Path) -> list[str]:
        with mock.patch.object(fullchip, "FULLCHIP_LVS_REFERENCE", reference):
            return fullchip._fullchip_extract_args(fullchip.FULLCHIP_WORK_DIR)

    def assert_names_reference_and_top(self, message: str, reference: Path) -> None:
        self.assertIn(str(reference.relative_to(REPO_ROOT)), message)
        self.assertIn("`.SUBCKT trng_floorplan`", message)

    def test_a_missing_reference_file_raises_flowerror(self):
        missing = REPO_ROOT / "layout" / "floorplan" / "no-such.lvs_reference.spice"
        with self.assertRaises(FlowError) as caught:
            self._args_under(missing)
        self.assert_names_reference_and_top(str(caught.exception), missing)

    def test_a_reference_without_the_top_header_raises_flowerror(self):
        # Under REPO_ROOT, like the real reference: the reader formats its
        # message with `path.relative_to(REPO_ROOT)`.
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp:
            headerless = Path(tmp) / "ref.spice"
            headerless.write_text(".SUBCKT other a b\n.ENDS other\n")
            with self.assertRaises(FlowError) as caught:
                self._args_under(headerless)
            self.assert_names_reference_and_top(str(caught.exception), headerless)


class FullchipCliReferenceErrorTests(unittest.TestCase):
    """`layout/pex/build.py --fullchip-extract` reports an unreadable
    reference through its `main()`'s `FlowError` handler -- `error: ...` on
    stderr, exit status 1 -- never a traceback. The tools gate and the
    intra-region extractions are stubbed: this is the CLI's error path, not
    a `klt` run."""

    @staticmethod
    def _run_cli(reference: Path, work: Path) -> tuple[int, str]:
        with (
            mock.patch("shutil.which", return_value="/usr/bin/klt"),
            mock.patch.object(pex_build, "resolve_pdk", return_value=object()),
            mock.patch.object(fullchip, "FULLCHIP_WORK_DIR", work),
            mock.patch.object(fullchip, "FULLCHIP_LVS_REFERENCE", reference),
            mock.patch.object(fullchip, "_extract_intra_region", return_value=({}, {}, {}, {})),
        ):
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                rc = pex_build.main(["--fullchip-extract"])
        return rc, err.getvalue()

    def test_a_missing_reference_file_is_a_flow_error_on_the_cli(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp:
            rc, err = self._run_cli(Path(tmp) / "no-such.lvs_reference.spice", Path(tmp) / "work")
        self.assertEqual(rc, 1)
        self.assertTrue(err.startswith("error: "), err)
        self.assertIn("no-such.lvs_reference.spice", err)
        self.assertIn("`.SUBCKT trng_floorplan`", err)

    def test_a_reference_without_the_top_header_is_a_flow_error_on_the_cli(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as tmp:
            headerless = Path(tmp) / "ref.spice"
            headerless.write_text(".SUBCKT other a b\n.ENDS other\n")
            rc, err = self._run_cli(headerless, Path(tmp) / "work")
        self.assertEqual(rc, 1)
        self.assertTrue(err.startswith("error: "), err)
        self.assertIn("ref.spice", err)
        self.assertIn("`.SUBCKT trng_floorplan`", err)


class ReconcileDeltaArithmeticTests(unittest.TestCase):
    """`_reconcile_delta` in isolation -- no `klt`, no PDK, no committed
    artefact required."""

    def test_delta_is_fullchip_less_every_part(self):
        fullchip = {"resistance_ohm": 39.0, "capacitance_ff": 7.5}
        parts = [
            {"resistance_ohm": 10.0, "capacitance_ff": 2.0},
            {"resistance_ohm": 5.0, "capacitance_ff": 0.5},
        ]
        delta = _reconcile_delta("ro1", fullchip, parts)
        self.assertAlmostEqual(delta["resistance_ohm"], 39.0 - 15.0)
        self.assertAlmostEqual(delta["capacitance_ff"], 7.5 - 2.5)

    def test_single_part_subtracts_cleanly(self):
        fullchip = {"resistance_ohm": 20.0, "capacitance_ff": 3.0}
        parts = [{"resistance_ohm": 1.0, "capacitance_ff": 0.4}]
        delta = _reconcile_delta("raw_bit", fullchip, parts)
        self.assertAlmostEqual(delta["resistance_ohm"], 19.0)
        self.assertAlmostEqual(delta["capacitance_ff"], 2.6)

    def test_a_negative_residual_within_float_tolerance_is_clamped_to_zero(self):
        # klt's own JSON rounds resistance_ohm to 4 decimals and
        # capacitance_ff to 6 -- a part sum that lands a hair above the
        # merged total by pure rounding must not raise, and must not write
        # a negative R/C card.
        fullchip = {"resistance_ohm": 10.0, "capacitance_ff": 1.0}
        parts = [{"resistance_ohm": 10.0000005, "capacitance_ff": 1.00000005}]
        delta = _reconcile_delta("ro2", fullchip, parts)
        self.assertEqual(delta["resistance_ohm"], 0.0)
        self.assertEqual(delta["capacitance_ff"], 0.0)

    def test_arithmetic_that_does_not_close_raises_flowerror(self):
        """The load-bearing negative case: a merged net materially SMALLER
        than the sum of its own already-extracted intra-region parts can
        only be a labelling/positional-identification bug (parasitics are
        only ever added by more wire, never removed) -- this must raise,
        never silently compose a wrong number."""
        fullchip = {"resistance_ohm": 5.0, "capacitance_ff": 7.5}
        parts = [
            {"resistance_ohm": 10.0, "capacitance_ff": 2.0},
            {"resistance_ohm": 5.0, "capacitance_ff": 0.5},
        ]
        with self.assertRaises(FlowError):
            _reconcile_delta("ro1", fullchip, parts)

    def test_capacitance_alone_failing_to_close_also_raises(self):
        fullchip = {"resistance_ohm": 39.0, "capacitance_ff": 1.0}
        parts = [{"resistance_ohm": 10.0, "capacitance_ff": 2.0}]
        with self.assertRaises(FlowError):
            _reconcile_delta("ro1", fullchip, parts)


def _fake_block(*ports: tuple[str, float, float]) -> tuple[dict, dict]:
    """A minimal stand-in for one `klt extract` response plus its resolved
    `{pin_index: port name}` map: one promoted port and one parasitics entry
    per `(pin, resistance_ohm, capacitance_ff)` argument, promoted in that
    order."""
    nets = []
    parasitics = []
    port_map = {}
    for idx, (pin, resistance_ohm, capacitance_ff) in enumerate(ports):
        nets.append({"name": pin, "net_id": 7 + idx, "pin_index": idx})
        parasitics.append(
            {
                "net": pin,
                "net_id": 7 + idx,
                "resistance_ohm": resistance_ohm,
                "capacitance_ff": capacitance_ff,
            }
        )
        port_map[idx] = pin
    payload = {"pin_count": len(ports), "nets": nets, "parasitics": {"nets": parasitics}}
    return payload, port_map


class ParasiticsEntryForPortTests(unittest.TestCase):
    """`_parasitics_entry_for_port`: the one lookup the report producer
    (`compute_fullchip_report`) and the staleness check
    (`_reconcile_cached_report`) both resolve an intra-region port's parasitics
    through -- resolved port name -> `pin_index` -> `net_id` -> exactly one
    `parasitics.nets[]` entry."""

    def test_resolves_a_port_through_its_pin_index_and_net_id(self):
        payload, ports = _fake_block(("rn1", 200.0, 1.0), ("rn2", 300.0, 2.0))
        entry = _parasitics_entry_for_port(payload, ports, "rn2")
        self.assertEqual(entry["net"], "rn2")
        self.assertEqual((entry["resistance_ohm"], entry["capacitance_ff"]), (300.0, 2.0))

    def test_the_net_id_selects_the_entry_not_its_position_in_the_list(self):
        """`parasitics.nets[]` is keyed by `net_id`, not listed in `.SUBCKT`
        order: an entry listed out of port order is still the one found."""
        payload, ports = _fake_block(("rn1", 200.0, 1.0), ("rn2", 300.0, 2.0))
        payload["parasitics"]["nets"].reverse()
        entry = _parasitics_entry_for_port(payload, ports, "rn1")
        self.assertEqual(entry["net"], "rn1")
        self.assertEqual((entry["resistance_ohm"], entry["capacitance_ff"]), (200.0, 1.0))

    def test_a_port_name_that_was_never_resolved_raises(self):
        """A name absent from the resolved `{pin_index: port name}` map must
        raise, never fall through to another port's parasitics."""
        payload, ports = _fake_block(("ro", 100.0, 8.0))
        with self.assertRaisesRegex(FlowError, "no resolved port named 'rn1'"):
            _parasitics_entry_for_port(payload, ports, "rn1")

    def test_a_resolved_port_with_no_parasitics_entry_raises(self):
        payload, ports = _fake_block(("ro", 100.0, 8.0))
        payload["parasitics"]["nets"].clear()
        with self.assertRaises(FlowError):
            _parasitics_entry_for_port(payload, ports, "ro")


class ComputeFullchipReportTests(unittest.TestCase):
    """`compute_fullchip_report` end to end over synthetic blocks.

    This is the function whose output `--fullchip-extract` commits as
    `layout/pex/reports/fullchip_parasitics.json`, and whose port-to-parasitics
    lookup `_reconcile_cached_report` repeats on every ordinary
    `layout/pex/build.py` / `--check` run. Every port below carries its own
    R/C, so a lookup that read the wrong ring (ring1 vs ring2) or the wrong
    `combiner_sampler` port (`rn1` vs `rn2`, or any of the four output taps)
    shows up as a wrong number rather than passing unnoticed.
    """

    @staticmethod
    def _blocks() -> tuple[dict, dict, dict, dict]:
        """`(ring_payloads, ring_ports, cs_payload, cs_ports)` in the shape
        `build()`'s own intra-region extraction hands its callers."""
        ring1, ring1_ports = _fake_block(("ro", 100.0, 8.0))
        ring2, ring2_ports = _fake_block(("ro", 110.0, 9.0))
        cs, cs_ports = _fake_block(
            ("rn1", 200.0, 1.0),
            ("rn2", 300.0, 2.0),
            ("raw_bit", 400.0, 3.0),
            ("raw_valid", 500.0, 4.0),
            ("ring_bit1", 600.0, 5.0),
            ("ring_bit2", 700.0, 6.0),
        )
        return (
            {"ro_ring11": ring1, "ro_ring11_ring2": ring2},
            {"ro_ring11": ring1_ports, "ro_ring11_ring2": ring2_ports},
            cs,
            cs_ports,
        )

    @staticmethod
    def _fullchip_payload(coupled_ff: float = 0.0) -> dict:
        """The full-chip extraction's own merged net per inter-region net, by
        the joined name flat extraction reports it under (the committed
        report's own `fullchip_net_name` values)."""
        nets = [
            {"net": "a|ro1|y", "net_id": 11, "resistance_ohm": 1000.0, "capacitance_ff": 50.0},
            {"net": "a|ro2|y", "net_id": 12, "resistance_ohm": 2000.0, "capacitance_ff": 60.0},
            {"net": "raw_bit", "net_id": 13, "resistance_ohm": 3000.0, "capacitance_ff": 70.0},
            {"net": "raw_valid", "net_id": 14, "resistance_ohm": 4000.0, "capacitance_ff": 80.0},
            {"net": "ring_bit[0]", "net_id": 15, "resistance_ohm": 5000.0, "capacitance_ff": 90.0},
            {"net": "ring_bit[1]", "net_id": 16, "resistance_ohm": 6000.0, "capacitance_ff": 100.0},
        ]
        if coupled_ff:
            nets[0]["coupled"] = [{"capacitance_ff": coupled_ff}]
        return {"parasitics": {"nets": nets}}

    def test_each_entropy_tap_reads_its_own_ring_and_own_sampler_port(self):
        report = compute_fullchip_report(self._fullchip_payload(), *self._blocks())
        self.assertEqual(sorted(report["entropy_tap"]), ["ro1", "ro2"])
        ro1, ro2 = report["entropy_tap"]["ro1"], report["entropy_tap"]["ro2"]
        self.assertEqual(
            (ro1["ring_region"], ro1["ring_pin"], ro1["cs_pin"]), ("ring1", "ro", "rn1")
        )
        self.assertEqual(
            (ro2["ring_region"], ro2["ring_pin"], ro2["cs_pin"]), ("ring2", "ro", "rn2")
        )
        self.assertEqual(
            ro1["ring_intra_region"],
            {"resistance_ohm": 100.0, "capacitance_ff": 8.0},
        )
        self.assertEqual(
            ro2["ring_intra_region"],
            {"resistance_ohm": 110.0, "capacitance_ff": 9.0},
        )
        self.assertEqual(
            ro1["combiner_sampler_intra_region"],
            {"resistance_ohm": 200.0, "capacitance_ff": 1.0},
        )
        self.assertEqual(
            ro2["combiner_sampler_intra_region"],
            {"resistance_ohm": 300.0, "capacitance_ff": 2.0},
        )

    def test_entropy_tap_delta_is_fullchip_less_ring_less_combiner_sampler(self):
        report = compute_fullchip_report(self._fullchip_payload(), *self._blocks())
        self.assertEqual(
            report["entropy_tap"]["ro1"]["delta"],
            {"resistance_ohm": 1000.0 - 100.0 - 200.0, "capacitance_ff": 50.0 - 8.0 - 1.0},
        )
        self.assertEqual(
            report["entropy_tap"]["ro2"]["delta"],
            {"resistance_ohm": 2000.0 - 110.0 - 300.0, "capacitance_ff": 60.0 - 9.0 - 2.0},
        )

    def test_each_output_load_reads_its_own_sampler_port(self):
        report = compute_fullchip_report(self._fullchip_payload(), *self._blocks())
        loads = report["driver_side_load"]
        self.assertEqual(sorted(loads), ["raw_bit", "raw_valid", "ring_bit1", "ring_bit2"])
        self.assertEqual(loads["raw_bit"]["cs_pin"], "raw_bit")
        self.assertEqual(loads["ring_bit1"]["cs_pin"], "ring_bit1")
        self.assertEqual(
            [loads[n]["combiner_sampler_intra_region"]["resistance_ohm"] for n in sorted(loads)],
            [400.0, 500.0, 600.0, 700.0],
        )

    def test_output_load_delta_is_fullchip_less_combiner_sampler(self):
        report = compute_fullchip_report(self._fullchip_payload(), *self._blocks())
        self.assertEqual(
            report["driver_side_load"]["raw_bit"]["delta"],
            {"resistance_ohm": 3000.0 - 400.0, "capacitance_ff": 70.0 - 3.0},
        )
        self.assertEqual(
            report["driver_side_load"]["ring_bit2"]["delta"],
            {"resistance_ohm": 6000.0 - 700.0, "capacitance_ff": 100.0 - 6.0},
        )

    def test_a_fullchip_net_that_resolves_to_nothing_raises(self):
        """Raise rather than guess: a merged net carrying neither the drawn
        label nor its DEF alias must not silently compose a delta from some
        other net."""
        payload = self._fullchip_payload()
        payload["parasitics"]["nets"][1]["net"] = "a|y"
        with self.assertRaises(FlowError):
            compute_fullchip_report(payload, *self._blocks())

    def test_coupling_capacitance_is_reported_beside_the_delta_not_in_it(self):
        plain = compute_fullchip_report(self._fullchip_payload(), *self._blocks())
        coupled = compute_fullchip_report(self._fullchip_payload(coupled_ff=0.75), *self._blocks())
        self.assertEqual(plain["entropy_tap"]["ro1"]["fullchip_coupling_capacitance_ff"], 0.0)
        self.assertEqual(coupled["entropy_tap"]["ro1"]["fullchip_coupling_capacitance_ff"], 0.75)
        self.assertEqual(
            coupled["entropy_tap"]["ro1"]["delta"], plain["entropy_tap"]["ro1"]["delta"]
        )

    def test_the_staleness_check_accepts_what_the_producer_records(self):
        """Producer and checker must agree port for port: a report this
        function writes from a set of blocks passes `_reconcile_cached_report`
        against those same blocks, and fails against a block whose drawn
        parasitics have moved on."""
        blocks = self._blocks()
        report = compute_fullchip_report(self._fullchip_payload(), *blocks)
        _reconcile_cached_report(report, *blocks)

        drifted_cs, drifted_cs_ports = _fake_block(
            ("rn1", 200.0, 1.0),
            ("rn2", 300.0, 2.0),
            ("raw_bit", 400.0, 3.0),
            ("raw_valid", 500.0, 4.5),
            ("ring_bit1", 600.0, 5.0),
            ("ring_bit2", 700.0, 6.0),
        )
        with self.assertRaises(FlowError):
            _reconcile_cached_report(
                report, blocks[0], blocks[1], drifted_cs, drifted_cs_ports
            )


class CachedReportStalenessGuardTests(unittest.TestCase):
    """`_reconcile_cached_report` is what lets every ordinary
    `layout/pex/build.py` / `--check` run be cheap AND honest: it composes
    from the committed report rather than re-running a tens-of-minutes
    extraction, so something has to notice when that committed report stops
    describing the geometry on disk. It re-reads the cheap intra-region
    extractions (which `build()` runs anyway, for the routing-level path)
    and holds the report's own recorded intra-region R/C to them.

    These tests are the reason the composed netlist can be trusted without
    re-extracting: the guard fires on drift instead of composing from a
    stale number.
    """

    def _fixture(self, ring_r=105.8341, ring_c=7.889961, cs_r=88.1193, cs_c=0.585014):
        ring1, ring1_ports = _fake_block(("ro", ring_r, ring_c))
        ring2, ring2_ports = _fake_block(("ro", ring_r, ring_c))
        cs, cs_ports = _fake_block(("rn1", cs_r, cs_c))
        cached = {
            "entropy_tap": {
                "ro1": {
                    "ring_region": "ring1",
                    "ring_pin": "ro",
                    "cs_pin": "rn1",
                    "ring_intra_region": {
                        "resistance_ohm": 105.8341,
                        "capacitance_ff": 7.889961,
                    },
                    "combiner_sampler_intra_region": {
                        "resistance_ohm": 88.1193,
                        "capacitance_ff": 0.585014,
                    },
                }
            },
            "driver_side_load": {},
        }
        return (
            cached,
            {"ro_ring11": ring1, "ro_ring11_ring2": ring2},
            {"ro_ring11": ring1_ports, "ro_ring11_ring2": ring2_ports},
            cs,
            cs_ports,
        )

    def test_a_report_matching_a_fresh_extraction_passes(self):
        _reconcile_cached_report(*self._fixture())

    def test_drifted_ring_side_capacitance_raises(self):
        with self.assertRaises(FlowError):
            _reconcile_cached_report(*self._fixture(ring_c=8.4))

    def test_drifted_combiner_sampler_side_resistance_raises(self):
        with self.assertRaises(FlowError):
            _reconcile_cached_report(*self._fixture(cs_r=91.0))


@unittest.skipUnless(
    FULLCHIP_REPORT.is_file(),
    f"{FULLCHIP_REPORT.relative_to(REPO_ROOT)} does not exist yet -- run "
    "`python3 layout/pex/build.py --fullchip-extract` first (requires klt "
    "and the gf180mcu PDK; see layout/pex/build.py's own docstring for why "
    "this is a separate, opt-in step)",
)
class CommittedFullchipReportReconciliationTests(unittest.TestCase):
    """The COMMITTED report and netlist, if a `--fullchip-extract` run has
    ever produced one. Skipped (not failed) otherwise -- this is a
    staleness guard on artefacts that exist, not a mandate that they do
    (`layout/tests/test_verify.py`'s own PDK-absence convention)."""

    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(FULLCHIP_REPORT.read_text())

    def test_every_entropy_tap_delta_reconciles(self):
        for name, entry in self.report["entropy_tap"].items():
            with self.subTest(net=name):
                expected_r = (
                    entry["fullchip"]["resistance_ohm"]
                    - entry["ring_intra_region"]["resistance_ohm"]
                    - entry["combiner_sampler_intra_region"]["resistance_ohm"]
                )
                expected_c = (
                    entry["fullchip"]["capacitance_ff"]
                    - entry["ring_intra_region"]["capacitance_ff"]
                    - entry["combiner_sampler_intra_region"]["capacitance_ff"]
                )
                self.assertAlmostEqual(entry["delta"]["resistance_ohm"], max(expected_r, 0.0), places=4)
                self.assertAlmostEqual(entry["delta"]["capacitance_ff"], max(expected_c, 0.0), places=4)

    def test_every_driver_side_load_delta_reconciles(self):
        for name, entry in self.report["driver_side_load"].items():
            with self.subTest(net=name):
                expected_c = (
                    entry["fullchip"]["capacitance_ff"]
                    - entry["combiner_sampler_intra_region"]["capacitance_ff"]
                )
                self.assertAlmostEqual(entry["delta"]["capacitance_ff"], max(expected_c, 0.0), places=4)

    def test_deltas_are_non_negative(self):
        """Parasitics are only ever added by more wire -- a committed delta
        below zero would mean the report itself was written from an
        arithmetic that should have raised instead."""
        for name, entry in self.report["entropy_tap"].items():
            with self.subTest(net=name):
                self.assertGreaterEqual(entry["delta"]["resistance_ohm"], 0.0)
                self.assertGreaterEqual(entry["delta"]["capacitance_ff"], 0.0)
        for name, entry in self.report["driver_side_load"].items():
            with self.subTest(net=name):
                self.assertGreaterEqual(entry["delta"]["capacitance_ff"], 0.0)

    @unittest.skipUnless(
        FULLCHIP_NETLIST.is_file(),
        f"{FULLCHIP_NETLIST.relative_to(REPO_ROOT)} does not exist yet",
    )
    def test_composed_netlist_carries_the_reports_own_delta_values(self):
        """The JSON report and the SPICE artefact it fed must never
        silently drift apart: every `r`/`c` card `_pi_delta_lines` writes is
        held here to the report's own `delta` figures, byte-for-byte in the
        formatting `layout/pex/build.py` itself uses."""
        text = FULLCHIP_NETLIST.read_text()
        entropy = self.report["entropy_tap"]
        loads = self.report["driver_side_load"]

        for prefix, name in (("delta1", "ro1"), ("delta2", "ro2")):
            delta = entropy[name]["delta"]
            c_half = delta["capacitance_ff"] * 1e-15 / 2
            r_line = f"r{prefix} "
            found_r = [line for line in text.splitlines() if line.startswith(r_line)]
            self.assertEqual(len(found_r), 1, f"expected exactly one {r_line!r} card")
            self.assertIn(f"{delta['resistance_ohm']:.6f}", found_r[0])

            for suffix in ("a", "b"):
                c_line_prefix = f"c{prefix}{suffix} "
                found_c = [line for line in text.splitlines() if line.startswith(c_line_prefix)]
                self.assertEqual(len(found_c), 1, f"expected exactly one {c_line_prefix!r} card")
                self.assertIn(f"{c_half:.6e}", found_c[0])

        for name in ("raw_bit", "raw_valid", "ring_bit1", "ring_bit2"):
            c_f = loads[name]["delta"]["capacitance_ff"] * 1e-15
            load_prefix = f"cload_{name} "
            found = [line for line in text.splitlines() if line.startswith(load_prefix)]
            self.assertEqual(len(found), 1, f"expected exactly one {load_prefix!r} card")
            self.assertIn(f"{c_f:.6e}", found[0])

    def test_report_records_a_runtime_and_klt_version(self):
        """`--fullchip-extract`'s own cost (DR-0025's own budgeted-runtime
        requirement) must be a recorded fact, not merely a claim made
        elsewhere."""
        meta = self.report["extraction"]
        self.assertIn("runtime_s", meta)
        self.assertGreater(meta["runtime_s"], 0)
        self.assertIn("klt_version", meta)


if __name__ == "__main__":
    unittest.main()
