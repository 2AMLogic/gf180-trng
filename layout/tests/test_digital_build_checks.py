#!/usr/bin/env python3
"""Unit tests for the pure DEF/GDS/netlist checks in `layout/digital/build.py`.

`test_digital_reports.py` covers only the two `*_committed_view` functions.
The checks here decide whether the place-and-route output is trustworthy, so
each gets the two-halves contract `test_verify.py` and
`test_floorplan_netlist.py` use: the real check accepts good input and
rejects deliberately broken input. A check that silently passed everything
(say a regex that stopped matching after a DEF format change) would
otherwise go unnoticed until someone read the committed reports by hand.

No openroad, `klt` or PDK: the DEF text is synthetic, the GDS is written
with the repo's own `layout/testcells/gdsii.py` writer, and the one `klt
stats` call inside `_gds_extent_um` is replaced by a stand-in that reports
the bounding box of the rectangles that were written.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

LAYOUT_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = LAYOUT_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
from sim.tools.pathload import load_module_from_path  # noqa: E402

build = load_module_from_path("layout_digital_build_checks", LAYOUT_DIR / "digital" / "build.py")
gdsii = load_module_from_path("layout_gdsii_build_checks", LAYOUT_DIR / "testcells" / "gdsii.py")

REPORTS_DIR = LAYOUT_DIR / "digital" / "reports"

LIB = build.CELL_LIBRARY
TAP = f"{LIB}__filltie"
INV = f"{LIB}__inv_1"
NAND = f"{LIB}__nand2_1"


def make_def(
    *,
    die=(0, 0, 200000, 100000),
    dbu=2000,
    components=(("u1", INV), ("u2", NAND), ("tap1", TAP)),
    components_count=None,
    special_nets=("vddd", "vss"),
) -> str:
    """A minimal DEF; `special_nets=None` omits the section, and
    `components=None` omits `COMPONENTS`."""
    lines = [
        "VERSION 5.8 ;",
        "DESIGN trng_top ;",
        f"UNITS DISTANCE MICRONS {dbu} ;",
        "DIEAREA ( {} {} ) ( {} {} ) ;".format(*die),
        "",
    ]
    if components is not None:
        n = len(components) if components_count is None else components_count
        lines.append(f"COMPONENTS {n} ;")
        lines += [f"    - {name} {master} + PLACED ( 0 0 ) N ;" for name, master in components]
        lines += ["END COMPONENTS", ""]
    # A plain NETS section opens its entries the same way SPECIALNETS does;
    # it must never be mistaken for one.
    lines += ["NETS 1 ;", "    - clk ( PIN clk ) ;", "END NETS", ""]
    if special_nets is not None:
        lines.append(f"SPECIALNETS {len(special_nets)} ;")
        lines += [f"    - {net} ( * {net} ) + USE POWER ;" for net in special_nets]
        lines += ["END SPECIALNETS", ""]
    lines.append("END DESIGN")
    return "\n" + "\n".join(lines) + "\n"


class DefFixtureMixin:
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def write_def(self, text: str, name: str = "t.def") -> Path:
        path = self.tmp / name
        path.write_text(text)
        return path


class DefSectionTests(unittest.TestCase):
    def test_returns_body_of_named_section(self):
        body = build._def_section(make_def(), "SPECIALNETS")
        self.assertIn("vddd", body)
        self.assertNotIn("clk", body)

    def test_missing_section_is_none(self):
        self.assertIsNone(build._def_section(make_def(special_nets=None), "SPECIALNETS"))

    def test_unterminated_section_is_none(self):
        text = make_def().replace("END SPECIALNETS", "")
        self.assertIsNone(build._def_section(text, "SPECIALNETS"))


class SpecialNetNamesTests(unittest.TestCase):
    def test_names_sorted_and_deduplicated(self):
        text = make_def(special_nets=("vss", "vddd", "vss"))
        self.assertEqual(build._specialnet_names(text), ["vddd", "vss"])

    def test_plain_nets_are_not_special_nets(self):
        self.assertNotIn("clk", build._specialnet_names(make_def()))

    def test_no_section_gives_empty_list(self):
        self.assertEqual(build._specialnet_names(make_def(special_nets=None)), [])


class DefSummaryTests(DefFixtureMixin, unittest.TestCase):
    def test_reads_header_fields(self):
        s = build._def_summary(self.write_def(make_def()))
        self.assertEqual(s["database_units_per_um"], 2000)
        self.assertEqual(s["component_count"], 3)
        self.assertEqual(s["die_width_um"], 100.0)
        self.assertEqual(s["die_height_um"], 50.0)
        self.assertTrue(s["special_nets"])

    def test_no_components_section_is_reported_cleanly(self):
        s = build._def_summary(self.write_def(make_def(components=None)))
        self.assertIsNone(s["component_count"])
        self.assertEqual(s["die_width_um"], 100.0)

    def test_missing_units_leaves_die_unknown(self):
        text = make_def().replace("UNITS DISTANCE MICRONS 2000 ;", "")
        s = build._def_summary(self.write_def(text))
        self.assertIsNone(s["database_units_per_um"])
        self.assertIsNone(s["die_width_um"])
        self.assertIsNone(s["die_height_um"])

    def test_no_specialnets_flag_false(self):
        s = build._def_summary(self.write_def(make_def(special_nets=None)))
        self.assertFalse(s["special_nets"])


class PowerIsolationTests(DefFixtureMixin, unittest.TestCase):
    def check(self, **kw):
        path = self.write_def(make_def(**kw))
        return build._power_isolation_check(path, build._def_summary(path))

    def test_exactly_own_supplies_is_ok(self):
        r = self.check(special_nets=("vddd", "vss"))
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["found_nets"], ["vddd", "vss"])
        self.assertEqual(r["entropy_supply_nets_present"], [])

    def test_entropy_supply_in_specialnets_fails(self):
        r = self.check(special_nets=("vddd", "vss", "vddr1"))
        self.assertEqual(r["status"], "mismatch")
        self.assertEqual(r["entropy_supply_nets_present"], ["vddr1"])

    def test_shorted_net_name_fails(self):
        # Digital supply replaced by the combiner/sampler supply.
        r = self.check(special_nets=("vdd", "vss"))
        self.assertEqual(r["status"], "mismatch")
        self.assertEqual(r["entropy_supply_nets_present"], ["vdd"])

    def test_own_supply_missing_fails(self):
        r = self.check(special_nets=("vss",))
        self.assertEqual(r["status"], "mismatch")
        self.assertEqual(r["found_nets"], ["vss"])

    def test_no_specialnets_section_is_skipped_not_ok(self):
        r = self.check(special_nets=None)
        self.assertEqual(r["status"], "skipped")

    def test_header_without_readable_body_is_skipped(self):
        path = self.write_def("\nSPECIALNETS 1 ;\n")
        r = build._power_isolation_check(path, build._def_summary(path))
        self.assertEqual(r["status"], "skipped")


class GdsGeometryTests(DefFixtureMixin, unittest.TestCase):
    def gds_check(self, width_um, height_um, def_text=None):
        """Write a real GDS of the given extent, then check it against a DEF."""
        gds = self.tmp / "top.gds"
        rects = [gdsii.Rect(1, 0, 0.0, 0.0, width_um, height_um)]
        gdsii.write_gds(str(gds), "lib", [("top", rects, [])])
        def_path = self.write_def(def_text or make_def())

        def fake_klt(args, timeout_s=None):
            self.assertEqual(args[0], "stats")
            return {"bbox_um": {"width": width_um, "height": height_um}}

        with mock.patch.object(build, "REPO_ROOT", self.tmp), mock.patch.object(
            build, "_run_klt", fake_klt
        ):
            return build._gds_geometry_check(gds, build._def_summary(def_path))

    def test_extent_reads_klt_bbox(self):
        gds = self.tmp / "top.gds"
        gds.write_bytes(b"")
        with mock.patch.object(build, "REPO_ROOT", self.tmp), mock.patch.object(
            build, "_run_klt", lambda *a, **k: {"bbox_um": {"width": 3.5, "height": 4.5}}
        ):
            self.assertEqual(build._gds_extent_um(gds), (3.5, 4.5))

    def test_matching_extent_is_ok(self):
        r = self.gds_check(100.0, 50.0)
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["def_die_um"], [100.0, 50.0])

    def test_extent_within_well_overhang_is_ok(self):
        self.assertEqual(self.gds_check(100.86, 50.86)["status"], "ok")

    def test_extent_disagreeing_with_die_fails(self):
        # The defect this check exists for: a merge that rescales by 2x.
        r = self.gds_check(200.0, 100.0)
        self.assertEqual(r["status"], "mismatch")
        self.assertEqual(r["gds_over_def_ratio"], [2.0, 2.0])

    def test_one_axis_disagreeing_fails(self):
        self.assertEqual(self.gds_check(100.0, 80.0)["status"], "mismatch")

    def test_def_without_diearea_is_skipped(self):
        text = make_def().replace("DIEAREA", "XDIEAREA")
        r = self.gds_check(100.0, 50.0, def_text=text)
        self.assertEqual(r["status"], "skipped")


class NetlistInstanceCountTests(DefFixtureMixin, unittest.TestCase):
    def test_counts_cell_instantiations_only(self):
        path = self.write_def(
            "module top (a, y);\n  input a;\n  output y;\n"
            f"  {INV} u1 (.I(a), .ZN(n1));\n"
            f"  {NAND} u2 (.A1(n1), .A2(a), .ZN(y));\n"
            "endmodule\n",
            "n.v",
        )
        self.assertEqual(build._netlist_instance_count(path), 2)

    def test_netlist_without_instances_counts_zero(self):
        path = self.write_def("module top ();\nendmodule\n", "n.v")
        self.assertEqual(build._netlist_instance_count(path), 0)

    def test_missing_netlist_is_none(self):
        self.assertIsNone(build._netlist_instance_count(self.tmp / "absent.v"))


class ComponentCountsByMasterTests(unittest.TestCase):
    def test_counts_only_requested_masters(self):
        text = make_def(components=(("a", TAP), ("b", TAP), ("c", INV)))
        self.assertEqual(
            build._def_component_counts_by_master(text, (TAP, f"{LIB}__fill_1")),
            {TAP: 2, f"{LIB}__fill_1": 0},
        )

    def test_no_components_section_gives_empty(self):
        text = make_def(components=None)
        self.assertEqual(build._def_component_counts_by_master(text, (TAP,)), {})

    def test_no_masters_gives_empty(self):
        self.assertEqual(build._def_component_counts_by_master(make_def(), ()), {})


class ComponentCheckTests(DefFixtureMixin, unittest.TestCase):
    def check(self, netlist_instances, masters=(TAP,), **def_kw):
        net = self.tmp / "pnr.v"
        net.write_text("".join(f"  {INV} u{i} (.I(a));\n" for i in range(netlist_instances)))
        path = self.write_def(make_def(**def_kw))
        with mock.patch.object(build, "PNR_NETLIST_PATH", net), mock.patch.object(
            build, "REPO_ROOT", self.tmp  # no synth report -> synthesized is None
        ):
            return build._component_check(path, build._def_summary(path), masters)

    def test_counts_agree_after_subtracting_physical_only(self):
        # 3 DEF components, one of them a tap cell -> 2 logical == netlist 2.
        r = self.check(2)
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["physical_only_instance_count"], 1)
        self.assertEqual(r["logical_placed"], 2)
        self.assertIsNone(r["delta_vs_synthesized"])

    def test_count_differing_from_netlist_fails(self):
        self.assertEqual(self.check(5)["status"], "mismatch")

    def test_unsubtracted_physical_cells_fail(self):
        # Without naming the tap master, the DEF has 3 vs netlist 2.
        self.assertEqual(self.check(2, masters=())["status"], "mismatch")

    def test_def_without_components_is_skipped_cleanly(self):
        r = self.check(2, components=None)
        self.assertEqual(r["status"], "skipped")
        self.assertIsNone(r["placed"])
        self.assertEqual(r["as_built_netlist"], 2)

    def test_missing_netlist_is_skipped_cleanly(self):
        path = self.write_def(make_def())
        with mock.patch.object(build, "PNR_NETLIST_PATH", self.tmp / "none.v"), mock.patch.object(
            build, "REPO_ROOT", self.tmp
        ):
            r = build._component_check(path, build._def_summary(path), (TAP,))
        self.assertEqual(r["status"], "skipped")
        self.assertIsNone(r["as_built_netlist"])


class TapcellRequestTests(unittest.TestCase):
    """`request.power.tapcell.distance_um` (klayout-tools#3051, #717)."""

    def request(self, distance):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(
            build, "TAPCELL_DISTANCE_UM", distance
        ):
            path = Path(d) / "request.json"
            build._write_request(path)
            return json.loads(path.read_text())

    def test_pitch_is_emitted_as_tapcell_distance(self):
        power = self.request(30.0)["power"]
        self.assertEqual(power["tapcell"], {"distance_um": 30.0})

    def test_none_omits_the_field_and_reproduces_the_previous_request(self):
        power = self.request(None)["power"]
        self.assertNotIn("tapcell", power)
        self.assertEqual(
            power,
            {
                "power_net": build.POWER["power_net"],
                "ground_net": build.POWER["ground_net"],
                "straps": build.POWER["straps"],
            },
        )

    def test_committed_request_restates_what_was_sent(self):
        with mock.patch.object(build, "TAPCELL_DISTANCE_UM", 30.0):
            restated = build._committed_view({})["request"]["power"]
        self.assertEqual(restated["tapcell"], {"distance_um": 30.0})

    def test_power_constant_is_not_mutated(self):
        with mock.patch.object(build, "TAPCELL_DISTANCE_UM", 30.0):
            build._power_request()
        self.assertNotIn("tapcell", build.POWER)

    def test_configured_pitch_is_a_positive_number(self):
        # The tool rejects anything else; a bad constant must not reach a run.
        self.assertIsInstance(build.TAPCELL_DISTANCE_UM, (int, float))
        self.assertGreater(build.TAPCELL_DISTANCE_UM, 0)

    def test_committed_report_records_the_effective_pitch(self):
        report = json.loads((REPORTS_DIR / "place_and_route.json").read_text())
        if build.TAPCELL_DISTANCE_UM is None:
            self.skipTest("no pitch override configured")
        self.assertEqual(report["power"]["tapcell_distance_um"], build.TAPCELL_DISTANCE_UM)
        self.assertEqual(
            report["request"]["power"]["tapcell"],
            {"distance_um": build.TAPCELL_DISTANCE_UM},
        )
        self.assertNotIn("tapcell", build.POWER)


class ToolRejectionTests(DefFixtureMixin, unittest.TestCase):
    """An invalid pitch is the tool's to reject (it validates
    `request.power.tapcell.distance_um` before any stage runs), and that
    rejection must surface as the run's recorded failure, not be swallowed."""

    def test_rejected_pitch_surfaces_as_a_flow_failure(self):
        message = (
            "`klt place-and-route ... --format json` failed: "
            "request.power.tapcell.distance_um is required and must be a "
            "positive number"
        )
        with mock.patch.object(build, "REPORTS_DIR", self.tmp / "reports"), \
            mock.patch.object(build, "WORK_DIR", self.tmp / "work"), \
            mock.patch.object(
                build, "place_and_route", side_effect=build.FlowError(message)
            ), contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(build.build(), build.EXIT_FLOW_FAILURE)
        self.assertIn("FAILED", err.getvalue())
        self.assertIn("positive number", err.getvalue())


DIGITAL_DIR = LAYOUT_DIR / "digital"

#: A `klt place-and-route --from-def` response, in the shape klt 0.10.9
#: emits: the merge's own report fields, the scratch GDS it wrote, and the
#: `from_def` block naming the DEF it graded (absolute PDK paths included,
#: which the committed view must not keep).
REMERGE_IDENTITY = {
    "klt_version": "0.10.9",
    "klt_git_commit": "af4268097dde4c1abbd3bc862dd3fa95b6c5e952",
    "klt_tag": "v0.10.9",
    "klt_is_release": True,
    # Joined, not written as one literal: `klt_pin_sites` reads
    # `klayout-tools==X.Y.Z` in a Python file as an install line.
    "klt_reinstall_spec": "klayout-tools" + "==" + "0.10.9",
}


class RemergeGdsTests(DefFixtureMixin, unittest.TestCase):
    """`build.py --from-def`: re-derive `trng_top.gds` from the committed
    routed DEF without a placement run, and record who merged it."""

    def setUp(self):
        super().setUp()
        self.root = self.tmp / "repo"
        digital = self.root / "layout" / "digital"
        (digital / "reports").mkdir(parents=True)
        self.def_path = digital / "trng_top.def"
        self.def_path.write_text(make_def())
        self.gds_path = digital / "trng_top.gds"
        self.gds_path.write_bytes(b"previous stream")
        self.report_path = digital / "reports" / "place_and_route.json"
        self.drc_report_path = digital / "reports" / "drc.json"
        self.placement_report = {
            "checks": {"def": {
                **build._def_summary(self.def_path),
                "content_hash": build._sha256(self.def_path),
            }},
            "worst_slack_ns": 33.2,
            "provenance": {"klt_version": "0.10.0", "input": {}},
            "def_net_names": {"single_pin_markers": 6},
            "gds_dbu_um": 0.0005,
            "layer_map": {"resolution": "family", "path": "/old/host/gf180.map"},
            "drc": {"status": "stale"},
        }
        self.report_path.write_text(json.dumps(self.placement_report))
        # Outside REMERGE_WORK_DIR: the mode clears that scratch root first.
        self.merged = self.root / "merged" / "trng_top_from_def.gds"
        self.merged.parent.mkdir(parents=True)
        gdsii.write_gds(
            str(self.merged),
            "lib",
            [("trng_top", [gdsii.Rect(1, 0, 0.0, 0.0, 100.0, 50.0)], [])],
        )
        self.seen_args = []

    def payload(self, def_hash=None):
        return {
            "status": "ok",
            "gds_path": str(self.merged),
            "gds_dbu_um": 0.0005,
            "layer_map": {"resolution": "family", "path": "/pdk/host/gf180.map"},
            "def_net_names": {"single_pin_markers": 6, "unresolved_single_pin_nets": []},
            "pin_conductor": {"status": "unchanged", "layers": []},
            "from_def": {
                "def_path": str(self.def_path),
                "def_content_hash": def_hash or build._sha256(self.def_path),
                "tech_lef": "/home/someone/.ciel/gf180mcuD/libs.ref/x/nom.tlef",
                "cell_gds": "/home/someone/.ciel/gf180mcuD/libs.ref/x/x.gds",
            },
        }

    def fake_klt(self, payload, bbox=(100.0, 50.0)):
        def run(args, timeout_s=None):
            self.seen_args.append(list(args))
            if args[0] == "place-and-route":
                return payload
            if args[0] == "stats":
                return {"bbox_um": {"width": bbox[0], "height": bbox[1]}}
            if args[0] == "drc":
                return {
                    "status": "clean",
                    "deck": "gf180mcu",
                    "violation_count": 0,
                    "rule_counts": {},
                    "provenance": {"input": {"content_hash": "sha256:new"}},
                }
            self.fail(f"unexpected klt call {args}")

        return run

    def remerge(self, payload, bbox=(100.0, 50.0), run=None):
        run = run or self.fake_klt(payload, bbox)
        pdk = SimpleNamespace(variant="gf180mcuD")
        with mock.patch.multiple(
            build,
            REPO_ROOT=self.root,
            DEF_PATH=self.def_path,
            GDS_PATH=self.gds_path,
            REPORT_PATH=self.report_path,
            DRC_REPORT_PATH=self.drc_report_path,
            REMERGE_WORK_DIR=self.root / "layout" / ".work" / "from-def",
        ), mock.patch.object(build, "klt_version", return_value="klt 0.10.9"), \
             mock.patch.object(build, "_klt_identity", return_value=dict(REMERGE_IDENTITY)), \
             mock.patch.object(build, "klt_origin", return_value=None), \
             mock.patch.object(build, "resolve_pdk", return_value=pdk), \
             mock.patch.object(build, "_run_klt", run), \
             contextlib.redirect_stdout(io.StringIO()) as out, \
             contextlib.redirect_stderr(io.StringIO()) as err:
            rc = build.remerge_gds()
        return rc, out.getvalue(), err.getvalue()

    def report(self):
        return json.loads(self.report_path.read_text())

    def test_replaces_the_stream_with_the_normalised_remerge(self):
        rc, out, _ = self.remerge(self.payload())
        self.assertEqual(rc, build.EXIT_OK)
        self.assertEqual(
            self.gds_path.read_bytes(), build.normalise_gds(self.merged.read_bytes())
        )
        self.assertIn("wrote  layout/digital/trng_top.gds", out)

    def test_merges_the_committed_def_under_the_placement_requests_document(self):
        self.remerge(self.payload())
        merge_call = self.seen_args[0]
        self.assertEqual(merge_call[0], "place-and-route")
        self.assertEqual(merge_call[-4:], ["--from-def", "layout/digital/trng_top.def", "--pdk", "gf180mcuD"])
        request = json.loads((self.root / merge_call[1]).read_text())
        self.assertEqual(request["schema"], "klt.place_and_route.request/1")
        self.assertEqual(request["power"], build._power_request())
        self.assertEqual(request["seed"], build.SEED)

    def test_drc_reruns_over_the_committed_path(self):
        self.remerge(self.payload())
        self.assertEqual(self.seen_args[1][0], "stats")
        self.assertEqual(self.seen_args[2][:2], ["drc", "layout/digital/trng_top.gds"])
        self.assertEqual(json.loads(self.drc_report_path.read_text())["status"], "clean")

    def test_report_keeps_the_placement_run_and_names_the_merge(self):
        self.remerge(self.payload())
        report = self.report()
        for key, value in self.placement_report.items():
            if key == "checks":
                self.assertEqual(report["checks"]["def"], value["def"])
                continue
            if key in build.MERGE_REPORT_KEYS or key in ("gds_dbu_um", "drc"):
                continue
            with self.subTest(field=key):
                self.assertEqual(report[key], value)
        merge = report["gds_merge"]
        self.assertEqual(merge["mode"], "from-def")
        for key, value in REMERGE_IDENTITY.items():
            self.assertEqual(merge[key], value)
        self.assertEqual(merge["def_path"], "layout/digital/trng_top.def")
        self.assertEqual(merge["gds_path"], "layout/digital/trng_top.gds")
        self.assertEqual(merge["def_content_hash"], build._sha256(self.def_path))
        self.assertEqual(merge["def_net_names"], {"single_pin_markers": 6, "unresolved_single_pin_nets": []})
        for key in build.MERGE_REPORT_KEYS:
            with self.subTest(top_level=key):
                self.assertEqual(report[key], merge[key])
        self.assertEqual(report["drc"]["status"], "clean")

    def test_committed_merge_record_carries_no_host_path(self):
        self.remerge(self.payload())
        dumped = json.dumps(self.report()["gds_merge"])
        for host_path in ("/home/someone", "/pdk/host", str(self.tmp)):
            self.assertNotIn(host_path, dumped)
        self.assertNotIn("tech_lef", dumped)

    def test_merged_view_keeps_the_def_hash_and_drops_the_resolved_views(self):
        view = build._merge_committed_view(self.payload())
        self.assertEqual(
            view["def_content_hash"], build._sha256(self.def_path)
        )
        self.assertEqual(view["layer_map"], {"resolution": "family"})
        self.assertEqual(sorted(view), sorted(
            [*build.MERGE_REPORT_KEYS, "gds_path", "def_path", "gds_dbu_um", "def_content_hash"]
        ))

    def test_a_def_other_than_the_committed_one_is_refused(self):
        rc, _, err = self.remerge(self.payload(def_hash="sha256:" + "0" * 64))
        self.assertEqual(rc, build.EXIT_FLOW_FAILURE)
        self.assertIn("nothing committed", err)
        self.assertEqual(self.gds_path.read_bytes(), b"previous stream")
        self.assertEqual(self.report(), self.placement_report)
        self.assertFalse(self.drc_report_path.exists())
        self.assertEqual(len(self.seen_args), 1)

    def test_changed_placement_pin_is_refused_even_with_identical_def_measurements(self):
        original_hash = build._sha256(self.def_path)
        self.def_path.write_text(make_def().replace("PLACED ( 0 0 )", "PLACED ( 2 0 )"))
        summary = build._def_summary(self.def_path)
        for identity in (
            {"gds_merge": {"def_content_hash": original_hash}, "checks": {"def": summary}},
            {"checks": {"def": {**summary, "content_hash": original_hash}}},
        ):
            with self.subTest(identity=identity):
                report = {**self.placement_report, **identity}
                self.report_path.write_text(json.dumps(report))
                self.drc_report_path.write_text("previous DRC")
                before = self.file_set()
                rc, _, err = self.remerge(self.payload())
                self.assertEqual(rc, build.EXIT_FLOW_FAILURE)
                self.assertIn(original_hash, err)
                self.assertEqual(self.file_set(), before)
                self.assertEqual(self.seen_args, [])

    def test_legacy_report_with_another_placements_component_count_is_refused(self):
        del self.placement_report["checks"]["def"]["content_hash"]
        self.report_path.write_text(json.dumps(self.placement_report))
        self.def_path.write_text(make_def(components=(("u1", INV),)))
        self.drc_report_path.write_text("previous DRC")
        before = self.file_set()
        rc, _, err = self.remerge(self.payload())
        self.assertEqual(rc, build.EXIT_FLOW_FAILURE)
        self.assertIn("component_count", err)
        self.assertEqual(self.file_set(), before)
        self.assertEqual(self.seen_args, [])

    def test_legacy_def_is_bound_to_the_revision_that_recorded_the_placement(self):
        del self.placement_report["checks"]["def"]["content_hash"]
        legacy = json.dumps(self.placement_report)
        self.report_path.write_text(legacy)

        def git(*args):
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
                            "-c", "commit.gpgsign=false", *args], cwd=self.root, check=True,
                           capture_output=True)

        git("init")
        git("add", "layout/digital")
        git("commit", "-m", "Record the original placement")
        rc, _, _ = self.remerge(self.payload())
        self.assertEqual(rc, build.EXIT_OK)
        self.assertEqual(self.report()["gds_merge"]["def_content_hash"], build._sha256(self.def_path))

        self.report_path.write_text(legacy)
        self.def_path.write_text(make_def().replace("PLACED ( 0 0 )", "PLACED ( 2 0 )"))
        git("add", "layout/digital/trng_top.def")
        git("commit", "-m", "Change only the DEF, keeping all header measurements")
        before = self.file_set()
        self.seen_args.clear()
        rc, _, err = self.remerge(self.payload())
        self.assertEqual(rc, build.EXIT_FLOW_FAILURE)
        self.assertIn("placement revision", err)
        self.assertEqual(self.file_set(), before)
        self.assertEqual(self.seen_args, [])

        shallow = self.tmp / "shallow"
        git("clone", "--depth=1", self.root.as_uri(), str(shallow))
        paths = {
            "REPO_ROOT": shallow,
            "DEF_PATH": shallow / self.def_path.relative_to(self.root),
            "REPORT_PATH": shallow / self.report_path.relative_to(self.root),
        }
        with mock.patch.multiple(build, **paths):
            current_def = build.DEF_PATH
            def_hash = build._sha256(current_def)
            summary = build._def_summary(current_def)
            problem = build._placement_def_problem(self.placement_report, def_hash, summary)
            self.assertIn("git fetch --unshallow", problem or "")
            pinned = {"checks": {"def": {**summary, "content_hash": def_hash}}}
            self.assertIsNone(build._placement_def_problem(pinned, def_hash, summary))

    def test_a_report_with_no_placement_identity_is_refused(self):
        del self.placement_report["checks"]
        self.report_path.write_text(json.dumps(self.placement_report))
        before = self.file_set()
        rc, _, _ = self.remerge(self.payload())
        self.assertEqual(rc, build.EXIT_FLOW_FAILURE)
        self.assertEqual(self.file_set(), before)
        self.assertEqual(self.seen_args, [])

    def test_a_stream_that_disagrees_with_the_def_is_refused(self):
        gdsii.write_gds(
            str(self.merged),
            "lib",
            [("trng_top", [gdsii.Rect(1, 0, 0.0, 0.0, 200.0, 100.0)], [])],
        )
        rc, _, err = self.remerge(self.payload(), bbox=(200.0, 100.0))
        self.assertEqual(rc, build.EXIT_FLOW_FAILURE)
        self.assertIn("not committed", err)
        self.assertEqual(self.gds_path.read_bytes(), b"previous stream")
        self.assertEqual(self.report(), self.placement_report)

    def failing_klt(self, command, error):
        real = self.fake_klt(self.payload())

        def run(args, timeout_s=None):
            if args[0] == command:
                raise error
            return real(args, timeout_s)

        return run

    def file_set(self):
        return {
            path: path.read_bytes() if path.is_file() else None
            for path in (self.gds_path, self.report_path, self.drc_report_path)
        }

    def test_a_drc_that_fails_leaves_the_starting_file_set(self):
        errors = (
            build.FlowError("`klt drc ...` failed: no deck"),
            subprocess.TimeoutExpired(["klt", "drc"], 1800),
            OSError("no space left"),
        )
        self.drc_report_path.write_text("previous drc report")
        for error in errors:
            with self.subTest(error=type(error).__name__):
                before = self.file_set()
                rc, _, err = self.remerge(self.payload(), run=self.failing_klt("drc", error))
                self.assertEqual(rc, build.EXIT_FLOW_FAILURE)
                self.assertIn("put back", err)
                self.assertEqual(self.file_set(), before)

    def test_a_failure_with_no_prior_stream_leaves_none(self):
        self.gds_path.unlink()
        before = self.file_set()
        rc, _, _ = self.remerge(
            self.payload(), run=self.failing_klt("drc", build.FlowError("no deck"))
        )
        self.assertEqual(rc, build.EXIT_FLOW_FAILURE)
        self.assertEqual(self.file_set(), before)

    def test_an_interrupted_drc_restores_the_files_and_propagates(self):
        before = self.file_set()
        with self.assertRaises(KeyboardInterrupt):
            self.remerge(self.payload(), run=self.failing_klt("drc", KeyboardInterrupt()))
        self.assertEqual(self.file_set(), before)

    def test_a_merge_or_extent_call_that_times_out_changes_nothing(self):
        for command in ("place-and-route", "stats"):
            with self.subTest(command=command):
                before = self.file_set()
                error = subprocess.TimeoutExpired(["klt", command], 1)
                rc, _, _ = self.remerge(self.payload(), run=self.failing_klt(command, error))
                self.assertEqual(rc, build.EXIT_FLOW_FAILURE)
                self.assertEqual(self.file_set(), before)

    def test_an_unreadable_placement_report_is_refused_before_any_write(self):
        for text in ("{not json", "[]", '{"checks": []}'):
            with self.subTest(report=text):
                self.report_path.write_text(text)
                before = self.file_set()
                rc, _, err = self.remerge(self.payload())
                self.assertEqual(rc, build.EXIT_ENVIRONMENT)
                self.assertIn("place_and_route.json", err)
                self.assertEqual(self.file_set(), before)
                self.assertEqual(self.seen_args, [])

    def test_a_def_whose_extent_cannot_be_checked_is_refused(self):
        self.def_path.write_text(make_def().replace("DIEAREA", "  DIEAREA"))
        self.placement_report["checks"]["def"] = build._def_summary(self.def_path)
        self.placement_report["gds_merge"] = {"def_content_hash": build._sha256(self.def_path)}
        self.report_path.write_text(json.dumps(self.placement_report))
        before = self.file_set()
        rc, _, err = self.remerge(self.payload())
        self.assertEqual(rc, build.EXIT_FLOW_FAILURE)
        self.assertIn("extent check", err)
        self.assertEqual(self.file_set(), before)

    def test_report_records_the_new_stream_path_and_extent(self):
        self.placement_report["gds_path"] = None
        self.placement_report["checks"]["gds_geometry"] = {"status": "mismatch"}
        self.report_path.write_text(json.dumps(self.placement_report))
        rc, _, _ = self.remerge(self.payload())
        self.assertEqual(rc, build.EXIT_OK)
        report = self.report()
        self.assertEqual(report["gds_path"], "layout/digital/trng_top.gds")
        self.assertEqual(report["checks"]["def"], self.placement_report["checks"]["def"])
        self.assertEqual(report["checks"]["gds_geometry"]["status"], "ok")
        self.assertEqual(report["checks"]["gds_geometry"]["gds_extent_um"], [100.0, 50.0])

    def test_a_tool_error_is_a_recorded_flow_failure(self):
        with mock.patch.multiple(
            build,
            REPO_ROOT=self.root,
            DEF_PATH=self.def_path,
            REPORT_PATH=self.report_path,
            REMERGE_WORK_DIR=self.root / "layout" / ".work" / "from-def",
        ), mock.patch.object(build, "klt_version", return_value="klt 0.10.9"), \
             mock.patch.object(build, "resolve_pdk", return_value=SimpleNamespace(variant="gf180mcuD")), \
             mock.patch.object(build, "_run_klt", side_effect=build.FlowError("`klt place-and-route ...` failed: refused")), \
             contextlib.redirect_stderr(io.StringIO()) as err:
            rc = build.remerge_gds()
        self.assertEqual(rc, build.EXIT_FLOW_FAILURE)
        self.assertIn("FAILED", err.getvalue())
        self.assertIn("refused", err.getvalue())
        self.assertEqual(self.gds_path.read_bytes(), b"previous stream")
        self.assertEqual(self.report(), self.placement_report)


