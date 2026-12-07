#!/usr/bin/env python3
"""Unit tests for `layout/digital/gen_sdf.py`: the SDF filter (issue #373)
and the Tcl it hands OpenROAD (issue #1190).

`_tokenize`/`_parse`/`_serialize`/`filter_sdf` are pure string/list code and
need neither openroad nor the PDK, but until now only ran under
`check:digital-sdf`, which does. These tests use small inline synthetic SDF
fragments (not the committed `trng_top.sdf`) so they run on the PR-blocking
path (`npm run test:layout`).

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
import io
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
from sim.tools.pathload import load_module_from_path  # noqa: E402

gen_sdf = load_module_from_path("layout_digital_gen_sdf", LAYOUT_DIR / "digital" / "gen_sdf.py")

LIB = gen_sdf.CELL_LIBRARY
XNOR = f"{LIB}__xnor2_1"
NAND = f"{LIB}__nand2_1"

HEADER = '(SDFVERSION "3.0") (DESIGN "top") (TIMESCALE 1ns)'


def _cell(ctype: str, inst: str, *arcs: str) -> str:
    return (
        f'(CELL (CELLTYPE "{ctype}") (INSTANCE {inst}) '
        f"(DELAY (ABSOLUTE {' '.join(arcs)})))"
    )


def _iopath(frm: str, to: str) -> str:
    return f"(IOPATH {frm} {to} (0.1:0.2:0.3) (0.1:0.2:0.3))"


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
            },
        )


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
