"""Tests for sim/tools/verify_record_checksums.py's git-aware half and CLI.

The checksum half is covered through ``harness.report`` in test_report.py.
These cases pin the committed-to-git check (``verify_one`` with a ``tracked``
set from ``git_tracked_raw_files``) and ``main()``'s exit paths, against a
real ``git init`` in a temporary directory -- never the repository's own
records corpus. The module globals REPO_ROOT, SIM_DIR and RECORDS_DIR are
pointed at the temporary repository for the duration of each test.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SIM_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM_DIR))
sys.path.insert(0, str(SIM_DIR / "tools"))

import verify_record_checksums as vrc  # noqa: E402
from harness import report  # noqa: E402

GIT = shutil.which("git")

STEM = "2026-01-01-example-01"


def _record_text(raw_rel: str, files: dict[str, bytes]) -> str:
    lines = ["---", "status: valid", "raw:", f"  path: {raw_rel}", "  files:"]
    for name, data in files.items():
        lines.append(f"    - {name}  sha256:{hashlib.sha256(data).hexdigest()}")
    lines += ["---", "", "# Example record", ""]
    return "\n".join(lines)


@unittest.skipIf(GIT is None, "git is not installed")
class _TempRepoCase(unittest.TestCase):
    """A throwaway git repo laid out as sim/records/ + sim/records/raw/<stem>/."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name).resolve()
        # Keep git from walking up into an enclosing repository and from
        # honouring a GIT_DIR/GIT_WORK_TREE inherited from the caller (e.g. a
        # hook), so every git call below sees only the temporary repo.
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env["GIT_CEILING_DIRECTORIES"] = str(self.repo.parent)
        env["LC_ALL"] = "C"  # git messages asserted below are the untranslated ones
        env.pop("LANGUAGE", None)
        patcher = mock.patch.dict(os.environ, env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

        self.sim = self.repo / "sim"
        self.records = self.sim / "records"
        self.raw_dir = self.records / "raw" / STEM
        self.raw_dir.mkdir(parents=True)
        for name, value in (
            ("REPO_ROOT", self.repo), ("SIM_DIR", self.sim), ("RECORDS_DIR", self.records),
        ):
            old = getattr(vrc, name)
            setattr(vrc, name, value)
            self.addCleanup(setattr, vrc, name, old)

    def git(self, *args: str) -> None:
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.com",
             "-c", "commit.gpgsign=false", *args],
            cwd=self.repo, check=True, capture_output=True, text=True,
        )

    def init_repo(self) -> None:
        self.git("init", "-q")

    def write_record(self, files: dict[str, bytes]) -> Path:
        for name, data in files.items():
            (self.raw_dir / name).write_bytes(data)
        raw_rel = str(self.raw_dir.relative_to(self.repo)) + "/"
        path = self.records / f"{STEM}.md"
        path.write_text(_record_text(raw_rel, files))
        return path

    def run_cli(self, argv: list[str]) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = vrc.main(argv)
        return rc, out.getvalue(), err.getvalue()


class CommittedFileCheckTests(_TempRepoCase):
    FILES = {"deck.cir": b"* deck\n", "out.log": b"result 1.0\n"}

    def test_all_raw_files_committed_verifies(self):
        self.init_repo()
        record = self.write_record(self.FILES)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "record")
        tracked = vrc.git_tracked_raw_files()
        self.assertEqual(
            tracked, {f"sim/records/raw/{STEM}/deck.cir", f"sim/records/raw/{STEM}/out.log"}
        )
        self.assertEqual(vrc.verify_one(record, tracked), [])

    def test_untracked_raw_file_is_reported_not_committed(self):
        self.init_repo()
        record = self.write_record(self.FILES)
        self.git("add", str(record), str(self.raw_dir / "deck.cir"))
        self.git("commit", "-q", "-m", "record without its log")
        problems = vrc.verify_one(record, vrc.git_tracked_raw_files())
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("out.log: not committed", problems[0])
        self.assertIn(f"git add sim/records/raw/{STEM}/out.log", problems[0])

    def test_untracked_raw_file_passes_when_git_check_is_skipped(self):
        """The pair to the case above: the failure is the git half, not checksums."""
        self.init_repo()
        record = self.write_record(self.FILES)
        self.assertEqual(vrc.verify_one(record, None), [])

    def test_staged_but_uncommitted_file_counts_as_tracked(self):
        self.init_repo()
        record = self.write_record(self.FILES)
        self.git("add", "-A")  # staged, no commit yet
        self.assertEqual(vrc.verify_one(record, vrc.git_tracked_raw_files()), [])

    def test_empty_tracked_set_flags_every_raw_file(self):
        """A tracked set that names nothing must not read as "all committed"."""
        self.init_repo()
        record = self.write_record(self.FILES)
        problems = vrc.verify_one(record, set())
        self.assertEqual(sorted(p.split(":", 1)[0] for p in problems), ["deck.cir", "out.log"])

    def test_absolute_paths_in_tracked_set_do_not_satisfy_the_check(self):
        """`tracked` is repo-relative; an absolute path must not match by accident."""
        self.init_repo()
        record = self.write_record({"deck.cir": b"* deck\n"})
        absolute = {str(self.raw_dir / "deck.cir")}
        self.assertEqual(len(vrc.verify_one(record, absolute)), 1)


