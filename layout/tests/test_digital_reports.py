#!/usr/bin/env python3
"""Unit tests for the shape of `layout/digital/reports/{drc,lvs}.json`
(issue #273) -- that they are committed as full, *gradeable* `klt`
envelopes rather than reduced summaries, and that the pins
`signoff/block-manifest.json` cites them by actually resolve.

Why a test and not a convention
-------------------------------
From #170 until #273, `layout/digital/build.py` and `layout/digital/lvs.py`
reduced `klt drc`/`klt lvs`'s responses to a handful of verdict fields
before writing them. Every number in those digests was true. What they
dropped -- `schema_version`, the `violations`/`mismatches` array, and the
`provenance` block -- is exactly what `klt signoff` reads to decide what
kind of evidence a cited file *is*, so the digital partition's clean DRC and
matching LVS graded `unmet`/`no_evidence` on T1 items 3 and 4 for want of a
file shape, while the analog partition's own envelopes graded `met`.

Nothing in CI would catch that regression recurring. `layout/verify.py`'s
freshness gate covers `layout/reports/` (the analog fixtures) and not
`layout/digital/reports/`; `.github/workflows/pdk-nightly.yml` never re-runs
`layout/digital/build.py` or `layout/digital/lvs.py` at all, because a
place-and-route rebuild is stochastic and hours long. So a future edit to
either `_committed_view` could silently re-reduce these two reports and the
only symptom would be the T1 verdict of record quietly dropping two items --
a number nobody re-reads by hand. **These tests are that alarm**, and they
run on the PR-blocking path (`npm run test:layout`, wired into
`npm run check:ci`) with no `klt`, no PDK and no network: they read the
committed JSON and hash committed files, nothing more.

They deliberately do *not* assert a verdict. Whether the digital section is
DRC-clean or LVS-matching is a question for the tools, re-answered by
re-running the scripts; asserting `status == "clean"` here would just be
this repo marking its own homework from a file it also writes. What is
asserted is that whatever the tools said was committed in a form a third
party can re-grade.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

LAYOUT_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = LAYOUT_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
from sim.harness.report import sha256_file  # noqa: E402
from sim.tools.pathload import load_module_from_path  # noqa: E402

DIGITAL_DIR = LAYOUT_DIR / "digital"
REPORTS_DIR = DIGITAL_DIR / "reports"
DRC_REPORT = REPORTS_DIR / "drc.json"
LVS_REPORT = REPORTS_DIR / "lvs.json"
MANIFEST = REPO_ROOT / "signoff" / "block-manifest.json"

# Scripts run by path, not package members -- hence the unique module names.
build = load_module_from_path("layout_digital_build", DIGITAL_DIR / "build.py")
lvs = load_module_from_path("layout_digital_lvs", DIGITAL_DIR / "lvs.py")


def _sha256(path: Path) -> str:
    return "sha256:" + sha256_file(path)


class CommittedViewTests(unittest.TestCase):
    """The two `_committed_view` functions must pass the envelope through,
    not select fields out of it."""

    def test_drc_committed_view_drops_nothing(self):
        payload = {
            "schema_version": 2,
            "file": "layout/digital/trng_top.gds",
            "deck": "gf180mcu",
            "status": "clean",
            "violation_count": 0,
            "rule_counts": {},
            "violations": [],
            "coverage": {"rules_skipped": ["mim.space.1"]},
            "provenance": {"input": {"content_hash": "sha256:abc"}},
        }
        self.assertEqual(build._drc_committed_view(payload), payload)

    def test_pnr_committed_view_restates_nested_def_path_without_mutation(self):
        import copy

        payload = {
            "power": {"placed": {"def_path": "/home/u/wt/x.def", "status": "complete"}, "other": 1},
            "verdict": "pass",
        }
        before = copy.deepcopy(payload)
        view = build._committed_view(payload)
        self.assertEqual(payload, before)
        self.assertEqual(view["power"]["placed"]["def_path"], "layout/digital/trng_top.def")
        self.assertEqual(view["power"]["placed"]["status"], "complete")
        self.assertEqual(view["power"]["other"], 1)
        self.assertEqual(view["verdict"], "pass")

    def test_pnr_committed_view_keeps_absent_and_null_def_path(self):
        for power in (None, {}, {"placed": None}, {"placed": {}}, {"placed": {"def_path": None}}):
            payload = {"power": power}
            view = build._committed_view(payload)
            self.assertEqual(view["power"], power)
        self.assertNotIn("power", build._committed_view({}))

    def test_drc_committed_view_copies_rather_than_aliases(self):
        """A caller that mutates the payload afterwards (as `build()` does,
        via `_drc_summary`) must not retroactively edit what was written."""
        payload = {"schema_version": 2, "status": "clean"}
        view = build._drc_committed_view(payload)
        payload["status"] = "dirty"
        self.assertEqual(view["status"], "clean")

    def test_drc_summary_is_still_the_digest_for_the_nested_field(self):
        """`_drc_summary` keeps its old four-field shape -- it is what
        `reports/place_and_route.json`'s nested `drc` carries, and #273 did
        not widen that."""
        payload = {
            "status": "clean",
            "deck": "gf180mcu",
            "violation_count": 0,
            "rule_counts": {},
            "violations": [],
            "provenance": {"klt_version": "0.6.0"},
        }
        self.assertEqual(
            build._drc_summary(payload),
            {
                "status": "clean",
                "deck": "gf180mcu",
                "violation_count": 0,
                "rule_counts": {},
            },
        )

    def test_lvs_committed_view_keeps_every_envelope_key(self):
        payload = {
            "schema_version": 1,
            "engine": "klayout",
            "layout": "trng_top.extracted.spice",
            "reference": "trng_top.lvs_reference.spice",
            "top": "TRNG_TOP",
            "status": "match",
            "mismatch_count": 0,
            "mismatches": [],
            "power_connectivity": {"status": "unchecked"},
            "body_verification": {"status": "unchecked"},
            "provenance": {"input": {"content_hash": "sha256:abc"}},
        }
        view = lvs._committed_view(payload, {"instance_count": 3})
        for key in payload:
            self.assertIn(key, view, f"{key} was dropped from the committed view")

    def test_pnr_and_lvs_committed_views_drop_pdk_discovery(self):
        # Issue #897: both writers share `committed_pdk_provenance`.
        provenance = {
            "pdk": {
                "name": "gf180mcuD",
                "source": "search root: ~/.ciel",
                "ambiguous_sources": ["search root: ~/.volare"],
            }
        }
        for view in (
            build._committed_view({"provenance": provenance}),
            lvs._committed_view({"provenance": provenance}, {}),
        ):
            self.assertEqual(view["provenance"]["pdk"], {"name": "gf180mcuD"})
        self.assertIn("source", provenance["pdk"])

    def test_lvs_committed_view_restates_paths_repo_root_relative(self):
        """`klt lvs` echoes the request's own directory-relative paths. The
        report lands a directory deeper, so an unrestated path resolves from
        neither the repo root nor the report's own directory -- and both
        `signoff/check.py` and `klt signoff` re-hash the input an envelope
        names, from the repo root."""
        payload = {
            "layout": "trng_top.extracted.spice",
            "reference": "trng_top.lvs_reference.spice",
            "status": "match",
        }
        view = lvs._committed_view(payload, {})
        self.assertEqual(view["layout"], "layout/digital/trng_top.extracted.spice")
        self.assertEqual(view["reference"], "layout/digital/trng_top.pnr.v")
        for field in ("layout", "reference"):
            self.assertTrue(
                (REPO_ROOT / view[field]).is_file(),
                f"{field}={view[field]!r} does not resolve from the repo root",
            )

    def test_lvs_committed_view_does_not_shadow_the_reference_field(self):
        """This script's own reference-generation record lives under
        `reference_generation`. Before #273 it was written to `reference`,
        which is the envelope's own field for the reference netlist path."""
        view = lvs._committed_view(
            {"reference": "trng_top.lvs_reference.spice"}, {"instance_count": 7}
        )
        self.assertIsInstance(view["reference"], str)
        self.assertEqual(view["reference_generation"]["instance_count"], 7)
        self.assertEqual(
            view["reference_generation"]["generator"], "layout/digital/lvs.py"
        )


