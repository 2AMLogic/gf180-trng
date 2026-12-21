#!/usr/bin/env python3
"""Unit tests for `layout/digital/gen_sdf.py`: the SDF filters (issues #373
and #1236) and the Tcl it hands OpenROAD (issue #1190).

`_tokenize`/`_parse`/`_serialize`/`filter_sdf` are pure string/list code and
need neither openroad nor the PDK, but until now only ran under
`check:digital-sdf`, which does. These tests use small inline synthetic SDF
fragments (not the committed `trng_top.sdf`) so they run on the PR-blocking
path (`npm run test:layout`). One class reads the committed artefact itself
(`CommittedSdfTests`): it is the only place that proves the SDF on disk, not
a fragment, has an unconditional entry on every arc Icarus would otherwise
leave without delay.

The generated Tcl gets the same treatment. Its visibility check -- every PDK
input must be readable inside the OpenROAD runtime before the first library
read, the check the nightly used to run as its own OpenROAD launch -- is
pinned by inspection, and then executed under `tclsh` with OpenROAD's
commands stubbed: with all three inputs visible the script reaches
`write_sdf`, and with one hidden from the Tcl process only (what a missing
bind-mount looks like) it names the path and exits 1 before any library
read. Without `tclsh` on PATH those executions skip, saying so.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

LAYOUT_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = LAYOUT_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
from sim.tests._tool_gate import requires_tools  # noqa: E402
from sim.tools.pathload import load_module_from_path  # noqa: E402

gen_sdf = load_module_from_path("layout_digital_gen_sdf", LAYOUT_DIR / "digital" / "gen_sdf.py")

LIB = gen_sdf.CELL_LIBRARY
XNOR = f"{LIB}__xnor2_1"
XNOR3 = f"{LIB}__xnor3_1"
MUX = f"{LIB}__mux2_1"
NAND = f"{LIB}__nand2_1"
COMMITTED_SDF = LAYOUT_DIR / "digital" / "trng_top.sdf"
COMMITTED_REPORT = LAYOUT_DIR / "digital" / "reports" / "sdf_export.json"

HEADER = '(SDFVERSION "3.0") (DESIGN "top") (TIMESCALE 1ns)'


def _cell(ctype: str, inst: str, *arcs: str) -> str:
    return (
        f'(CELL (CELLTYPE "{ctype}") (INSTANCE {inst}) '
        f"(DELAY (ABSOLUTE {' '.join(arcs)})))"
    )


def _iopath(frm: str, to: str) -> str:
    return f"(IOPATH {frm} {to} (0.1:0.2:0.3) (0.1:0.2:0.3))"


def _cond(expr: str, frm: str, to: str, rise: str, fall: str) -> str:
    """A COND-wrapped IOPATH; an empty `rise`/`fall` is an empty `()`."""
    return f"(COND {expr} (IOPATH {frm} {to} ({rise}) ({fall})))"


INTERCONNECT = (
    '(CELL (CELLTYPE "top") (INSTANCE) '
    "(DELAY (ABSOLUTE (INTERCONNECT a/Z b/A1 (0.000:0.000:0.000)))))"
)

TCLSH = shutil.which("tclsh")

#: The three inputs `_lib_paths` resolves, under a stand-in PDK root.
LIB_PATHS = {
    "tech_lef": Path(f"/pdk/libs.ref/{LIB}/techlef/{LIB}__nom.tlef"),
    "cell_lef": Path(f"/pdk/libs.ref/{LIB}/lef/{LIB}.lef"),
    "liberty": Path(f"/pdk/libs.ref/{LIB}/lib/{LIB}__ss_125C_3v00.lib"),
}

#: Stands in for OpenROAD's Tcl commands under `tclsh`. Library reads log
#: the filename they received and `write_sdf` writes to its last argument.
#: The last line runs the generated script.
OPENROAD_STUBS = """\
proc read_lef {path} {puts "STUB read_lef $path"}
proc read_liberty {path} {puts "STUB read_liberty $path"}
proc read_verilog {args} {puts "STUB read_verilog"}
proc link_design {args} {puts "STUB link_design"}
proc get_ports {args} {return $args}
proc create_clock {args} {puts "STUB create_clock"}
proc write_sdf {args} {
    set fh [open [lindex $args end] w]
    puts $fh "(DELAYFILE (SDFVERSION \\"3.0\\"))"
    close $fh
    puts "STUB write_sdf"
}
source [lindex $argv 0]
"""


class ParseRoundTripTests(unittest.TestCase):
    def test_tokenize_splits_parens_and_atoms(self):
        self.assertEqual(
            gen_sdf._tokenize('(A "q s" (B  c))'),
            ["(", "A", '"q', 's"', "(", "B", "c", ")", ")"],
        )

    def test_round_trip_nested_and_quoted(self):
        text = '(DELAYFILE (DESIGN "top") (CELL (INSTANCE u1/\\x) (DELAY (A (B (C 1))))))'
        tree = gen_sdf._parse(gen_sdf._tokenize(text))
        self.assertEqual(len(tree), 1)
        self.assertEqual(tree[0][0], "DELAYFILE")
        self.assertEqual(gen_sdf._serialize(tree[0]), text)

    def test_celltype_of(self):
        cell = gen_sdf._parse(gen_sdf._tokenize(_cell(NAND, "u1")))[0]
        self.assertEqual(gen_sdf._celltype_of(cell), NAND)
        self.assertIsNone(gen_sdf._celltype_of(["CELL", ["INSTANCE", "u1"]]))


class FilterSdfTests(unittest.TestCase):
    def setUp(self):
        self.assertIn((XNOR, "A1", "ZN"), gen_sdf._ICARUS_UNSUPPORTED_ARCS)
        self.assertNotIn((NAND, "A1", "ZN"), gen_sdf._ICARUS_UNSUPPORTED_ARCS)

    def _filter(self, *cells: str):
        raw = f"(DELAYFILE {HEADER} {' '.join(cells)})"
        return gen_sdf.filter_sdf(raw)

    def test_interconnect_block_dropped_and_flagged(self):
        out, stats = self._filter(INTERCONNECT, _cell(NAND, "u1", _iopath("A1", "ZN")))
        self.assertTrue(stats["dropped_interconnect_block"])
        self.assertNotIn("INTERCONNECT", out)
        self.assertIn("u1", out)

    def test_no_interconnect_block_not_flagged(self):
        _, stats = self._filter(_cell(NAND, "u1", _iopath("A1", "ZN")))
        self.assertFalse(stats["dropped_interconnect_block"])

    def test_unsupported_iopath_dropped_and_counted(self):
        out, stats = self._filter(
            _cell(XNOR, "u2", _iopath("A1", "ZN"), _iopath("A1", "Z2"))
        )
        self.assertEqual(stats["dropped_iopath_arcs"], 1)
        self.assertEqual(stats["dropped_empty_cells"], 0)
        self.assertNotIn("(IOPATH A1 ZN ", out)
        self.assertIn("(IOPATH A1 Z2 ", out)

    def test_cell_with_no_arcs_left_is_removed_and_counted(self):
        out, stats = self._filter(
            _cell(XNOR, "u2", _iopath("A1", "ZN"), _iopath("A2", "ZN")),
            _cell(NAND, "u1", _iopath("A1", "ZN")),
        )
        self.assertEqual(stats["dropped_iopath_arcs"], 2)
        self.assertEqual(stats["dropped_empty_cells"], 1)
        self.assertNotIn("u2", out)
        self.assertIn("u1", out)

    def test_unrelated_cells_and_header_survive_unchanged(self):
        cell = _cell(NAND, "u1", _iopath("A1", "ZN"), _iopath("A2", "ZN"))
        out, stats = self._filter(cell)
        self.assertEqual(out, f"(DELAYFILE {HEADER} {cell})\n")
        self.assertEqual(
            stats,
            {
                "dropped_interconnect_block": False,
                "dropped_iopath_arcs": 0,
                "dropped_empty_cells": 0,
                "dropped_iopath_arcs_replaced_by_fallback": 0,
                "cond_only_iopaths_made_unconditional": 0,
                "cond_only_iopath_arcs": {},
            },
        )


class CondOnlyFallbackTests(unittest.TestCase):
    """Filter item 3 (#1236): an arc whose delay-bearing entries are all
    COND-wrapped -- so Icarus applies none of them -- gets one unconditional
    `IOPATH`, the per-component maximum of those entries, inserted ahead of
    the pair's first COND entry."""

    def setUp(self):
        self.assertIn((XNOR3, "A1", "ZN"), gen_sdf._ICARUS_UNSUPPORTED_ARCS)
        self.assertIn((XNOR, "A1", "ZN"), gen_sdf._ICARUS_UNSUPPORTED_ARCS)
        self.assertIn((MUX, "S", "Z"), gen_sdf._ICARUS_UNSUPPORTED_ARCS)
        self.assertNotIn((NAND, "A1", "ZN"), gen_sdf._ICARUS_UNSUPPORTED_ARCS)

    def _filter(self, *cells: str):
        return gen_sdf.filter_sdf(f"(DELAYFILE {HEADER} {' '.join(cells)})")

    def test_a_cond_only_arc_gets_the_component_wise_maximum_of_its_cond_entries(self):
        entries = (
            _cond("A2===1'b0", "A1", "ZN", "0.100:0.200:0.300", "0.300:0.200:0.100"),
            _cond("A2===1'b1", "A1", "ZN", "0.200:0.200:0.200", "0.100:0.400:0.100"),
            _cond("A2===1'bx", "A1", "ZN", "0.050:0.500:0.250", "0.000:0.000:0.000"),
        )
        envelope = "(IOPATH A1 ZN (0.200:0.500:0.300) (0.300:0.400:0.100))"
        out, stats = self._filter(_cell(NAND, "u1", *entries))
        self.assertEqual(
            out, f"(DELAYFILE {HEADER} {_cell(NAND, 'u1', envelope, *entries)})\n"
        )
        self.assertEqual(stats["cond_only_iopaths_made_unconditional"], 1)
        self.assertEqual(stats["cond_only_iopath_arcs"], {NAND: {"A1->ZN": 1}})
        self.assertEqual(stats["dropped_iopath_arcs"], 0)
        self.assertEqual(stats["dropped_empty_cells"], 0)

    def test_each_instance_is_enveloped_from_its_own_entries(self):
        out, stats = self._filter(
            _cell(
                NAND, "u1",
                _cond("B===1'b0", "A", "Z", "0.1:0.1:0.1", "0.2:0.2:0.2"),
                _cond("B===1'b1", "A", "Z", "0.3:0.3:0.3", "0.1:0.1:0.1"),
            ),
            _cell(
                NAND, "u2",
                _cond("B===1'b0", "A", "Z", "0.5:0.5:0.5", "0.6:0.6:0.6"),
                _cond("B===1'b1", "A", "Z", "0.4:0.4:0.4", "0.9:0.9:0.9"),
            ),
        )
        self.assertIn(
            "(INSTANCE u1) (DELAY (ABSOLUTE (IOPATH A Z (0.3:0.3:0.3) (0.2:0.2:0.2))",
            out,
        )
        self.assertIn(
            "(INSTANCE u2) (DELAY (ABSOLUTE (IOPATH A Z (0.5:0.5:0.5) (0.9:0.9:0.9))",
            out,
        )
        self.assertEqual(stats["cond_only_iopaths_made_unconditional"], 2)
        self.assertEqual(stats["cond_only_iopath_arcs"], {NAND: {"A->Z": 2}})

    def test_the_maximum_is_taken_per_transition_not_per_entry(self):
        out, _ = self._filter(
            _cell(
                NAND, "u1",
                _cond("B===1'b0", "A", "Z", "0.9:0.9:0.9", "0.1:0.1:0.1"),
                _cond("B===1'b1", "A", "Z", "0.2:0.2:0.2", "0.8:0.8:0.8"),
            )
        )
        self.assertIn("(IOPATH A Z (0.9:0.9:0.9) (0.8:0.8:0.8))", out)

    def test_an_existing_unconditional_iopath_suppresses_the_fallback(self):
        cell = _cell(
            NAND, "u1",
            _iopath("A1", "ZN"),
            _cond("A2===1'b0", "A1", "ZN", "0.5:0.5:0.5", "0.5:0.5:0.5"),
        )
        out, stats = self._filter(cell)
        self.assertEqual(out, f"(DELAYFILE {HEADER} {cell})\n")
        self.assertEqual(stats["cond_only_iopaths_made_unconditional"], 0)
        self.assertEqual(stats["cond_only_iopath_arcs"], {})

    def test_an_unconditional_iopath_without_delay_operands_does_not_count(self):
        out, stats = self._filter(
            _cell(
                NAND, "u1",
                "(IOPATH A1 ZN () ())",
                _cond("A2===1'b0", "A1", "ZN", "0.3:0.3:0.3", "0.4:0.4:0.4"),
            )
        )
        self.assertIn("(IOPATH A1 ZN (0.3:0.3:0.3) (0.4:0.4:0.4))", out)
        self.assertEqual(stats["cond_only_iopaths_made_unconditional"], 1)

    def test_an_empty_component_takes_the_maximum_of_the_states_that_have_one(self):
        out, stats = self._filter(
            _cell(
                NAND, "u1",
                _cond("B===1'b0", "A", "Z", "", "0.400:0.400:0.400"),
                _cond("B===1'b1", "A", "Z", "0.200:0.200:0.200", ""),
            )
        )
        self.assertIn("(IOPATH A Z (0.200:0.200:0.200) (0.400:0.400:0.400))", out)
        self.assertEqual(stats["cond_only_iopaths_made_unconditional"], 1)

    def test_a_component_empty_in_every_state_stays_empty(self):
        out, _ = self._filter(
            _cell(
                NAND, "u1",
                _cond("B===1'b0", "A", "Z", "", "0.400:0.400:0.400"),
                _cond("B===1'b1", "A", "Z", "", ""),
            )
        )
        self.assertIn("(IOPATH A Z () (0.400:0.400:0.400))", out)

    def test_a_condelse_entry_counts_toward_the_envelope(self):
        out, stats = self._filter(
            _cell(
                NAND, "u1",
                "(COND B===1'b0 (IOPATH A Z (0.1:0.1:0.1) (0.1:0.1:0.1)))",
                "(CONDELSE (IOPATH A Z (0.7:0.7:0.7) (0.2:0.2:0.2)))",
            )
        )
        self.assertIn("(IOPATH A Z (0.7:0.7:0.7) (0.2:0.2:0.2))", out)
        self.assertEqual(stats["cond_only_iopaths_made_unconditional"], 1)

    def test_a_cond_only_arc_in_the_exclusion_set_still_gets_the_fallback(self):
        out, stats = self._filter(
            _cell(
                XNOR3, "u3",
                _cond("A2===1'b1 && A3===1'b0", "A1", "ZN",
                      "1.359:1.359:1.359", "1.660:1.660:1.660"),
                _cond("A2===1'b0 && A3===1'b1", "A1", "ZN",
                      "2.819:2.819:2.819", "2.523:2.523:2.523"),
            )
        )
        self.assertIn("(IOPATH A1 ZN (2.819:2.819:2.819) (2.523:2.523:2.523))", out)
        self.assertEqual(stats["dropped_iopath_arcs"], 0)
        self.assertEqual(stats["dropped_empty_cells"], 0)
        self.assertEqual(stats["cond_only_iopaths_made_unconditional"], 1)
        self.assertEqual(stats["cond_only_iopath_arcs"], {XNOR3: {"A1->ZN": 1}})

    def test_the_exclusion_drops_the_unconditional_entries_and_the_envelope_replaces_them(self):
        out, stats = self._filter(
            _cell(
                XNOR3, "u3",
                _iopath("A1", "ZN"), _iopath("A1", "ZN"),
                _cond("A2===1'b1", "A1", "ZN", "1.359:1.359:1.359", "1.660:1.660:1.660"),
                _cond("A2===1'b0", "A1", "ZN", "2.819:2.819:2.819", "2.523:2.523:2.523"),
            )
        )
        self.assertEqual(stats["dropped_iopath_arcs"], 2)
        self.assertEqual(stats["dropped_iopath_arcs_replaced_by_fallback"], 2)
        cell = gen_sdf._parse(gen_sdf._tokenize(out))[0][-1]
        absolute = next(c for c in cell if isinstance(c, list) and c[0] == "DELAY")[1]
        self.assertEqual(
            [entry for entry in absolute[1:] if entry[0] == "IOPATH"],
            [["IOPATH", "A1", "ZN", ["2.819:2.819:2.819"], ["2.523:2.523:2.523"]]],
        )
        self.assertEqual(stats["cond_only_iopaths_made_unconditional"], 1)

    def test_an_unsupported_arc_with_no_cond_entry_stays_excluded(self):
        out, stats = self._filter(
            _cell(XNOR, "u2", _iopath("A1", "ZN"), _iopath("A2", "ZN")),
            _cell(NAND, "u1", _iopath("A1", "ZN")),
        )
        self.assertEqual(stats["dropped_iopath_arcs"], 2)
        self.assertEqual(stats["dropped_iopath_arcs_replaced_by_fallback"], 0)
        self.assertEqual(stats["dropped_empty_cells"], 1)
        self.assertEqual(stats["cond_only_iopaths_made_unconditional"], 0)
        self.assertEqual(stats["cond_only_iopath_arcs"], {})
        self.assertNotIn("u2", out)

    def test_an_unsupported_select_stays_excluded_beside_its_supported_data_paths(self):
        out, stats = self._filter(
            _cell(
                MUX, "u4",
                _iopath("I0", "Z"), _iopath("S", "Z"),
                _cond("I1===1'b1", "I0", "Z", "0.8:0.8:0.8", "1.2:1.2:1.2"),
            )
        )
        self.assertEqual(stats["dropped_iopath_arcs"], 1)
        self.assertIn("(IOPATH I0 Z ", out)
        self.assertNotIn("(IOPATH S Z ", out)
        self.assertEqual(stats["cond_only_iopaths_made_unconditional"], 0)

    def test_incompatible_delay_shapes_are_refused(self):
        two_triplets = "(IOPATH A Z (0.1:0.1:0.1) (0.2:0.2:0.2))"
        for other in (
            "(IOPATH A Z (0.1:0.1:0.1))",
            "(IOPATH A Z (0.1) (0.2))",
            "(IOPATH A Z (0.1 0.2) (0.3))",
        ):
            with self.subTest(other=other), self.assertRaises(gen_sdf.SdfError):
                self._filter(
                    _cell(
                        NAND, "u1",
                        f"(COND B===1'b0 {two_triplets})",
                        f"(COND B===1'b1 {other})",
                    )
                )

    def test_partial_triplet_cannot_be_discarded_from_a_cond_only_envelope(self):
        cell = _cell(
            XNOR3, "u1",
            _cond("A2===1'b0", "A1", "ZN", "1:1:1", "1:1:1"),
            "(CONDELSE (IOPATH A1 ZN (:9:10) (:9:10)))",
        )
        with self.assertRaisesRegex(gen_sdf.SdfError, "unsupported delay value"):
            self._filter(cell)

    def test_filtering_an_already_filtered_file_changes_nothing(self):
        once, stats = self._filter(
            _cell(
                XNOR3, "u3",
                _cond("A2===1'b1", "A1", "ZN", "1.359:1.359:1.359", "1.660:1.660:1.660"),
                _cond("A2===1'b0", "A1", "ZN", "2.819:2.819:2.819", "2.523:2.523:2.523"),
            ),
            _cell(XNOR, "u2", _iopath("A1", "ZN")),
        )
        twice, stats_again = gen_sdf.filter_sdf(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            stats_again["cond_only_iopaths_made_unconditional"],
            stats["cond_only_iopaths_made_unconditional"],
        )
        self.assertEqual(stats_again["cond_only_iopath_arcs"], stats["cond_only_iopath_arcs"])

    def test_the_recorded_policy_names_the_corner(self):
        policy = gen_sdf._COND_ONLY_FALLBACK_POLICY.format(corner=gen_sdf.CORNER)
        self.assertIn(gen_sdf.CORNER, policy)
        self.assertNotIn("{corner}", policy)


def _cond_only_pairs(text: str) -> dict[str, set[tuple[str, str]]]:
    """`{instance: {(from, to), ...}}` for every arc in `text` whose
    delay-bearing IOPATHs are all COND-wrapped -- written out here rather
    than borrowed from `gen_sdf`, so the committed file is judged by the
    same rule `klt functional-verification` applies, not by the code that
    produced it."""
    def bears_delay(iopath: list) -> bool:
        return any(isinstance(value, list) and value for value in iopath[3:])

    gaps: dict[str, set[tuple[str, str]]] = {}
    delayfile = gen_sdf._parse(gen_sdf._tokenize(text))[0]
    for cell in delayfile[1:]:
        if not (isinstance(cell, list) and cell[0] == "CELL"):
            continue
        instance = next(c[1] for c in cell if isinstance(c, list) and c[0] == "INSTANCE")
        unconditional: set[tuple[str, str]] = set()
        conditional: set[tuple[str, str]] = set()
        for delay in (c for c in cell if isinstance(c, list) and c[0] == "DELAY"):
            for absolute in (c for c in delay[1:] if isinstance(c, list) and c[0] == "ABSOLUTE"):
                for entry in absolute[1:]:
                    if not isinstance(entry, list):
                        continue
                    if entry[0] == "IOPATH" and bears_delay(entry):
                        unconditional.add((entry[1], entry[2]))
                    elif (
                        entry[0] in ("COND", "CONDELSE")
                        and isinstance(entry[-1], list)
                        and entry[-1][0] == "IOPATH"
                        and bears_delay(entry[-1])
                    ):
                        conditional.add((entry[-1][1], entry[-1][2]))
        if conditional - unconditional:
            gaps[instance] = conditional - unconditional
    return gaps


class CommittedSdfTests(unittest.TestCase):
    """The committed `trng_top.sdf` and `reports/sdf_export.json`, as files:
    no arc is left COND-only (what `klt` 0.10.9 refuses to annotate), both
    recorded hashes describe the committed bytes, and the report names every
    arc the fallback made unconditional. A generator change without a
    regeneration fails here, on the PR-blocking path, rather than at the
    tagged-`klt` run."""

    @classmethod
    def setUpClass(cls):
        cls.text = COMMITTED_SDF.read_text()
        cls.report = json.loads(COMMITTED_REPORT.read_text())

    def test_no_arc_is_left_cond_only(self):
        self.assertEqual(_cond_only_pairs(self.text), {})

    def test_checker_reports_a_cond_only_partial_triplet(self):
        cell = _cell(XNOR3, "u1", "(CONDELSE (IOPATH A1 ZN (:9:10) (:9:10)))")
        self.assertEqual(_cond_only_pairs(f"(DELAYFILE {cell})"), {"u1": {("A1", "ZN")}})

    def test_both_recorded_hashes_describe_the_committed_file(self):
        self.assertEqual(
            self.report["sdf_sha256"], hashlib.sha256(self.text.encode()).hexdigest()
        )
        normalized = gen_sdf._normalize_for_diff(self.text)
        self.assertEqual(
            self.report["sdf_content_sha256"],
            hashlib.sha256(normalized.encode()).hexdigest(),
        )

    def test_the_report_counts_and_names_every_arc_made_unconditional(self):
        coverage = self.report["coverage"]
        arcs = coverage["cond_only_iopath_fallback_arcs"]
        self.assertGreater(coverage["cond_only_iopaths_made_unconditional"], 0)
        self.assertEqual(
            coverage["cond_only_iopaths_made_unconditional"],
            sum(n for cell_arcs in arcs.values() for n in cell_arcs.values()),
        )
        self.assertIn(gen_sdf.CORNER, coverage["cond_only_iopath_fallback_policy"])
        replaced = coverage["icarus_unsupported_arcs_replaced_by_cond_only_fallback"]
        self.assertGreaterEqual(replaced, 0)
        self.assertLessEqual(replaced, coverage["icarus_unsupported_arcs_excluded"])

        # Every arc the report names carries one unconditional entry, in
        # exactly as many instances as the report counts.
        delayfile = gen_sdf._parse(gen_sdf._tokenize(self.text))[0]
        seen: dict[str, dict[str, int]] = {}
        for cell in delayfile[1:]:
            if not (isinstance(cell, list) and cell[0] == "CELL"):
                continue
            ctype = gen_sdf._celltype_of(cell)
            if ctype not in arcs:
                continue
            plain = {
                (entry[1], entry[2])
                for delay in cell
                if isinstance(delay, list) and delay[0] == "DELAY"
                for absolute in delay[1:]
                if isinstance(absolute, list) and absolute[0] == "ABSOLUTE"
                for entry in absolute[1:]
                if isinstance(entry, list) and entry[0] == "IOPATH"
                and gen_sdf._carries_delay(entry)
            }
            for frm, to in plain:
                key = f"{frm}->{to}"
                if key in arcs[ctype]:
                    seen.setdefault(ctype, {})
                    seen[ctype][key] = seen[ctype].get(key, 0) + 1
        self.assertEqual(seen, arcs)


#: One `xnor3_1`, the three inputs rising 10 ns apart, so each output
#: transition is attributable to exactly one arc. With the cell starting at
#: `A1=A2=A3=0`, `ZN = ~(A1^A2^A3)` falls, rises and falls again.
_PROBE_TOP = """\
`timescale 1ns/1ps
module top;
  reg A1, A2, A3;
  wire ZN;
  gf180mcu_fd_sc_mcu9t5v0__xnor3_1 u(.A1(A1), .A2(A2), .A3(A3), .ZN(ZN));
  always @(ZN) if ($time >= 10) $display("ZN=%b t=%0.3f", ZN, $realtime);
  initial begin
    A1 = 0; A2 = 0; A3 = 0;
    #10 A1 = 1;
    #10 A2 = 1;
    #10 A3 = 1;
    #20 $finish;
  end
  initial if (!$test$plusargs("nosdf")) $sdf_annotate("probe.sdf");
endmodule
"""

#: Three state-dependent entries per input -- the shape `write_sdf` gives
#: this cell -- whose per-component maxima are A1 (3, 4), A2 (5, 5), A3 (3, 3).
_PROBE_CONDS = (
    _cond("A2===1'b0 && A3===1'b0", "A1", "ZN", "3:3:3", "4:4:4"),
    _cond("A2===1'b1 && A3===1'b1", "A1", "ZN", "2:2:2", "1:1:1"),
    _cond("A1===1'b0 && A3===1'b0", "A2", "ZN", "5:5:5", "5:5:5"),
    _cond("A1===1'b1 && A3===1'b1", "A2", "ZN", "1:1:1", "1:1:1"),
    _cond("A1===1'b0 && A2===1'b0", "A3", "ZN", "3:3:3", "3:3:3"),
    _cond("A1===1'b1 && A2===1'b1", "A3", "ZN", "2:2:2", "2:2:2"),
)

#: Without an applicable annotation every arc of the library's own
#: `specify` block carries `(1.0,1.0)`: the three transitions land at
#: 11, 21 and 31 ns, which is neither the envelope nor zero delay.
_PROBE_LIBRARY_DEFAULT = [("0", 11.0), ("1", 21.0), ("0", 31.0)]
#: Under the envelope: 10 + fall(A1), 20 + rise(A2), 30 + fall(A3).
_PROBE_ANNOTATED = [("0", 14.0), ("1", 25.0), ("0", 33.0)]

_PROBE_REASON = (
    "iverilog/vvp or the gf180mcu Verilog models are not available: the "
    "unconditional IOPATH of the COND-only fallback was not simulated"
)


def _library_verilog() -> list[Path] | None:
    """The cell library's timing Verilog models and their UDP primitives,
    or `None` without the PDK."""
    pdk = gen_sdf.resolve_pdk()
    if pdk is None:
        return None
    verilog = pdk.path / "libs.ref" / LIB / "verilog"
    paths = [verilog / f"{LIB}.v", verilog / "primitives.v"]
    return paths if all(path.is_file() for path in paths) else None


@requires_tools("iverilog", "vvp", reason=_PROBE_REASON)
class EnvelopeAnnotationTests(unittest.TestCase):
    """The premise of filter item 3, measured on the simulator it rests on
    rather than argued: with the library's own `xnor3_1` timing model, Icarus
    Verilog applies the unconditional `IOPATH` the filter writes to the cell's
    state-dependent `specify` paths, and applies none of the `COND` entries it
    replaces (those leave the arc at the library default, silently). The
    committed SDF is never read: one cell, one instance, three transitions."""

    @classmethod
    def setUpClass(cls):
        cls.library = _library_verilog()

    def setUp(self):
        if self.library is None:
            self.skipTest(_PROBE_REASON)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "top.v").write_text(_PROBE_TOP)
        done = subprocess.run(
            [
                "iverilog", "-g2012", "-gspecify", "-ginterconnect", "-Ttyp",
                "-o", "probe.vvp", "top.v", *(str(path) for path in self.library),
            ],
            cwd=self.root, capture_output=True, text=True, timeout=300,
        )
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])

    def _transitions(self, sdf_text: str | None = None) -> list[tuple[str, float]]:
        """`[(ZN, time ns)]` for one `vvp` run, under `sdf_text` or none."""
        if sdf_text is not None:
            (self.root / "probe.sdf").write_text(sdf_text)
        done = subprocess.run(
            ["vvp", "probe.vvp", *(["+nosdf"] if sdf_text is None else [])],
            cwd=self.root, capture_output=True, text=True, timeout=300,
        )
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        self.assertNotIn("SDF ERROR", done.stdout + done.stderr)
        return [
            (level, float(when))
            for level, when in re.findall(r"^ZN=(\d) t=([\d.]+)$", done.stdout, re.M)
        ]

    def test_the_unconditional_entry_is_applied_to_xnor3_1(self):
        sdf_text, stats = gen_sdf.filter_sdf(f"(DELAYFILE {HEADER} {_cell(XNOR3, 'u', *_PROBE_CONDS)})")
        self.assertEqual(stats["cond_only_iopaths_made_unconditional"], 3)
        self.assertEqual(self._transitions(sdf_text), _PROBE_ANNOTATED)

    def test_the_cond_entries_it_replaces_apply_nothing(self):
        cond_only = f"(DELAYFILE {HEADER} {_cell(XNOR3, 'u', *_PROBE_CONDS)})\n"
        for label, sdf_text in (("COND-only SDF", cond_only), ("no SDF", None)):
            with self.subTest(label=label):
                self.assertEqual(self._transitions(sdf_text), _PROBE_LIBRARY_DEFAULT)