class GitFailureTests(_TempRepoCase):
    """Without a usable git, the check fails closed and says git is why."""

    def test_outside_a_repository_raises(self):
        # No `git init`: the ceiling stops git finding any enclosing repo.
        with self.assertRaises(vrc.GitTrackingError) as ctx:
            vrc.git_tracked_raw_files()
        self.assertIn("git ls-files", str(ctx.exception))
        self.assertIn("not a git repository", str(ctx.exception).lower())

    def test_git_missing_raises(self):
        self.init_repo()
        with mock.patch.dict(os.environ, {"PATH": str(self.repo / "no-such-bin")}):
            with self.assertRaises(vrc.GitTrackingError) as ctx:
                vrc.git_tracked_raw_files()
        self.assertIn("cannot run git", str(ctx.exception))

    def test_cli_outside_a_repository_exits_2_naming_git(self):
        record = self.write_record({"deck.cir": b"* deck\n"})
        rc, out, err = self.run_cli([str(record)])
        self.assertEqual(rc, 2)
        self.assertIn("cannot check that raw output is committed", err)
        self.assertIn("--no-git", err)
        self.assertNotIn("not committed (git add", err)
        self.assertNotIn("PASS", out)

    def test_cli_outside_a_repository_with_no_git_passes(self):
        record = self.write_record({"deck.cir": b"* deck\n"})
        rc, out, _err = self.run_cli(["--no-git", str(record)])
        self.assertEqual(rc, 0)
        self.assertIn("PASS: 1 record(s) match their raw output.", out)


class MainExitPathTests(_TempRepoCase):
    def setUp(self):
        super().setUp()
        self.init_repo()

    def test_no_records_exits_0(self):
        rc, out, _err = self.run_cli([])
        self.assertEqual(rc, 0)
        self.assertIn("no records to check", out)

    def test_missing_record_path_exits_1(self):
        missing = self.records / "2026-01-01-absent-01.md"
        rc, _out, err = self.run_cli(["--no-git", str(missing)])
        self.assertEqual(rc, 1)
        self.assertIn(f"FAIL {missing}: no such record", err)

    def test_checksum_mismatch_exits_1(self):
        record = self.write_record({"deck.cir": b"* deck\n"})
        self.git("add", "-A")
        (self.raw_dir / "deck.cir").write_bytes(b"* overwritten\n")
        rc, _out, err = self.run_cli([str(record)])
        self.assertEqual(rc, 1)
        self.assertIn("deck.cir: sha256 on disk", err)

    def test_unreadable_record_exits_1(self):
        path = self.records / f"{STEM}.md"
        path.write_bytes(b"---\n\xff\xfe not utf-8\n---\n")
        rc, _out, err = self.run_cli([str(path)])
        self.assertEqual(rc, 1)
        self.assertIn("cannot read record", err)

    def test_uncommitted_raw_file_exits_1(self):
        record = self.write_record({"deck.cir": b"* deck\n"})
        rc, _out, err = self.run_cli([str(record)])
        self.assertEqual(rc, 1)
        self.assertIn("deck.cir: not committed", err)

    def test_clean_committed_record_exits_0(self):
        self.write_record({"deck.cir": b"* deck\n"})
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "record")
        rc, out, err = self.run_cli([])  # default: every record under RECORDS_DIR
        self.assertEqual(rc, 0, err)
        self.assertIn(f"ok   {STEM}.md", out)
        self.assertIn("PASS: 1 record(s) match their committed raw output.", out)