class CommittedEnvelopeTests(unittest.TestCase):
    """The two committed reports must be gradeable envelopes on disk --
    the regression #273 fixed, asserted against the artifacts themselves
    rather than against the functions that write them."""

    def setUp(self):
        self.drc = json.loads(DRC_REPORT.read_text())
        self.lvs = json.loads(LVS_REPORT.read_text())

    def test_both_declare_a_schema_version(self):
        for name, report in (("drc.json", self.drc), ("lvs.json", self.lvs)):
            with self.subTest(report=name):
                self.assertIn("schema_version", report)

    def test_each_carries_its_kind_discriminating_array(self):
        """`klt signoff`'s classifier tells a DRC envelope from an LVS one by
        which of these two arrays is present."""
        self.assertIsInstance(self.drc.get("violations"), list)
        self.assertIsInstance(self.lvs.get("mismatches"), list)

    def test_each_pins_its_own_input(self):
        for name, report in (("drc.json", self.drc), ("lvs.json", self.lvs)):
            with self.subTest(report=name):
                pinned = (
                    (report.get("provenance") or {}).get("input") or {}
                ).get("content_hash")
                self.assertTrue(
                    pinned, f"{name} records no provenance.input.content_hash"
                )

    def test_each_pin_matches_the_artifact_it_names_on_disk(self):
        """A pin that does not match the committed artifact is a citation
        describing a revision this tree does not contain."""
        for name, report, field in (
            ("drc.json", self.drc, "file"),
            ("lvs.json", self.lvs, "layout"),
        ):
            with self.subTest(report=name):
                # klt 0.9.0 (envelope schema 3) reports the input as
                # {"path": ..., "scope": ...}; earlier releases as a string.
                named = report[field]
                if isinstance(named, dict):
                    named = named["path"]
                artifact = REPO_ROOT / named
                self.assertTrue(
                    artifact.is_file(),
                    f"{name} names {named!r}, which is not in this tree",
                )
                self.assertEqual(
                    _sha256(artifact),
                    report["provenance"]["input"]["content_hash"],
                    f"{name}'s pin does not describe {named} as committed",
                )

    def test_lvs_keeps_the_reference_generation_disclosure(self):
        """The digital reference is the as-built `trng_top.pnr.v` itself,
        not an independently captured schematic netlist. That caveat is not
        in `klt`'s envelope, so it must stay in ours."""
        generation = self.lvs.get("reference_generation") or {}
        self.assertEqual(generation.get("generator"), "layout/digital/lvs.py")
        self.assertEqual(
            generation.get("source"), "layout/digital/trng_top.pnr.v"
        )
        self.assertEqual(generation.get("form"), "gate-level-verilog")

    def test_lvs_records_both_coverage_verdicts_it_is_asked_to_disclose(self):
        """`power_connectivity` and `body_verification` are what
        `signoff/README.md` must quote for item 4. They may say
        `"unchecked"` -- what they may not do is be absent."""
        for field in ("power_connectivity", "body_verification"):
            with self.subTest(field=field):
                self.assertIsInstance(self.lvs.get(field), dict)
                self.assertIn("status", self.lvs[field])

    def test_lvs_power_connectivity_is_computed_not_unchecked(self):
        """T1 item 11's digital column needs a computed power verdict (#662).
        `"unchecked"` is what the SPICE-reference form reports by
        construction; a regression to it re-opens `lvs_supply_unproven`."""
        self.assertIn(self.lvs["power_connectivity"]["status"], ("match", "mismatch"))