class KltIdentityTests(unittest.TestCase):
    """`_klt_identity()` reads the build's own record; nothing is inferred."""

    def identity(self, record, stdout=None):
        done = SimpleNamespace(stdout=stdout if stdout is not None else json.dumps(record))
        with mock.patch.object(build.shutil, "which", return_value="/bin/klt"), mock.patch.object(
            build.subprocess, "run", return_value=done
        ):
            return build._klt_identity()

    def test_a_tagged_release_is_recorded_in_full(self):
        record = {
            "version": "0.10.9",
            "git_commit": "af4268",
            "git_tag": "v0.10.9",
            "dirty": False,
            "is_release": True,
            "reinstall_spec": REMERGE_IDENTITY["klt_reinstall_spec"],
        }
        identity = self.identity(record)
        self.assertEqual(identity, {
            "klt_version": "0.10.9",
            "klt_git_commit": "af4268",
            "klt_tag": "v0.10.9",
            "klt_is_release": True,
            "klt_reinstall_spec": REMERGE_IDENTITY["klt_reinstall_spec"],
        })

    def test_a_dirty_build_reports_no_commit(self):
        identity = self.identity({"version": "0.10.10.dev18", "git_commit": "2522b7", "dirty": True})
        self.assertEqual(identity["klt_version"], "0.10.10.dev18")
        for key in ("klt_git_commit", "klt_tag", "klt_is_release"):
            self.assertIsNone(identity[key], key)

    def test_an_unparseable_answer_records_nothing(self):
        identity = self.identity(None, stdout="klt: error")
        self.assertEqual(identity, dict.fromkeys(REMERGE_IDENTITY))

    def test_no_klt_on_path_records_nothing(self):
        with mock.patch.object(build.shutil, "which", return_value=None):
            self.assertEqual(build._klt_identity(), dict.fromkeys(REMERGE_IDENTITY))