class RawPathContainmentTests(_TempRepoCase):
    """raw.path / raw.files must stay inside the repo's evidence raw root."""

    DATA = b"* deck\n"

    def _record(self, raw_path: str, names: list[str], stem: str = STEM) -> Path:
        lines = ["---", "status: valid", "raw:", f"  path: {raw_path}", "  files:"]
        digest = hashlib.sha256(self.DATA).hexdigest()
        lines += [f"    - {n}  sha256:{digest}" for n in names]
        lines += ["---", "", "# Example", ""]
        path = self.records / f"{stem}.md"
        path.write_text("\n".join(lines))
        return path

    def _outside(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out = Path(tmp.name).resolve()
        (out / "deck.cir").write_bytes(self.DATA)
        return out

    def _assert_rejected(self, record: Path, needle: str) -> None:
        for extra in ([], ["--no-git"]):
            with mock.patch.object(report, "sha256_file") as spy:
                rc, _out, err = self.run_cli([str(record), *extra])
            self.assertEqual(rc, 1, err)
            self.assertIn(needle, err)
            self.assertNotIn("Traceback", err)
            spy.assert_not_called()  # rejected before any artifact is hashed

    def test_valid_record_passes_library_and_cli(self):
        self.init_repo()
        record = self.write_record({"deck.cir": self.DATA})
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "record")
        self.assertEqual(report.verify_record_file(record, self.repo), [])
        rc, _out, err = self.run_cli([str(record)])
        self.assertEqual(rc, 0, err)

    def test_external_absolute_raw_path_fails_without_traceback(self):
        self.init_repo()
        record = self._record(str(self._outside()), ["deck.cir"])
        self._assert_rejected(record, "repository-relative")

    def test_parent_traversal_in_raw_path_fails(self):
        self.init_repo()
        out = self._outside()
        rel = os.path.relpath(out, self.repo)
        self.assertTrue(rel.startswith(".."))
        self._assert_rejected(self._record(rel, ["deck.cir"]), "'..'")

    def test_raw_path_in_repo_but_outside_raw_root_fails(self):
        self.init_repo()
        (self.sim / "other").mkdir()
        (self.sim / "other" / "deck.cir").write_bytes(self.DATA)
        self._assert_rejected(self._record("sim/other", ["deck.cir"]), "evidence raw root")

    def test_parent_traversal_in_file_name_fails(self):
        self.init_repo()
        (self.raw_dir.parent / "deck.cir").write_bytes(self.DATA)
        self._assert_rejected(self._record(f"sim/records/raw/{STEM}", ["../deck.cir"]),
                              "simple file name")

    def test_absolute_file_name_fails(self):
        self.init_repo()
        out = self._outside()
        self._assert_rejected(self._record(f"sim/records/raw/{STEM}", [str(out / "deck.cir")]),
                              "simple file name")

    def test_symlinked_file_escape_fails(self):
        self.init_repo()
        out = self._outside()
        os.symlink(out / "deck.cir", self.raw_dir / "deck.cir")
        self._assert_rejected(self._record(f"sim/records/raw/{STEM}", ["deck.cir"]),
                              "outside the raw directory")

    def test_symlinked_raw_dir_escape_fails(self):
        self.init_repo()
        out = self._outside()
        link = self.raw_dir.parent / "2026-01-01-link-01"
        os.symlink(out, link)
        self._assert_rejected(self._record(f"sim/records/raw/{link.name}", ["deck.cir"]),
                              "outside")

    def test_mixed_records_all_processed_and_exit_1(self):
        self.init_repo()
        good = self.write_record({"deck.cir": self.DATA})
        bad = self._record(str(self._outside()), ["deck.cir"], stem="2026-01-02-bad-01")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "records")
        rc, out, err = self.run_cli([str(bad), str(good)])
        self.assertEqual(rc, 1, err)
        self.assertIn("FAIL 2026-01-02-bad-01.md", err)
        self.assertIn(f"ok   {STEM}.md", out)
        self.assertNotIn("Traceback", err)


