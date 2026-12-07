#!/usr/bin/env python3
"""Every sim tool with a ``--check`` mode must have a stated enforcement path.

``check:spec`` in package.json is a hand-maintained chain of ``--check`` tools;
a tool left out of it silently stops being enforced (issues #400, #405, #432).
This test enumerates the entry-point scripts in ``sim/tools/`` (``_``-prefixed
modules are shared helpers, not tools), finds the ones that offer a ``--check``
option -- declared in the script, or reached through a shared CLI front end in
``_power_cli.py`` (the power tools since issue #837, the ``klt sim`` request
tools since issue #1193) -- and requires each to be either

(a) invoked by a ``check:*`` script in package.json, or
(b) listed in ``UNWIRED_ALLOWLIST`` below with a one-line reason.

It also requires allowlist entries to stay truthful (the tool still defines
``--check`` and is still not wired), and that the check list the CI workflow
runs -- ``sim/check.sh ci`` (#1000), the one place the step list is written --
only invokes ``npm run`` entry points that exist in package.json. Stdlib only.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = REPO_ROOT / "sim" / "tools"
PACKAGE = REPO_ROOT / "package.json"
CI_YML = REPO_ROOT / ".github" / "workflows" / "ci.yml"

# Tools with a --check mode that deliberately are NOT in a check:* script.
# tool file name -> why it is safe to leave out.
UNWIRED_ALLOWLIST = {
    "fs_sf_capture.py": (
        "only the `run` subcommand needs ngspice/PDK; `emit --check` is offline and its drift comparison "
        "is exercised by test_committed_requests_match_grid in test_fs_sf_capture.py"
    ),
    "supply_ripple.py": (
        "only the `run` subcommand needs ngspice/PDK; `emit --check` is offline and is run via "
        "cmd_emit(check=True) by test_supply_ripple.py"
    ),
    "raw_min_entropy_estimate.py": (
        "derives from committed sim/records (no ngspice/PDK needed); --check is run by "
        "test_check_flag_passes in test_raw_min_entropy_estimate.py, which skips if the "
        "sampler-array-digitize records are absent"
    ),
    "unused_names.py": (
        "enforced by the `lint` script (`python3 -m sim.tools.unused_names --check`), which "
        "check:ci runs first; it is a source linter, not a spec/evidence gate"
    ),
    "pathload_guard.py": (
        "enforced by the `lint` script (`python3 -m sim.tools.pathload_guard --check`), "
        "which check:ci runs first; it is a source linter, not a spec/evidence gate"
    ),
    "workflow_yaml_guard.py": (
        "enforced by the `lint` script (`python3 -m sim.tools.workflow_yaml_guard --check`), "
        "which check:ci runs first; it is a source linter, not a spec/evidence gate"
    ),
    "testimport_guard.py": (
        "enforced by the `lint` script (`python3 -m sim.tools.testimport_guard --check`), "
        "which check:ci runs first; it is an import-reachability guard for sim/tests, not a "
        "spec/evidence gate"
    ),
    "verify_markdown_links.py": (
        "enforced by the `lint` script (`python3 -m sim.tools.verify_markdown_links --check`), "
        "which check:ci runs first; it is a documentation link guard, not a spec/evidence gate"
    ),
    "starved_hot_corner.py": (
        "only the `run` subcommand needs the batch fleet; `emit --check` is offline and its drift "
        "comparison is exercised by test_committed_request_matches_grid in test_starved_hot_corner.py"
    ),
    "mc_yield_campaign.py": (
        "only the `run-set` subcommand submits to the batch fleet; `emit --check` is offline and its "
        "drift comparison is exercised by test_emit_check_clean in test_mc_yield_campaign.py"
    ),
    "power_switch.py": (
        "only the `run` subcommand needs the batch fleet; `emit --check` is offline and is run via "
        "cmd_emit(check=True) by test_power_switch.py"
    ),
    "power_switch_decay.py": (
        "only the `run` subcommand needs the batch fleet; `emit --check` is offline and is run via "
        "cmd_emit(check=True) by test_power_switch_decay.py"
    ),
    "power_retention.py": (
        "only the `run` subcommand needs the batch fleet; `emit --check` is offline and is run via "
        "cmd_emit(check=True) by test_power_retention.py"
    ),
    "liveness_sampler_power.py": (
        "only the `run` subcommand needs ngspice/PDK; `emit --check` is offline and is run via "
        "cmd_emit(check=True) by test_liveness_sampler_power.py"
    ),
}

# `add_argument("--check"` / `add_argument(\n "--check"`; prose mentions of
# --check (docstrings, --check-env subprocess calls) do not match.
CHECK_ARG = re.compile(r"""add_argument\(\s*["']--check["']""")
# A tool whose parser lives in _power_cli.py still has `emit --check`: a power
# tool through `main`, a klt sim request tool through `request_main` (#1193).
CHECK_DELEGATED = re.compile(r"""_(?:pc|power_cli)\.(?:main|request_main)\(""")


def defines_check(source: str) -> bool:
    return bool(CHECK_ARG.search(source) or CHECK_DELEGATED.search(source))


def check_tools(tools_dir: Path = TOOLS_DIR) -> set[str]:
    """Entry-point scripts offering --check. `_`-prefixed modules are shared
    helper layers imported by the tools, never run directly, so the --check
    they declare is attributed to the tools that delegate to them."""
    return {p.name for p in tools_dir.glob("*.py")
            if not p.name.startswith("_") and defines_check(p.read_text())}


def wired_tools(scripts: dict[str, str]) -> set[str]:
    """Names of sim/tools scripts invoked by any ``check:*`` package script,
    or by either group of sim/check.sh -- the single check list (#1000) that
    both chains now call."""
    found: set[str] = set()
    for name, cmd in scripts.items():
        if name.startswith("check:"):
            found.update(re.findall(r"sim/tools/([\w-]+\.py)", cmd))
    check_script = REPO_ROOT / "sim" / "check.sh"
    if check_script.is_file():
        found.update(re.findall(r"sim/tools/([\w-]+\.py)", check_script.read_text()))
    return found


def unaccounted(tools: set[str], wired: set[str], allowlist: dict[str, str]) -> list[str]:
    return sorted(tools - wired - set(allowlist))


class CheckModeWiring(unittest.TestCase):
    def setUp(self) -> None:
        self.scripts = json.loads(PACKAGE.read_text())["scripts"]

    def test_heuristic_finds_known_tools(self) -> None:
        tools = check_tools()
        self.assertIn("power_rollup.py", tools)  # wired
        self.assertIn("supply_ripple.py", tools)  # `emit --check` via _power_cli.py (request_main)
        self.assertIn("starved_hot_corner.py", tools)  # request_main, a tool without `analyze`
        self.assertIn("power_switch.py", tools)  # `emit --check` via _power_cli.py (main)
        self.assertNotIn("corner_sanity_check.py", tools)  # only mentions --check-env
        self.assertNotIn("_power_cli.py", tools)  # a shared helper, not a tool

    def test_every_check_tool_is_wired_or_allowlisted(self) -> None:
        missing = unaccounted(check_tools(), wired_tools(self.scripts), UNWIRED_ALLOWLIST)
        self.assertEqual(
            missing,
            [],
            "sim tools define --check but are neither run by a check:* script in "
            "package.json nor listed in UNWIRED_ALLOWLIST (with a reason) in this file",
        )

    def test_unwired_tool_is_detected(self) -> None:
        # The guard itself: a hypothetical new --check tool must be reported.
        src = 'p.add_argument(\n    "--check", action="store_true")\n'
        self.assertTrue(defines_check(src))
        self.assertTrue(defines_check("return _pc.main(argv, doc=__doc__)\n"))
        self.assertTrue(defines_check("return _pc.request_main(argv, doc=__doc__)\n"))
        self.assertFalse(defines_check("# mentions --check in prose only\n"))
        self.assertEqual(unaccounted({"new_tool.py"}, wired_tools(self.scripts), UNWIRED_ALLOWLIST), ["new_tool.py"])

    def test_allowlist_is_not_stale(self) -> None:
        tools, wired = check_tools(), wired_tools(self.scripts)
        for name, reason in UNWIRED_ALLOWLIST.items():
            self.assertTrue(reason.strip(), f"{name}: allowlist entry needs a reason")
            self.assertIn(name, tools, f"{name}: no longer defines --check; drop it from the allowlist")
            self.assertNotIn(name, wired, f"{name}: now wired in package.json; drop it from the allowlist")

    def test_ci_runs_the_check_list_script(self) -> None:
        """ci.yml runs the single check list, and that list stays real.

        sim/check.sh (#1000) is the one place the step list is written; the
        workflow calls it instead of enumerating steps. So the wiring guard
        moves with it: ci.yml must run `sim/check.sh ci`, and every
        `npm run <name>` either group of the script invokes must exist in
        package.json -- a step renamed or dropped from package.json while the
        list still calls it fails here.
        """
        ci = CI_YML.read_text()
        self.assertRegex(ci, r"(?m)^\s+sim/check\.sh ci$", "ci.yml must run the check list through sim/check.sh ci")
        script = (REPO_ROOT / "sim" / "check.sh").read_text()
        # every step the list runs through an npm entry point: the banners are
        # written as step "npm run <name>" (see step() in sim/check.sh)
        referenced = set(re.findall(r'step "npm run ([\w:-]+)"', script))
        self.assertTrue(referenced)
        for name in sorted(referenced):
            self.assertIn(name, self.scripts, f"sim/check.sh runs `npm run {name}` but package.json lacks it")


if __name__ == "__main__":
    unittest.main()
