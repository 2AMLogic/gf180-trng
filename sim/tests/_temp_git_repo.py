"""A temporary directory with an isolated Git environment for unittest fixtures."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock


@unittest.skipIf(shutil.which("git") is None, "git is not installed")
class TempGitRepoCase(unittest.TestCase):
    """Call init_repo() when a test needs the temporary directory to be a repo."""

    def setUp(self) -> None:
        super().setUp()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name).resolve()

        # Git invoked by the code under test must also see only the fixture.
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env["GIT_CEILING_DIRECTORIES"] = str(self.repo.parent)
        env["LC_ALL"] = "C"
        env.pop("LANGUAGE", None)
        patcher = mock.patch.dict(os.environ, env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def git(self, *args: str) -> str:
        # Supply a test identity and keep background maintenance from racing cleanup.
        return subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
             "-c", "commit.gpgsign=false", "-c", "gc.auto=0",
             "-c", "maintenance.auto=false", *args],
            cwd=self.repo, check=True, capture_output=True, text=True,
        ).stdout.strip()

    def init_repo(self, branch: str | None = None) -> None:
        args = ["init", "-q"]
        if branch is not None:
            args.extend(["-b", branch])
        self.git(*args)

    def write_file(self, rel: str, data: str | bytes) -> Path:
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data.encode("utf-8") if isinstance(data, str) else data)
        return path

    def commit_all(self, msg: str = "c") -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", msg)
        return self.git("rev-parse", "HEAD")
