#!/usr/bin/env python3
"""Unit tests for `layout/_klt.py`.

Two helpers are covered. `_run_klt()`'s subprocess plumbing -- specifically
the `FlowError` raised when a `klt ... --format json` invocation's
stdout/stderr is non-empty but does not parse as JSON (issue #196) -- and
`_ensure_openroad_reachable()`'s three provisioning branches (issue #892,
which moved that helper here out of byte-identical copies in
`layout/digital/build.py` and `layout/digital/gen_sdf.py`).

Both sets run against mocked `subprocess.run` / `shutil.which`, so they need
neither `klt`, `openroad`, `docker` nor an installed PDK -- the point is the
*error message construction* and the branch logic, not a live tool run.
`layout/tests/test_verify.py` follows the identical no-tool-needed pattern
for `layout/verify.py`.

Motivation (#196): before this change, a `json.JSONDecodeError` discarded
the raw pre-strip stdout/stderr once it decided the output was unparseable,
so a real occurrence in CI (an unhandled `KeyError('area')` traceback from a
klayout-tools bug, printed to stderr in place of the documented `{"error":
...}` envelope) surfaced only as "emitted unparseable JSON: Expecting value:
line 1 column 1 (char 0)" -- true, but not diagnosable without reproducing
the failure from scratch. The fix echoes a bounded prefix of the offending
raw output into the `FlowError` message instead.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from layout._klt import (  # noqa: E402
    FlowError,
    _ensure_openroad_reachable,
    _run_klt,
    committed_pdk_provenance,
)


def _completed(*, stdout: str = "", stderr: str = "", returncode: int = 0):
    return subprocess.CompletedProcess(
        args=["klt"], returncode=returncode, stdout=stdout, stderr=stderr
    )


class UnparseableJsonMessageTests(unittest.TestCase):
    """`_run_klt()` must surface *what* failed to parse, not just that
    parsing failed -- the #196 traceback-vs-stray-log-line distinction."""

    def test_traceback_on_stderr_is_echoed_in_the_error(self):
        traceback_text = (
            "Traceback (most recent call last):\n"
            '  File "run_synthesize.py", line 572, in run_synthesize\n'
            "    \"area_um2\": module_stats[\"area\"],\n"
            "KeyError: 'area'\n"
        )
        with mock.patch(
            "subprocess.run",
            return_value=_completed(stderr=traceback_text, returncode=1),
        ):
            with self.assertRaises(FlowError) as ctx:
                _run_klt(["synthesize", "request.json"])
        message = str(ctx.exception)
        self.assertIn("emitted unparseable JSON", message)
        self.assertIn("Traceback (most recent call last):", message)
        self.assertIn("KeyError: 'area'", message)

    def test_long_raw_output_is_truncated_not_dropped(self):
        long_stdout = "x" * 5000
        with mock.patch(
            "subprocess.run", return_value=_completed(stdout=long_stdout)
        ):
            with self.assertRaises(FlowError) as ctx:
                _run_klt(["synthesize", "request.json"])
        message = str(ctx.exception)
        self.assertIn("x" * 2000, message)
        self.assertNotIn("x" * 2001, message)
        self.assertIn("truncated", message)

    def test_empty_output_still_reports_no_output_not_a_parse_error(self):
        """Unaffected sibling path: still distinct from the unparseable-JSON
        message this change touches."""
        with mock.patch(
            "subprocess.run", return_value=_completed(returncode=3)
        ):
            with self.assertRaises(FlowError) as ctx:
                _run_klt(["synthesize", "request.json"])
        message = str(ctx.exception)
        self.assertIn("produced no output", message)
        self.assertNotIn("unparseable JSON", message)


def _which(**installed: str):
    """Return a `shutil.which` stand-in that only knows `installed`.

    `_ensure_openroad_reachable()` asks for exactly two names (`openroad`,
    then `docker`); anything not named here answers "not installed".
    """

    def which(name, *args, **kwargs):
        return installed.get(name)

    return which