class OrphanInventoryTests(_TempRepoCase):
    """Reverse check: tracked raw files that no record cites."""

    def setUp(self):
        super().setUp()
        self.init_repo()

    def commit_all(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x")

    def stray(self, stem="2026-01-09-abandoned-01", name="out.log") -> str:
        d = self.records / "raw" / stem
        d.mkdir(parents=True)
        (d / name).write_bytes(b"abandoned\n")
        return f"sim/records/raw/{stem}/{name}"

    def test_clean_corpus_passes(self):
        self.write_record({"deck.cir": b"* deck\n"})
        self.commit_all()
        rc, out, err = self.run_cli([])
        self.assertEqual(rc, 0, err)
        self.assertIn("PASS: 1 record(s)", out)

    def test_orphan_directory_fails_and_is_named(self):
        self.write_record({"deck.cir": b"* deck\n"})
        rel = self.stray()
        self.commit_all()
        rc, _out, err = self.run_cli([])
        self.assertEqual(rc, 1)
        self.assertIn(rel, err)
        self.assertIn("not listed in any record", err)
        self.assertNotIn(f"FAIL {STEM}.md", err)
        self.assertTrue((self.repo / rel).exists())  # never deleted

    def test_extra_file_in_referenced_directory_fails(self):
        self.write_record({"deck.cir": b"* deck\n"})
        (self.raw_dir / "extra.log").write_bytes(b"x\n")
        self.commit_all()
        rc, _out, err = self.run_cli([])
        self.assertEqual(rc, 1)
        self.assertIn(f"sim/records/raw/{STEM}/extra.log", err)

    def test_untracked_in_progress_directory_passes(self):
        self.write_record({"deck.cir": b"* deck\n"})
        self.commit_all()
        self.stray()  # on disk, never git added
        rc, _out, err = self.run_cli([])
        self.assertEqual(rc, 0, err)

    def test_staged_orphan_fails(self):
        self.write_record({"deck.cir": b"* deck\n"})
        rel = self.stray()
        self.git("add", "-A")
        rc, _out, err = self.run_cli([])
        self.assertEqual(rc, 1)
        self.assertIn(rel, err)

    def test_empty_record_corpus_with_tracked_raw_output_fails(self):
        rel = self.stray()
        self.git("add", "-A")
        rc, out, err = self.run_cli([])
        self.assertEqual(rc, 1)
        self.assertIn(rel, err)
        self.assertNotIn("no records to check", out)

    def test_empty_corpus_without_raw_output_passes(self):
        rc, out, _err = self.run_cli([])
        self.assertEqual(rc, 0)
        self.assertIn("no records to check", out)

    def test_invalid_record_path_does_not_legitimise_tracked_file(self):
        rel = self.stray()
        (self.records / "2026-01-02-bad-01.md").write_text(
            _record_text("sim/records/raw/../../elsewhere/", {"out.log": b"abandoned\n"})
        )
        self.git("add", "-A")
        rc, _out, err = self.run_cli([])
        self.assertEqual(rc, 1)
        self.assertIn(rel, err)

    def test_partial_checks_do_not_claim_inventory_coverage(self):
        record = self.write_record({"deck.cir": b"* deck\n"})
        self.stray()
        self.commit_all()
        for argv in ([str(record)], ["--no-git"]):
            rc, _out, err = self.run_cli(argv)
            self.assertEqual(rc, 0, (argv, err))
        with mock.patch.object(vrc, "_changed_records", return_value=[record]):
            rc, _out, err = self.run_cli(["--changed"])
        self.assertEqual(rc, 0, err)

    def test_git_failure_still_fails_closed_exit_2(self):
        shutil.rmtree(self.repo / ".git")
        rc, _out, err = self.run_cli([])
        self.assertEqual(rc, 2)
        self.assertIn("git", err)


STORED_STEM = "2026-01-02-stored-01"
STORED_FILES = {"deck.cir": b"* deck\n", "out.log": b"result 1.0\n"}


def _manifest_json(files: dict[str, bytes]) -> str:
    import json

    entries = []
    for name, data in files.items():
        sha = hashlib.sha256(data).hexdigest()
        entries.append({
            "sha256": sha, "size": len(data), "kind": "evidence", "name": name,
            "uri": f"artifact:evidence/example__repo/{sha[:2]}/{sha}",
        })
    return json.dumps({"schema_version": 1, "entries": entries}, indent=2)


def _stored_record_text(files: dict[str, bytes], stem: str = STORED_STEM) -> str:
    lines = [
        "---", "status: valid", "", "stored_evidence:",
        f"  manifest: manifests/artifacts/{stem}.manifest.json", "  files:",
    ]
    for name, data in files.items():
        lines.append(f"    - {name}  size:{len(data)}  sha256:{hashlib.sha256(data).hexdigest()}")
    lines += ["---", "", "# Stored record", ""]
    return "\n".join(lines)


class StoredRecordTests(_TempRepoCase):
    """Records whose raw output lives in the artifact store (#686)."""

    def write_stored(self, record_files=None, manifest_files=None) -> Path:
        manifest = self.repo / "manifests" / "artifacts" / f"{STORED_STEM}.manifest.json"
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(_manifest_json(manifest_files or STORED_FILES))
        record = self.records / f"{STORED_STEM}.md"
        record.write_text(_stored_record_text(record_files or STORED_FILES))
        return record

    def test_matching_table_and_manifest_verifies(self):
        self.init_repo()
        record = self.write_stored()
        self.assertEqual(vrc.verify_one(record, set()), [])

    def test_table_manifest_mismatch_fails(self):
        self.init_repo()
        record = self.write_stored(record_files={**STORED_FILES, "out.log": b"result 2.0\n"})
        problems = vrc.verify_one(record, set())
        self.assertTrue(any("not in the manifest" in p for p in problems), problems)
        self.assertTrue(any("not in the table" in p for p in problems), problems)

    def test_stored_record_with_raw_directory_fails(self):
        self.init_repo()
        record = self.write_stored()
        (self.records / "raw" / STORED_STEM).mkdir()
        problems = vrc.verify_one(record, set())
        self.assertTrue(any("raw directory beside it" in p for p in problems), problems)

    def test_missing_manifest_fails(self):
        self.init_repo()
        record = self.write_stored()
        (self.repo / "manifests" / "artifacts" / f"{STORED_STEM}.manifest.json").unlink()
        problems = vrc.verify_one(record, set())
        self.assertTrue(any("cannot read manifest" in p for p in problems), problems)

    def test_manifest_with_non_artifact_uri_fails(self):
        self.init_repo()
        record = self.write_stored()
        path = self.repo / "manifests" / "artifacts" / f"{STORED_STEM}.manifest.json"
        path.write_text(path.read_text().replace("artifact:evidence", "https://x.invalid/evidence"))
        problems = vrc.verify_one(record, set())
        self.assertTrue(any("uri must start with 'artifact:'" in p for p in problems), problems)

    def test_manifest_naming_a_missing_record_fails_the_corpus_run(self):
        self.init_repo()
        record = self.write_stored()
        self.assertEqual(vrc.manifests_without_record(self.records, self.repo / "manifests" / "artifacts"), [])
        record.unlink()
        rc, _out, err = self.run_cli(["--quiet"])
        self.assertEqual(rc, 1)
        self.assertIn(f"{STORED_STEM}.manifest.json", err)

    def test_corpus_run_passes_with_a_stored_record_beside_a_legacy_one(self):
        self.init_repo()
        self.write_record({"deck.cir": b"* d\n"})
        self.write_stored()
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "records")
        rc, out, err = self.run_cli(["--quiet"])
        self.assertEqual(rc, 0, err)
        self.assertIn("PASS: 2 record(s)", out)