class MalformedInputTests(unittest.TestCase):
    def test_non_delayfile_raises_sdf_error(self):
        with self.assertRaises(gen_sdf.SdfError):
            gen_sdf.filter_sdf("(NOTSDF (CELL))")

    def test_multiple_top_level_nodes_raise_sdf_error(self):
        with self.assertRaises(gen_sdf.SdfError):
            gen_sdf.filter_sdf("(DELAYFILE) (DELAYFILE)")

    def test_empty_input_raises_sdf_error(self):
        for text in ("", "()"):
            with self.subTest(text=text), self.assertRaises(gen_sdf.SdfError):
                gen_sdf.filter_sdf(text)

    def test_truncated_input_raises_sdf_error(self):
        for text in ("(DELAYFILE (CELL", "(DELAYFILE", "(DELAYFILE (CELL)"):
            with self.subTest(text=text), self.assertRaises(gen_sdf.SdfError):
                gen_sdf.filter_sdf(text)

    def test_stray_tokens_raise_sdf_error(self):
        for text in ("(DELAYFILE) )", "junk (DELAYFILE)"):
            with self.subTest(text=text), self.assertRaises(gen_sdf.SdfError):
                gen_sdf.filter_sdf(text)


class WriteTclTests(unittest.TestCase):
    """By inspection: the generated Tcl guards every PDK input before the
    first library read (#1190), then runs the SDF export commands in order."""

    netlist_path = Path("/design/trng_top.v")
    raw_sdf_path = Path("/output/raw.sdf")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        tcl_path = Path(tmp.name) / "write_sdf.tcl"
        with mock.patch.object(gen_sdf, "NETLIST_PATH", self.netlist_path):
            gen_sdf._write_tcl(
                tcl_path,
                liberty=LIB_PATHS["liberty"],
                tech_lef=LIB_PATHS["tech_lef"],
                cell_lef=LIB_PATHS["cell_lef"],
                raw_sdf_path=self.raw_sdf_path,
            )
        self.lines = tcl_path.read_text().splitlines()

    def _index(self, prefix: str) -> int:
        return next(i for i, line in enumerate(self.lines) if line.startswith(prefix))

    def test_every_library_path_is_checked_before_the_first_library_read(self):
        head = "\n".join(self.lines[:self._index("read_lef ")])
        self.assertIn("file isfile", head)
        for path in LIB_PATHS.values():
            self.assertIn(str(path), head)

    def test_a_failed_check_names_the_path_and_exits_nonzero(self):
        head = "\n".join(self.lines[:self._index("read_lef ")])
        self.assertIn('puts "FAIL: not visible to openroad (${_role}): ${_path}"', head)
        self.assertIn("exit 1", head)

    def test_the_flow_after_the_checks_runs_in_order(self):
        flow = [line for line in self.lines if line.startswith((
            "read_", "link_", "create_", "write_",
        ))]
        self.assertEqual(flow, [
            f'read_lef "{LIB_PATHS["tech_lef"]}"',
            f'read_lef "{LIB_PATHS["cell_lef"]}"',
            f'read_liberty "{LIB_PATHS["liberty"]}"',
            f'read_verilog "{self.netlist_path}"',
            f"link_design {gen_sdf.HDL_TOPLEVEL}",
            f"create_clock -name {gen_sdf.CLOCK_PORT} -period "
            f"{gen_sdf.CLOCK_PERIOD_NS} [get_ports {gen_sdf.CLOCK_PORT}]",
            f'write_sdf -divider . -include_typ "{self.raw_sdf_path}"',
        ])


