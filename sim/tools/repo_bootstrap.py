"""Shared `sys.path` bootstrap for repository entry-point scripts (#520).

This is the one module allowed to mutate `sys.path`; see "Import convention"
in sim/README.md. An entry-point script that may be run directly cannot
import a root-level helper before the root is importable, so it executes this
file by path, relative to its own `__file__`:

    runpy.run_path(str(REPO_ROOT / "sim" / "tools" / "repo_bootstrap.py"),
                   run_name="__repo_bootstrap__")

An ordinary import or run of this file never matches that `run_name`, so it
has no path side effect.
"""

from __future__ import annotations

import sys
from pathlib import Path

#: `run_name` an entry-point script passes to `runpy.run_path` to ask this
#: file to bootstrap `sys.path`.
BOOTSTRAP_RUN_NAME = "__repo_bootstrap__"

__all__ = ["BOOTSTRAP_RUN_NAME", "bootstrap_repo_root"]


def bootstrap_repo_root() -> str:
    """Put the repository root on `sys.path` exactly once; return it.

    The root is derived from this file's own location (`<root>/sim/tools/
    repo_bootstrap.py`), never from the working directory.
    """
    root = str(Path(__file__).resolve().parents[2])
    if root not in sys.path:
        sys.path.insert(0, root)
    return root


if __name__ == BOOTSTRAP_RUN_NAME:
    bootstrap_repo_root()