class ManifestCitationTests(unittest.TestCase):
    """`signoff/block-manifest.json` must cite these two envelopes, and its
    pins must agree with theirs -- the half-finished-re-pin failure
    `signoff/check.py` also guards, asserted here without needing `klt`."""

    def setUp(self):
        self.evidence = json.loads(MANIFEST.read_text())["evidence"]

    def test_digital_drc_and_lvs_are_both_cited(self):
        self.assertEqual(
            self.evidence["3.digital"]["file"], "layout/digital/reports/drc.json"
        )
        self.assertEqual(
            self.evidence["4.digital"]["file"], "layout/digital/reports/lvs.json"
        )

    def test_manifest_pins_agree_with_the_envelopes_own_pins(self):
        for key in ("3.digital", "4.digital"):
            with self.subTest(item=key):
                entry = self.evidence[key]
                envelope = json.loads((REPO_ROOT / entry["file"]).read_text())
                self.assertEqual(
                    entry["content_hash"],
                    envelope["provenance"]["input"]["content_hash"],
                )


class InputNetlistGuardTests(unittest.TestCase):
    """`build.py --check-input` (#293): the committed P&R report's recorded
    input hash must be the committed synthesized netlist's hash."""

    def test_committed_report_pins_the_committed_netlist(self):
        report = json.loads((REPORTS_DIR / "place_and_route.json").read_text())
        self.assertEqual(
            report["provenance"]["input"]["content_hash"],
            _sha256(build.NETLIST_PATH),
        )

    def test_guard_passes_on_the_committed_tree(self):
        self.assertEqual(build.check_input(), 0)

    def test_guard_fails_on_a_deliberately_staled_netlist(self):
        import tempfile
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            stale = Path(tmp) / "trng_top.synth.v"
            stale.write_bytes(build.NETLIST_PATH.read_bytes() + b"// stale\n")
            with mock.patch.object(build, "NETLIST_PATH", stale):
                self.assertEqual(build.check_input(), 1)