def assert_merge_record(case, report, digital_dir):
    """The `gds_merge` contract both writing modes must meet."""
    merge = report["gds_merge"]
    case.assertIn(merge["mode"], ("place-and-route", "from-def"))
    case.assertEqual(merge["def_path"], "layout/digital/trng_top.def")
    case.assertEqual(merge["gds_path"], "layout/digital/trng_top.gds")
    case.assertEqual(report["gds_path"], merge["gds_path"])
    case.assertEqual(report["checks"]["gds_geometry"]["status"], "ok")
    case.assertEqual(
        merge["def_content_hash"],
        "sha256:" + hashlib.sha256((digital_dir / "trng_top.def").read_bytes()).hexdigest(),
    )
    for key in ("klt_version", "klt_git_commit", "klt_reinstall_spec"):
        case.assertTrue(merge.get(key), f"gds_merge records no {key}")
    for key in build.MERGE_REPORT_KEYS:
        with case.subTest(field=key):
            case.assertEqual(report[key], merge[key])


class PlacementMergeRecordTests(DefFixtureMixin, unittest.TestCase):
    def run_placement(self, def_text, *, drc_error=None):
        root = self.tmp / "repo"
        digital = root / "layout" / "digital"
        reports = digital / "reports"
        work = root / "layout" / ".work" / "place-and-route"
        scratch = root / "scratch"
        scratch.mkdir(parents=True, exist_ok=True)
        digital.mkdir(parents=True, exist_ok=True)
        scratch_def = scratch / "trng_top.def"
        scratch_def.write_text(def_text)
        scratch_netlist = scratch / "trng_top.pnr.v"
        scratch_netlist.write_text(f"// DEF: {build._sha256(scratch_def)}\n")
        scratch_gds = scratch / "trng_top.gds"
        gdsii.write_gds(
            str(scratch_gds),
            "lib",
            [("trng_top", [gdsii.Rect(1, 0, 0.0, 0.0, 100.0, 50.0)], [])],
        )
        # A payload naming only some merge fields, as a placement run may.
        payload = {
            "gds_dbu_um": 0.0005,
            "layer_map": {"resolution": "family", "path": "/pdk/host/gf180.map"},
            "def_net_names": {"single_pin_markers": 6},
        }

        def run(args, timeout_s=None):
            if args[0] == "stats":
                return {"bbox_um": {"width": 100.0, "height": 50.0}}
            if drc_error is not None:
                raise drc_error
            return {"status": "clean", "deck": "gf180mcu", "violation_count": 0}

        with mock.patch.multiple(
            build,
            REPO_ROOT=root,
            REPORTS_DIR=reports,
            WORK_DIR=work,
            DEF_PATH=digital / "trng_top.def",
            GDS_PATH=digital / "trng_top.gds",
            PNR_NETLIST_PATH=digital / "trng_top.pnr.v",
            REPORT_PATH=reports / "place_and_route.json",
            DRC_REPORT_PATH=reports / "drc.json",
        ), mock.patch.object(
            build, "place_and_route",
            return_value=(payload, scratch_def, scratch_gds, scratch_netlist),
        ), mock.patch.object(build, "_run_klt", run), \
             mock.patch.object(build, "_klt_identity", return_value=dict(REMERGE_IDENTITY)), \
             mock.patch.object(build, "klt_version", return_value="klt 0.10.9"), \
             mock.patch.object(build, "klt_origin", return_value=None), \
             contextlib.redirect_stdout(io.StringIO()), \
             contextlib.redirect_stderr(io.StringIO()):
            expected = build.EXIT_OK if drc_error is None else build.EXIT_FLOW_FAILURE
            self.assertEqual(build.build(), expected)
        return digital, json.loads((reports / "place_and_route.json").read_text())

    def test_the_placement_runs_own_record_meets_the_committed_contract(self):
        digital, report = self.run_placement(make_def())
        self.assertEqual(report["gds_merge"]["mode"], "place-and-route")
        assert_merge_record(self, report, digital)

    def test_skipped_extent_publishes_only_the_placement(self):
        digital, prior = self.run_placement(make_def())
        self.assertTrue((digital / "trng_top.gds").is_file())
        self.assertTrue((digital / "reports" / "drc.json").is_file())
        netlist = digital / "trng_top.pnr.v"
        old_netlist = netlist.read_bytes()
        new_def = make_def(components=(("u1", INV),)).replace("DIEAREA", "  DIEAREA")
        digital, report = self.run_placement(new_def)
        self.assertEqual(report["checks"]["gds_geometry"]["status"], "skipped")
        self.assertNotEqual(report["checks"]["def"], prior["checks"]["def"])
        self.assertNotEqual(netlist.read_bytes(), old_netlist)
        self.assertIsNone(report["gds_path"])
        self.assertIsNone(report["drc"])
        self.assertNotIn("gds_merge", report)
        self.assertFalse((digital / "trng_top.gds").exists())
        self.assertFalse((digital / "reports" / "drc.json").exists())
        self.assertEqual(
            report["checks"]["def"]["content_hash"], build._sha256(digital / "trng_top.def")
        )
        with mock.patch.multiple(
            build, REPO_ROOT=self.tmp / "repo", GDS_PATH=digital / "trng_top.gds",
        ), mock.patch.object(build, "run_drc") as run_drc, \
             contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(build.drc_only(), build.EXIT_ENVIRONMENT)
        run_drc.assert_not_called()

    def test_failed_drc_restores_the_prior_placement(self):
        digital, _ = self.run_placement(make_def())
        before = {
            path: path.read_bytes() for path in digital.rglob("*") if path.is_file()
        }
        self.run_placement(
            make_def(components=(("u1", INV),)), drc_error=build.FlowError("no deck")
        )
        after = {
            path: path.read_bytes() for path in digital.rglob("*") if path.is_file()
        }
        self.assertEqual(after, before)