class OpenstaLaunchTests(unittest.TestCase):
    """The host-side path check stays first (#1190): a PDK input missing on
    the host is reported without launching `openroad` at all."""

    def test_an_input_missing_on_the_host_is_reported_before_openroad_runs(self):
        with tempfile.TemporaryDirectory() as tmp, \
             mock.patch.object(
                 gen_sdf, "resolve_pdk",
                 mock.Mock(return_value=types.SimpleNamespace(path=Path(tmp))),
             ), \
             mock.patch.object(subprocess, "run") as run:
            work_dir = Path(tmp) / "work"
            work_dir.mkdir()
            with self.assertRaises(gen_sdf.SdfError) as caught:
                gen_sdf._run_opensta(work_dir)
        run.assert_not_called()
        expected = Path(tmp) / "libs.ref" / LIB / "techlef" / f"{LIB}__nom.tlef"
        self.assertIn(f"resolved PDK is missing its tech_lef: {expected}", str(caught.exception))


@unittest.skipUnless(TCLSH, "tclsh not on PATH: the generated Tcl was not executed")
class VisibilityCheckTclTests(unittest.TestCase):
    """The generated Tcl under `tclsh`, with OpenROAD's commands stubbed by
    `OPENROAD_STUBS`, which `source`s it as `$argv` 0.

    `self.hidden` names inputs the launch stand-in deletes on the way in:
    on the host they existed when `_run_opensta` checked them, and from the
    Tcl's view they are gone -- what a missing bind-mount looks like.
    """

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.resolve_pdk = mock.Mock()
        netlist = self.root / "netlist.v"
        netlist.write_text(f"module {gen_sdf.HDL_TOPLEVEL}(); endmodule\n")
        self.work_dir = self.root / "work"
        self.work_dir.mkdir()
        self.stubs = self.root / "openroad_stubs.tcl"
        self.stubs.write_text(OPENROAD_STUBS)
        self.hidden = []
        self.transcript = ""
        self._real_run = subprocess.run
        for target, value in (
            ("resolve_pdk", self.resolve_pdk),
            ("NETLIST_PATH", netlist),
            ("WORK_DIR", self.work_dir / "gen-sdf"),
        ):
            patcher = mock.patch.object(gen_sdf, target, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = mock.patch.object(subprocess, "run", self._run_as_tclsh)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _create_pdk(self, directory):
        pdk = types.SimpleNamespace(path=self.root / directory)
        self.resolve_pdk.return_value = pdk
        paths = gen_sdf._lib_paths(pdk)
        for path in paths.values():
            path.parent.mkdir(parents=True)
            path.write_text("# stub\n")
        return paths

    def _run_as_tclsh(self, cmd, **kwargs):
        if cmd[0] != "openroad":
            return self._real_run(cmd, **kwargs)
        for path in self.hidden:
            path.unlink()
        done = self._real_run([TCLSH, str(self.stubs), cmd[-1]], **kwargs)
        self.transcript = done.stdout + done.stderr
        return done

    def test_all_three_visible_reaches_the_sdf_write(self):
        for directory in ("pdk", "pdk{A", "pdk}B", r'pdk [with] $special "\name'):
            with self.subTest(directory=directory):
                paths = self._create_pdk(directory)
                raw_sdf_path = gen_sdf._run_opensta(self.work_dir)
                self.assertEqual(
                    raw_sdf_path.read_text(), '(DELAYFILE (SDFVERSION "3.0"))\n',
                )
                self.assertEqual(self.transcript.splitlines()[:3], [
                    f"STUB read_lef {paths['tech_lef']}",
                    f"STUB read_lef {paths['cell_lef']}",
                    f"STUB read_liberty {paths['liberty']}",
                ])
                self.assertIn("STUB write_sdf", self.transcript)

    def test_a_hidden_tech_lef_stops_the_run_before_any_library_read(self):
        for directory in ("pdk", "pdk{A", "pdk}B"):
            with self.subTest(directory=directory):
                tech_lef = self._create_pdk(directory)["tech_lef"]
                self.hidden = [tech_lef]
                with self.assertRaises(gen_sdf.SdfError) as caught:
                    gen_sdf._run_opensta(self.work_dir)
                self.assertIn("openroad exited 1", str(caught.exception))
                self.assertIn(
                    f"FAIL: not visible to openroad (tech_lef): {tech_lef}",
                    self.transcript.splitlines(),
                )
                self.assertNotIn("STUB read_", self.transcript)
                self.assertFalse((self.work_dir / "raw.sdf").exists())

    def test_check_reports_an_environment_failure_naming_the_hidden_path(self):
        liberty = self._create_pdk("pdk}B")["liberty"]
        self.hidden = [liberty]
        stderr = io.StringIO()
        with mock.patch.object(gen_sdf, "_check_environment", return_value=[]), \
             contextlib.redirect_stderr(stderr):
            status = gen_sdf.check()
        self.assertEqual(status, gen_sdf.EXIT_ENVIRONMENT)
        self.assertIn(
            f"FAIL: not visible to openroad (liberty): {liberty}",
            stderr.getvalue(),
        )


if __name__ == "__main__":
    unittest.main()