#: The only DRC rules the digital partition has ever reported: the curated
#: deck's tie-distance rules, which fired while the placed tap cells sat
#: further apart than the deck's reach (#449, #717). Since #717 re-placed the
#: block at a pitch chosen by measurement the partition's own DRC is clean.
#: klt 0.9.0 was the first release whose deck reports them; 0.6.0 had no such
#: rule and called the same geometry clean.
KNOWN_DIGITAL_DRC_RULES = {
    "comp.tap_distance.nwell.mv.1",
    "comp.tap_distance.psub.mv.1",
}


class KnownDigitalDrcRuleTests(unittest.TestCase):
    """The tap-distance rules are answered, not hidden and not exempted.

    The digital partition's own DRC must be clean -- a single violation of
    any rule turns this red, the tap-distance ones included. The floorplan
    report is composed from the regions' streams and may still list the
    known rules until it is recomposed; nothing else may appear there, so a
    new rule firing on the floorplan cannot hide behind the known ones.
    """

    def test_digital_drc_is_clean(self):
        drc = json.loads(DRC_REPORT.read_text())
        self.assertEqual(drc["status"], "clean")
        self.assertEqual(drc["violation_count"], 0)
        self.assertEqual(drc["rule_counts"], {})
        self.assertEqual(drc["violations"], [])

    def test_floorplan_drc_adds_nothing_to_the_known_rules(self):
        fp = json.loads((LAYOUT_DIR / "floorplan" / "reports" / "floorplan.drc.json").read_text())
        self.assertLessEqual(set(fp["drc"]["rule_counts"]), KNOWN_DIGITAL_DRC_RULES)
        new = fp["new_violations_from_composition"]
        self.assertEqual(new["count"], 0)
        self.assertEqual(new["rule_counts"], {})

    def test_digital_tap_distance_report_measures_within_the_limit(self):
        tap = json.loads((REPORTS_DIR / "tap-distance.json").read_text())
        self.assertNotEqual(tap["verdict"], "fail")
        measured = [r for r in tap["rules"] if r["kind"] == "max_tap_distance"]
        self.assertEqual([r["id"] for r in measured], ["LU.4", "LU.3"])
        for rule in measured:
            self.assertEqual(rule["status"], "pass", rule["id"])
            self.assertLessEqual(rule["max_distance_um"], rule["limit_um"], rule["id"])


class CommittedTreeCarriesNoPdkDiscoveryTests(unittest.TestCase):
    """Tool-free: no tracked report records how this machine found the PDK
    (issue #897) or how its PDK store is provisioned and laid out (#1221)."""

    def test_no_committed_report_carries_pdk_discovery_provenance(self):
        offenders = []

        def walk(node, where):
            if isinstance(node, dict):
                provenance = node.get("provenance")
                pdk = provenance.get("pdk") if isinstance(provenance, dict) else None
                if isinstance(pdk, dict):
                    for key in (
                        "source",
                        "ambiguous_sources",
                        "install",
                        "store_layout",
                    ):
                        if key in pdk:
                            offenders.append(f"{where}: provenance.pdk.{key}")
                for value in node.values():
                    walk(value, where)
            elif isinstance(node, list):
                for value in node:
                    walk(value, where)

        for top in ("design", "layout"):
            for path in sorted((REPO_ROOT / top).rglob("*.json")):
                if ".work" in path.parts:
                    continue
                try:
                    data = json.loads(path.read_text())
                except ValueError:
                    continue
                walk(data, str(path.relative_to(REPO_ROOT)))
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
