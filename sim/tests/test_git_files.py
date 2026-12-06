import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.append(str(Path(__file__).resolve().parents[2]))

from sim.tests._temp_git_repo import TempGitRepoCase  # noqa: E402
from sim.tools import _git_files  # noqa: E402


class TrackedFiles(TempGitRepoCase):
    def setUp(self) -> None:
        super().setUp()
        self.init_repo()
        self.write_file("a.sh", "")
        self.write_file("d/b.py", "")
        self.git("add", "-A")

    def test_lists_all_tracked(self) -> None:
        self.assertEqual(sorted(_git_files.tracked_files(self.repo)),
                         ["a.sh", "d/b.py"])

    def test_pathspec_restricts(self) -> None:
        self.assertEqual(_git_files.tracked_files(self.repo, "*.sh"),
                         ["a.sh"])

    def test_not_a_repository_raises_git_error(self) -> None:
        with tempfile.TemporaryDirectory() as bare:
            with self.assertRaises(_git_files.GitError) as ctx:
                _git_files.tracked_files(Path(bare).resolve())
        self.assertIn("failed (exit", str(ctx.exception))

    def test_missing_git_raises_git_error(self) -> None:
        with mock.patch.object(_git_files.subprocess, "run",
                               side_effect=FileNotFoundError("git")):
            with self.assertRaises(_git_files.GitError) as ctx:
                _git_files.tracked_files(self.repo)
        self.assertIn("cannot run git", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