class ChangedDiscoveryTests(_TempRepoCase):
    """`--changed` fails closed on bad bases and resolves valid diffs (#362)."""

    def setUp(self):
        super().setUp()
        self.git("init", "-q", "-b", "main")
        (self.records / ".keep").write_text("")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base")

    def test_cli_fails_closed_on_unknown_base(self):
        rc, out, err = self.run_cli(["--changed", "nonexistent-base"])
        self.assertNotEqual(rc, 0)
        self.assertIn("nonexistent-base", err)
        self.assertNotIn("no records to check", out)

    def test_cli_fails_closed_on_missing_base_history(self):
        # A base that names an object this clone does not have.
        rc, out, err = self.run_cli(["--changed", "0123456789abcdef0123456789abcdef01234567"])
        self.assertNotEqual(rc, 0)
        self.assertIn("0123456789abcdef", err)
        self.assertNotIn("no records to check", out)

    def test_cli_fails_closed_on_unrelated_histories(self):
        self.git("checkout", "-q", "--orphan", "other")
        (self.repo / "other.txt").write_text("x\n")  # sim/records stays on disk
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "unrelated")
        rc, out, err = self.run_cli(["--changed", "main"])
        self.assertNotEqual(rc, 0)
        self.assertIn("'main'", err)
        self.assertNotIn("no records to check", out)

    def test_valid_base_with_empty_diff_succeeds(self):
        (self.repo / "README").write_text("not a record\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "no record")
        rc, out, err = self.run_cli(["--changed", "HEAD~1"])
        self.assertEqual(rc, 0, err)
        self.assertIn("no records to check", out)

    def test_valid_base_with_added_record_is_discovered(self):
        rec = self.records / "2026-01-01-x-01.md"
        rec.write_text("# record\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "add record")
        paths = vrc._changed_records("HEAD~1")
        self.assertEqual([p.resolve() for p in paths], [rec.resolve()])


if __name__ == "__main__":
    unittest.main()