class EnsureOpenroadReachableTests(unittest.TestCase):
    """`_ensure_openroad_reachable()`'s three branches (#892).

    This is the one copy `layout/digital/build.py` and
    `layout/digital/gen_sdf.py` both call, and its documented contract is
    that it mutates `os.environ["PATH"]` process-wide. So every test here
    restores the entry `PATH` and removes any shim directory the helper
    created -- no `openroad`, `docker`, or PDK install needed, matching the
    no-tool pattern the `_run_klt()` tests above use.
    """

    def setUp(self):
        self._entry_path = os.environ["PATH"]
        self._shim_dirs = []

    def tearDown(self):
        os.environ["PATH"] = self._entry_path
        for shim_dir in self._shim_dirs:
            # Only delete what the helper created; a mis-registered entry
            # must survive to be reported, not be rmtree'd silently (#915).
            if shim_dir.name.startswith("klt-openroad-shim-"):
                shutil.rmtree(shim_dir, ignore_errors=True)

    def test_native_openroad_wins_and_leaves_path_untouched(self):
        """A real local install always wins -- no shim, no `$PATH` edit."""
        with mock.patch(
            "shutil.which", _which(openroad="/usr/local/bin/openroad",
                                   docker="/usr/bin/docker")
        ):
            self.assertEqual(_ensure_openroad_reachable(), [])
        self.assertEqual(os.environ["PATH"], self._entry_path)

    def test_neither_openroad_nor_docker_reports_one_reason(self):
        with mock.patch("shutil.which", _which()):
            reasons = _ensure_openroad_reachable()
        self.assertEqual(len(reasons), 1)
        self.assertIn("openroad is not on PATH", reasons[0])
        self.assertIn("docker is not on PATH either", reasons[0])
        self.assertIn("layout/digital/README.md", reasons[0])
        self.assertEqual(os.environ["PATH"], self._entry_path)

    def test_docker_only_prepends_a_shim_pointed_at_openroad_docker_sh(self):
        with mock.patch("shutil.which", _which(docker="/usr/bin/docker")):
            self.assertEqual(_ensure_openroad_reachable(), [])

        entries = os.environ["PATH"].split(os.pathsep)
        shim_dir = Path(entries[0])
        self._shim_dirs.append(shim_dir)

        # Prepended, and nothing else about `$PATH` disturbed.
        self.assertEqual(entries[1:], self._entry_path.split(os.pathsep))
        self.assertTrue(shim_dir.name.startswith("klt-openroad-shim-"))

        shim = shim_dir / "openroad"
        self.assertTrue(shim.is_symlink())
        self.assertEqual(
            shim.readlink(), REPO_ROOT / "layout" / "openroad_docker.sh"
        )


class CommittedPdkProvenanceTests(unittest.TestCase):
    """Issue #897: one path-scoped strip of machine-local PDK discovery.

    Issue #1221: the same strip covers the install-local store evidence klt
    >= 0.10.0 adds (`install`, `store_layout`), which no helper test could
    cover before those keys existed.
    """

    def _payload(self):
        return {
            "reference_generation": {"source": "keep-me"},
            "provenance": {
                "klt_version": "0.9.2",
                "pdk": {
                    "name": "gf180mcuD",
                    "version": "open_pdks abc",
                    "source": "search root: ~/.ciel",
                    "ambiguous_sources": ["search root: ~/.volare"],
                },
            },
        }

    def test_drops_both_keys_and_keeps_the_rest(self):
        view = committed_pdk_provenance(self._payload())
        self.assertEqual(
            view["provenance"]["pdk"],
            {"name": "gf180mcuD", "version": "open_pdks abc"},
        )
        self.assertEqual(view["provenance"]["klt_version"], "0.9.2")

    def test_does_not_mutate_the_input(self):
        payload = self._payload()
        committed_pdk_provenance(payload)
        self.assertEqual(
            set(payload["provenance"]["pdk"]),
            {"name", "version", "source", "ambiguous_sources"},
        )

    def test_is_path_scoped_not_a_key_filter(self):
        view = committed_pdk_provenance(self._payload())
        self.assertEqual(view["reference_generation"], {"source": "keep-me"})

    def test_absent_or_non_dict_provenance_is_left_alone(self):
        self.assertEqual(committed_pdk_provenance({}), {})
        for provenance in (None, "x", []):
            payload = {"provenance": provenance}
            self.assertEqual(committed_pdk_provenance(payload), payload)
        for pdk in (None, "x"):
            payload = {"provenance": {"pdk": pdk}}
            self.assertEqual(committed_pdk_provenance(payload), payload)

    def test_pdk_without_the_keys_is_unchanged(self):
        payload = {"provenance": {"pdk": {"name": "n"}}}
        self.assertEqual(committed_pdk_provenance(payload), payload)


def _marked_install(other_machine: bool = False) -> dict:
    """`provenance.pdk.install` as klt 0.10.0 writes it beside a PDK store
    marker (`.pdk-store.json`): what placed the install, and when *that
    machine* fetched it."""
    return {
        "sha256": "3" * 63 + ("4" if other_machine else "3"),
        "version": "open_pdks-1.0.0",
        "via": "ciel" if other_machine else "artifact-broker",
        "synced": "2026-12-02T09:41:07Z" if other_machine else "2026-11-23T07:17:56Z",
    }