class CommittedGdsMergeRecordTests(unittest.TestCase):
    """`reports/place_and_route.json` must say which run merged the committed
    `trng_top.gds`, and that record must describe this tree."""

    @classmethod
    def setUpClass(cls):
        cls.report = json.loads((DIGITAL_DIR / "reports" / "place_and_route.json").read_text())
        cls.merge = cls.report["gds_merge"]

    def test_the_committed_record_meets_the_merge_contract(self):
        assert_merge_record(self, self.report, DIGITAL_DIR)

    def test_a_remerge_leaves_the_placement_runs_own_record_alone(self):
        if self.merge["mode"] != "from-def":
            self.skipTest("the committed stream was merged by the placement run")
        self.assertEqual(
            self.report["provenance"]["input"]["content_hash"],
            build._sha256(build.NETLIST_PATH),
        )
        self.assertEqual(
            self.merge["def_content_hash"],
            "sha256:" + hashlib.sha256((DIGITAL_DIR / "trng_top.def").read_bytes()).hexdigest(),
        )
        self.assertNotIn("tech_lef", json.dumps(self.merge))
        self.assertIsInstance(self.merge["def_net_names"]["single_pin_markers"], int)
        self.assertEqual(self.merge["def_net_names"]["unresolved_single_pin_nets"], [])


class FromDefCliTests(unittest.TestCase):
    def test_the_two_partial_modes_are_mutually_exclusive(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as raised:
                build.main(["--drc-only", "--from-def"])
        self.assertEqual(raised.exception.code, 2)
        self.assertIn("separate modes", err.getvalue())

    def test_from_def_dispatches_to_the_remerge(self):
        with mock.patch.object(build, "remerge_gds", return_value=build.EXIT_OK) as mode:
            self.assertEqual(build.main(["--from-def"]), build.EXIT_OK)
        mode.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