def _store_payload(pdk: dict) -> dict:
    """A report whose `provenance.pdk` is `pdk`, beside fields that must
    survive the filter untouched."""
    return {
        "schema_version": 1,
        "install": "not under provenance.pdk",
        "reference_generation": {"store_layout": "not under provenance.pdk"},
        "provenance": {
            "klt_version": "0.10.0",
            "klayout_version": "0.30.10",
            "pdk": dict(pdk),
            "deck": {"name": "gf180mcu", "content_hash": "sha256:deck"},
            "input": {"content_hash": "sha256:input"},
        },
    }


#: The PDK identity every committed view below must keep. The hosts that
#: verify against it differ only in what surrounds it: a klt too old to emit
#: the store keys, klt 0.10.0 with no store marker (what a `ciel enable`
#: runner produces), and klt 0.10.0 beside a marker.
_PDK_IDENTITY = {"name": "gf180mcuD", "version": "open_pdks-1.0.0"}


class CommittedPdkProvenanceStoreEvidenceTests(unittest.TestCase):
    """Issue #1221: `install` and `store_layout` describe the machine's PDK
    store, not the PDK that was verified against."""

    def test_marked_and_markerless_stores_commit_the_same_view(self):
        views = [
            committed_pdk_provenance(_store_payload(pdk))
            for pdk in (
                dict(_PDK_IDENTITY),
                {**_PDK_IDENTITY, "install": None, "store_layout": "manager_family"},
                {
                    **_PDK_IDENTITY,
                    "install": _marked_install(),
                    "store_layout": "manager_family",
                },
                {
                    **_PDK_IDENTITY,
                    "source": "search root: ~/.ciel",
                    "install": _marked_install(),
                    "store_layout": "manager_family",
                },
            )
        ]
        for view in views[1:]:
            self.assertEqual(views[0], view)

    def test_another_machines_install_facts_do_not_reach_the_view(self):
        """`synced` is when the generating machine fetched the PDK, so two
        hosts that verified the identical PDK disagree on it by construction."""
        here = committed_pdk_provenance(
            _store_payload({**_PDK_IDENTITY, "install": _marked_install()})
        )
        there = committed_pdk_provenance(
            _store_payload({**_PDK_IDENTITY, "install": _marked_install(True)})
        )
        self.assertEqual(here, there)

    def test_store_layouts_commit_the_same_view(self):
        views = [
            committed_pdk_provenance(
                _store_payload({**_PDK_IDENTITY, "store_layout": layout})
            )
            for layout in ("manager_family", "legacy_manager", "flat", None)
        ]
        for view in views[1:]:
            self.assertEqual(views[0], view)

    def test_the_committed_view_keeps_pdk_identity_and_the_rest(self):
        view = committed_pdk_provenance(
            _store_payload(
                {
                    **_PDK_IDENTITY,
                    "install": _marked_install(),
                    "store_layout": "manager_family",
                }
            )
        )
        self.assertEqual(view["provenance"]["pdk"], _PDK_IDENTITY)
        self.assertEqual(view["provenance"]["klt_version"], "0.10.0")
        self.assertEqual(view["provenance"]["klayout_version"], "0.30.10")
        self.assertEqual(
            view["provenance"]["deck"],
            {"name": "gf180mcu", "content_hash": "sha256:deck"},
        )
        self.assertEqual(view["provenance"]["input"], {"content_hash": "sha256:input"})

    def test_a_changed_pdk_version_still_differs(self):
        a = committed_pdk_provenance(
            _store_payload({**_PDK_IDENTITY, "install": _marked_install()})
        )
        b = committed_pdk_provenance(
            _store_payload(
                {**_PDK_IDENTITY, "version": "open_pdks-2.0.0", "install": None}
            )
        )
        self.assertNotEqual(a, b)

    def test_is_path_scoped_for_the_store_keys_too(self):
        payload = _store_payload(
            {**_PDK_IDENTITY, "install": _marked_install(), "store_layout": "flat"}
        )
        view = committed_pdk_provenance(payload)
        self.assertEqual(view["install"], "not under provenance.pdk")
        self.assertEqual(
            view["reference_generation"], {"store_layout": "not under provenance.pdk"}
        )

    def test_does_not_mutate_the_input(self):
        payload = _store_payload(
            {**_PDK_IDENTITY, "install": _marked_install(), "store_layout": "flat"}
        )
        committed_pdk_provenance(payload)
        self.assertEqual(
            payload["provenance"]["pdk"],
            {
                **_PDK_IDENTITY,
                "install": _marked_install(),
                "store_layout": "flat",
            },
        )


if __name__ == "__main__":
    unittest.main()
