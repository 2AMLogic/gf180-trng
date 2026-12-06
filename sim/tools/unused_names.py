#!/usr/bin/env python3
"""Conservative unused-name check for `npm run lint` (#494).

Dead imports and dead simple locals kept coming back (#127, #129, #228,
#259, #478). The harness has no install step, so a third-party linter is not
an option; this is a deliberately narrow, standard-library-only checker
built on `ast` (locations, suppression, `__all__`, supported assignment
forms) and `symtable` (lexical-block ownership and reference information).

Reported:

  F401  an imported alias that is not referenced in its lexical block (or,
        for a binding that closures can capture, in any closure below it)
  F841  a simple named target of `Assign` / `AnnAssign` inside a function
        that is assigned but never read in that block or a child closure
  RUF100 an explicit `# noqa: F401` / `# noqa: F841` token that never
        suppressed a finding anywhere in its file (#908) -- a suppression
        that drops nothing is dead weight that silently widens this hole.
        Blanket `# noqa` and codes this checker does not evaluate are
        never judged -- including `F401` in an `__init__.py`, where no
        import is evaluated, so a re-export there may carry the token.
        One exception is a lexical block that directly calls exec /
        eval / globals / locals / vars: neither code is evaluated
        there, yet its explicit `F401` / `F841` tokens are still
        judged -- the block yields no findings, so a token can never
        be consulted, and is reported rather than silently trusted
        (in an `__init__.py`, the `F401` half stays unjudged, as
        above).
  TRNG001 a class or function defined after the final module-level
        `if __name__ == "__main__":` guard (#930) -- invisible to direct
        execution (`python3 file.py`) while still collected under import.
        Never suppressible: no `# noqa` form is consulted, and the code is
        deliberately absent from the RUF100-judged set.

Not reported (outside the supported contract, so never a finding):

  None of these contexts consults a `# noqa` token except the last
  bullet, which is the suppression mechanism itself. On the first
  four, an explicit `F401` / `F841` token suppresses nothing and is
  itself RUF100-judged (the `__init__.py` `F401` carve-out above
  excepted); on the last, the token is consulted exactly when it
  drops a finding, and RUF100-judged when it drops none.

  * `from ... import *`, `__future__` imports, imports in `__init__.py`,
    and any name beginning with `_`
  * module imports named by a module-level literal `__all__`
  * tuple/list destructuring, loop targets, `with ... as`, exception
    targets, pattern bindings, assignment expressions
  * a whole lexical block that directly calls exec / eval / globals /
    locals / vars (other blocks are still checked)
  * a statement carrying `# noqa`, `# noqa: F401` or `# noqa: F841`
    (as relevant) on one of its physical lines

A syntax error, or an AST / symbol-table block that cannot be matched
unambiguously, is a checker failure (exit 2) with file and line context --
never a silent skip. Findings exit 1; a clean tree exits 0.

A second, independent guard (#520) scans every git-tracked `*.py` file
(outside the tooling trees in EXCLUDED_PARTS) for `sys.path.insert` calls:

  SYSPATH  a `sys.path.insert(...)` call in a file that is neither the
           shared bootstrap (`sim/tools/repo_bootstrap.py`) nor in
           SYS_PATH_INSERT_ALLOWLIST, or an allowlisted file that no longer
           contains one (stale entry). Remove the entry when you migrate
           the file; the allowlist can only shrink.

Unused-name inputs are the git-tracked `*.py` files under design/, layout/,
signoff/ and sim/. Usage:

  python3 -m sim.tools.unused_names --check
"""

from __future__ import annotations

import argparse
import ast
import io
import re
import symtable
import sys
import tokenize
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator

sys.path.insert(0, str(Path(__file__).resolve().parent))

import _git_files  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]

SCAN_DIRS = ("design", "layout", "signoff", "sim")
# Defensive: tracked files that live in tooling / environment trees.
EXCLUDED_PARTS = frozenset(
    {".loom", ".claude", ".agents", ".venv", "venv", "node_modules",
     "site-packages", "__pycache__"}
)

#: The one file allowed to mutate `sys.path` (see sim/import-convention.md).
BOOTSTRAP_HELPER = "sim/tools/repo_bootstrap.py"

#: Files that still carry an ad-hoc `sys.path.insert` call (baseline at
#: #520). Migrate a file, then delete its line here; stale entries fail.
SYS_PATH_INSERT_ALLOWLIST = frozenset({
    "design/conditioner/area_estimate.py",
    "design/digital_power_estimate.py",
    "design/health_test/ring_liveness.py",
    "design/interface/trng_interface.py",
    "design/netlist.py",
    "design/synth.py",
    "design/trng_top/trng_top.py",
    "layout/blocks/combiner_sampler/build.py",
    "layout/cells/_mos_row.py",
    "layout/cells/_ro_nand2_shapes.py",
    "layout/cells/_ro_stage_shapes.py",
    "layout/cells/power_switch/build.py",
    "layout/cells/ro_buf/build.py",
    "layout/cells/ro_nand2/build.py",
    "layout/cells/ro_nand2_ring2/build.py",
    "layout/cells/ro_stage/build.py",
    "layout/cells/ro_stage_ring2/build.py",
    "layout/cells/sampler_dff/build.py",
    "layout/cells/xor2/build.py",
    "layout/digital/build.py",
    "layout/digital/gen_sdf.py",
    "layout/digital/lvs.py",
    "layout/digital/tap_distance.py",
    "layout/floorplan/area_model.py",
    "layout/floorplan/erc_supply.py",
    "layout/floorplan/floorplan.py",
    "layout/floorplan/interregion.py",
    "layout/pex/build.py",
    "layout/rings/ro_ring11/build.py",
    "layout/rings/ro_ring11_ring2/build.py",
    "layout/testcells/build.py",
    "layout/tests/test_block_geometry.py",
    "layout/tests/test_build_cli.py",
    "layout/tests/test_digital_build_checks.py",
    "layout/tests/test_digital_lvs_reference.py",
    "layout/tests/test_digital_physical_only.py",
    "layout/tests/test_digital_reports.py",
    "layout/tests/test_digital_tap_distance.py",
    "layout/tests/test_floorplan_erc.py",
    "layout/tests/test_floorplan_expansion.py",
    "layout/tests/test_floorplan_netlist.py",
    "layout/tests/test_floorplan_stages.py",
    "layout/tests/test_gdsii.py",
    "layout/tests/test_gen_sdf.py",
    "layout/tests/test_interregion.py",
    "layout/tests/test_klt.py",
    "layout/tests/test_mos_row.py",
    "layout/tests/test_pex_fullchip.py",
    "layout/tests/test_pex_port_resolution.py",
    "layout/tests/test_power_switch_layout.py",
    "layout/tests/test_spice_text.py",
    "layout/tests/test_synth.py",
    "layout/tests/test_tap_distance_ci_wiring.py",
    "layout/tests/test_tool_gate.py",
    "layout/tests/test_verify.py",
    "layout/verify.py",
    "signoff/publish_combiner_sampler_pex.py",
    "signoff/publish_common.py",
    "signoff/publish_item6.py",
    "signoff/publish_item7.py",
    "signoff/publish_item7_analog.py",
    "sim/run_corners.py",
    "sim/tb/combiner-sampler-pex/build_dut.py",
    "sim/tb/conditioned-stream-battery/run_battery.py",
    "sim/tb/conditioner-crc32/run_demo.py",
    "sim/tb/digital-power-by-block/run_by_block.py",
    "sim/tb/digital-sta-power/activity.py",
    "sim/tb/digital-sta-power/activity_power.py",
    "sim/tb/digital-sta-power/max_transition_probe.py",
    "sim/tb/digital-sta-power/run_sta.py",
    "sim/tb/digital-sta-power/sdc_treatment_probe.py",
    "sim/tb/health-test-fault-injection/run_demo.py",
    "sim/tb/interface-regfile/run_demo.py",
    "sim/tb/ring-liveness-fault-injection/run_demo.py",
    "sim/tb/ro-ring11-pex/build_dut.py",
    "sim/tb/smoke-trng-top/run_demo.py",
    "sim/tb/trng-top-post-route/activity_workloads.py",
    "sim/tb/trng-top-post-route/model_probe.py",
    "sim/tb/trng-top-post-route/post_route_tb.py",
    "sim/tb/trng-top-post-route/run_demo.py",
    "sim/tb/trng-top-post-route/scenarios.py",
    "sim/tests/test_active_power_breakdown.py",
    "sim/tests/test_activity.py",
    "sim/tests/test_activity_power_characterization.py",
    "sim/tests/test_analog_characterization_summary.py",
    "sim/tests/test_array_coupling_variants.py",
    "sim/tests/test_array_liveness_tap_phase_variants.py",
    "sim/tests/test_array_sizing.py",
    "sim/tests/test_characterize.py",
    "sim/tests/test_chipalooza_table_consistency.py",
    "sim/tests/test_cli.py",
    "sim/tests/test_combiner_sampler_pex.py",
    "sim/tests/test_conditioner.py",
    "sim/tests/test_corner_sanity_check.py",
    "sim/tests/test_corners.py",
    "sim/tests/test_corpus_counts.py",
    "sim/tests/test_digital_corner_characterization.py",
    "sim/tests/test_digital_supply_ir_drop.py",
    "sim/tests/test_duplicate_realizations.py",
    "sim/tests/test_evidence_store.py",
    "sim/tests/test_fleet_provenance.py",
    "sim/tests/test_fs_sf_capture.py",
    "sim/tests/test_health_test.py",
    "sim/tests/test_higher_rate_options.py",
    "sim/tests/test_interface.py",
    "sim/tests/test_inventory_levers.py",
    "sim/tests/test_jitter_energy_law.py",
    "sim/tests/test_jitter_estimator_calibration_check.py",
    "sim/tests/test_klt_pin_sites.py",
    "sim/tests/test_klt_request.py",
    "sim/tests/test_liveness_sampler_power.py",
    "sim/tests/test_liveness_tap_phase_variants.py",
    "sim/tests/test_max_transition_probe.py",
    "sim/tests/test_mc_yield_campaign.py",
    "sim/tests/test_netlist_export.py",
    "sim/tests/test_pathload.py",
    "sim/tests/test_pdk.py",
    "sim/tests/test_pdk_models.py",
    "sim/tests/test_post_route_scenarios.py",
    "sim/tests/test_power_cli_requests.py",
    "sim/tests/test_power_intent_check.py",
    "sim/tests/test_power_retention.py",
    "sim/tests/test_power_rollups.py",
    "sim/tests/test_power_switch.py",
    "sim/tests/test_power_switch_decay.py",
    "sim/tests/test_raw_min_entropy_estimate.py",
    "sim/tests/test_record_mint.py",
    "sim/tests/test_record_parsing.py",
    "sim/tests/test_reduced_supply_jitter.py",
    "sim/tests/test_report.py",
    "sim/tests/test_report_host_paths.py",
    "sim/tests/test_report_verify.py",
    "sim/tests/test_resistor_network.py",
    "sim/tests/test_ring_liveness.py",
    "sim/tests/test_rtl_equiv.py",
    "sim/tests/test_run_array_liveness_tap_phase.py",
    "sim/tests/test_run_sta_deck_paths.py",
    "sim/tests/test_run_sta_interface_load.py",
    "sim/tests/test_run_sta_klt_envelope.py",
    "sim/tests/test_runner.py",
    "sim/tests/test_sampler_bit_bias_variants.py",
    "sim/tests/test_scenario_cli.py",
    "sim/tests/test_sdc_treatment_probe.py",
    "sim/tests/test_seed_ownership.py",
    "sim/tests/test_spice_continuations.py",
    "sim/tests/test_starved_cell_jitter_energy.py",
    "sim/tests/test_starved_hot_corner.py",
    "sim/tests/test_statistical_battery.py",
    "sim/tests/test_superseded_exclusion.py",
    "sim/tests/test_supply_ripple.py",
    "sim/tests/test_testbench.py",
    "sim/tests/test_testimport_guard.py",
    "sim/tests/test_time_to_first_valid.py",
    "sim/tests/test_tool_gate.py",
    "sim/tests/test_tool_gate_discipline.py",
    "sim/tests/test_trng_top.py",
    "sim/tests/test_unused_names.py",
    "sim/tests/test_verify_artifact_manifests.py",
    "sim/tests/test_verify_evidence_history.py",
    "sim/tests/test_verify_markdown_links.py",
    "sim/tests/test_verify_record_checksums.py",
    "sim/tests/test_vss_trunk_ir_drop.py",
    "sim/tests/test_workflow_yaml_guard.py",
    "sim/tests/test_worst_corner_entropy.py",
    "sim/tools/_power_cli.py",
    "sim/tools/active_power_breakdown.py",
    "sim/tools/activity_power_characterization.py",
    "sim/tools/array_coupling_buffer_variant.py",
    "sim/tools/array_coupling_variants.py",
    "sim/tools/array_liveness_tap_phase_variants.py",
    "sim/tools/array_sizing.py",
    "sim/tools/corner_sanity_check.py",
    "sim/tools/digital_corner_characterization.py",
    "sim/tools/digital_supply_ir_drop.py",
    "sim/tools/fs_sf_capture.py",
    "sim/tools/higher_rate_options.py",
    "sim/tools/inventory_levers.py",
    "sim/tools/jitter_energy_law.py",
    "sim/tools/jitter_estimator_calibration_check.py",
    "sim/tools/klt_pin_sites.py",
    "sim/tools/lint_shell.py",
    "sim/tools/liveness_sampler_power.py",
    "sim/tools/liveness_tap_phase_variants.py",
    "sim/tools/mc_yield_campaign.py",
    "sim/tools/power_intent_check.py",
    "sim/tools/power_retention.py",
    "sim/tools/power_rollup.py",
    "sim/tools/power_switch.py",
    "sim/tools/power_switch_decay.py",
    "sim/tools/raw_min_entropy_estimate.py",
    "sim/tools/run_array_liveness_tap_phase.py",
    "sim/tools/sampler_bit_bias_variants.py",
    "sim/tools/starved_cell_jitter_energy.py",
    "sim/tools/starved_hot_corner.py",
    "sim/tools/supply_ripple.py",
    "sim/tools/time_to_first_valid.py",
    "sim/tools/unused_names.py",
    "sim/tools/verify_artifact_manifests.py",
    "sim/tools/verify_markdown_links.py",
    "sim/tools/verify_record_checksums.py",
    "sim/tools/verify_report_host_paths.py",
    "sim/tools/worst_corner_entropy.py",
})

DYNAMIC_CALLS = frozenset({"exec", "eval", "globals", "locals", "vars"})
_COMP_NAMES = frozenset({"listcomp", "setcomp", "dictcomp", "genexpr", "lambda"})

_FUNC_NODES = (ast.FunctionDef, ast.AsyncFunctionDef)
_COMP_NODES = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
_NOQA = re.compile(r"#\s*noqa\b(?:\s*:\s*(?P<codes>[A-Za-z0-9]+(?:[\s,]+[A-Za-z0-9]+)*))?",
                   re.IGNORECASE)
# The codes this checker emits, and is therefore entitled to judge a noqa
# token by; any other code on a noqa line is foreign to it (E402, SLF001, ...).
_EVALUATED_CODES = frozenset({"F401", "F841"})


class CheckerError(Exception):
    """The checker could not analyse a file (not a finding)."""

    def __init__(self, path: str, line: int, message: str) -> None:
        super().__init__(f"{path}:{line}: checker error: {message}")
        self.path = path
        self.line = line


@dataclass(frozen=True, order=True)
class Finding:
    path: str
    line: int
    col: int
    code: str
    name: str

    def format(self) -> str:
        if self.code == "RUF100":
            return (f"{self.path}:{self.line}:{self.col}: RUF100 stale "
                    f"'# noqa: {self.name}' suppresses nothing")
        if self.code == "TRNG001":
            return (f"{self.path}:{self.line}:{self.col}: TRNG001 "
                    f"'{self.name}' defined after the module-level "
                    f"'__main__' guard")
        what = "imported but unused" if self.code == "F401" else \
            "local variable is assigned to but never used"
        return f"{self.path}:{self.line}:{self.col}: {self.code} '{self.name}' {what}"


# --------------------------------------------------------------------------
# File discovery


def select_files(paths: Iterable[str]) -> list[str]:
    """Filter a tracked-file listing down to the in-scope Python files."""
    out = set()
    for raw in paths:
        parts = Path(raw).parts
        if not parts or parts[0] not in SCAN_DIRS or not raw.endswith(".py"):
            continue
        if EXCLUDED_PARTS.intersection(parts):
            continue
        out.add(Path(raw).as_posix())
    return sorted(out)


def tracked_files(root: Path) -> list[str]:
    try:
        return _git_files.tracked_files(root, *SCAN_DIRS)
    except _git_files.GitError as exc:
        raise SystemExit(f"error: {exc}") from exc


# --------------------------------------------------------------------------
# Scope ownership (AST side)


@dataclass
class _Owned:
    nodes: list[ast.AST]
    defs: list[ast.AST]  # FunctionDef / AsyncFunctionDef / ClassDef
    annotations: list[ast.AST]  # annotation expressions this block evaluates


def _header_nodes(node: ast.AST) -> list[ast.AST]:
    """Parts of a def/class evaluated in the *enclosing* scope."""
    out: list[ast.AST] = list(node.decorator_list)
    if isinstance(node, ast.ClassDef):
        out.extend(node.bases)
        out.extend(k.value for k in node.keywords)
        return out
    a = node.args
    out.extend(a.defaults)
    out.extend(d for d in a.kw_defaults if d is not None)
    for arg in (*a.posonlyargs, *a.args, *a.kwonlyargs, a.vararg, a.kwarg):
        if arg is not None and arg.annotation is not None:
            out.append(arg.annotation)
    if node.returns is not None:
        out.append(node.returns)
    return out


def _annotation_nodes(node: ast.AST) -> list[ast.AST]:
    if isinstance(node, _FUNC_NODES):
        a = node.args
        out = [arg.annotation
               for arg in (*a.posonlyargs, *a.args, *a.kwonlyargs, a.vararg, a.kwarg)
               if arg is not None and arg.annotation is not None]
        if node.returns is not None:
            out.append(node.returns)
        return out
    if isinstance(node, ast.AnnAssign):
        return [node.annotation]
    return []


def _own(roots: Iterable[ast.AST]) -> _Owned:
    """Every node a lexical block owns, not descending into nested blocks."""
    nodes: list[ast.AST] = []
    defs: list[ast.AST] = []
    annotations: list[ast.AST] = []
    stack = list(roots)
    while stack:
        n = stack.pop()
        nodes.append(n)
        annotations.extend(_annotation_nodes(n))
        if isinstance(n, (*_FUNC_NODES, ast.ClassDef)):
            defs.append(n)
            stack.extend(_header_nodes(n))
        elif isinstance(n, ast.Lambda):
            stack.extend(n.args.defaults)
            stack.extend(d for d in n.args.kw_defaults if d is not None)
        elif isinstance(n, _COMP_NODES):
            stack.append(n.generators[0].iter)  # evaluated in the parent
        else:
            stack.extend(ast.iter_child_nodes(n))
    return _Owned(nodes, defs, annotations)


# --------------------------------------------------------------------------
# Scope matching (symtable side)


def _blocks(table: symtable.SymbolTable) -> Iterator[symtable.SymbolTable]:
    """Child function/class blocks, seeing through helper blocks
    (type-parameter / annotation scopes) that newer Pythons interpose."""
    for child in table.get_children():
        kind = child.get_type()
        if kind not in ("function", "class"):
            if kind == "module":
                continue
            yield from _blocks(child)
        elif kind == "function" and child.get_name().strip("<>") in _COMP_NAMES:
            continue
        else:
            yield child


def _match(path: str, table: symtable.SymbolTable,
           defs: list[ast.AST]) -> list[tuple[symtable.SymbolTable, ast.AST]]:
    by_key: dict[tuple[str, str, int], list[symtable.SymbolTable]] = {}
    for child in _blocks(table):
        key = (child.get_name(), child.get_type(), child.get_lineno())
        by_key.setdefault(key, []).append(child)
    nodes: dict[tuple[str, str, int], list[ast.AST]] = {}
    for d in defs:
        kind = "class" if isinstance(d, ast.ClassDef) else "function"
        nodes.setdefault((d.name, kind, d.lineno), []).append(d)
    pairs = []
    for key in sorted(set(by_key) | set(nodes), key=lambda k: (k[2], k[0])):
        tabs, ns = by_key.get(key, []), nodes.get(key, [])
        if len(tabs) != 1 or len(ns) != 1:
            raise CheckerError(
                path, key[2],
                f"cannot match {key[1]} '{key[0]}' to one symbol-table block "
                f"({len(ns)} AST node(s), {len(tabs)} block(s)); refusing to guess")
        pairs.append((tabs[0], ns[0]))
    return pairs


def _used_below(table: symtable.SymbolTable, name: str, module_level: bool) -> bool:
    """Is `name`, bound in `table`, read by a block lexically below it?"""
    for child in table.get_children():
        if name in child.get_identifiers():
            sym = child.lookup(name)
            if sym.is_free():
                return True
            if sym.is_global():
                if module_level and sym.is_referenced():
                    return True
            elif child.get_type() != "class":
                continue  # shadowed: reads below here are not ours
        if _used_below(child, name, module_level):
            return True
    return False


def _target_names(target: ast.AST) -> set[str]:
    return {n.id for n in ast.walk(target)
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}


def _reads(node: ast.AST, bound: frozenset[str]) -> Iterator[str]:
    """Names read in an expression subtree, honouring the comprehension
    and lambda bindings that shadow them."""
    if isinstance(node, ast.Name):
        if isinstance(node.ctx, ast.Load) and node.id not in bound:
            yield node.id
    elif isinstance(node, _COMP_NODES):
        first, *rest = node.generators
        yield from _reads(first.iter, bound)
        inner = bound
        for i, gen in enumerate((first, *rest)):
            inner = inner | _target_names(gen.target)
            if i:
                yield from _reads(gen.iter, inner)
            yield from _reads(gen.target, inner)
            for cond in gen.ifs:
                yield from _reads(cond, inner)
        for part in ((node.key, node.value) if isinstance(node, ast.DictComp)
                     else (node.elt,)):
            yield from _reads(part, inner)
    elif isinstance(node, ast.Lambda):
        a = node.args
        params = {x.arg for x in (*a.posonlyargs, *a.args, *a.kwonlyargs, a.vararg, a.kwarg)
                  if x is not None}
        for d in (*a.defaults, *(d for d in a.kw_defaults if d is not None)):
            yield from _reads(d, bound)
        yield from _reads(node.body, bound | params)
    else:
        for child in ast.iter_child_nodes(node):
            yield from _reads(child, bound)


def _annotation_reads(ann: ast.AST) -> Iterator[str]:
    """Names in an annotation, including quoted (string) annotations."""
    for n in ast.walk(ann):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            yield n.id
        elif isinstance(n, ast.Constant) and isinstance(n.value, str):
            try:
                inner = ast.parse(n.value.strip(), mode="eval")
            except SyntaxError:
                continue
            yield from _annotation_reads(inner)


def _supplementary_reads(owned: _Owned) -> set[str]:
    """Reads symtable does not attribute to the owning block.

    CPython 3.12+ inlines comprehensions into the enclosing block and drops
    their reads from `is_referenced`; with `from __future__ import
    annotations` (and for quoted annotations) annotation reads are not
    recorded at all. The AST supplies both, scope-exactly.
    """
    names: set[str] = set()
    for n in owned.nodes:
        if isinstance(n, _COMP_NODES):
            names.update(_reads(n, frozenset()))
    for ann in owned.annotations:
        names.update(_annotation_reads(ann))
    return names


# --------------------------------------------------------------------------
# Suppression comments


def _noqa_lines(path: str, source: str) -> dict[int, tuple[str | None, int]]:
    """line -> (None (blanket noqa) or the upper-cased code list, column)."""
    out: dict[int, tuple[str | None, int]] = {}
    try:
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type == tokenize.COMMENT:
                m = _NOQA.search(tok.string)
                if m:
                    codes = m.group("codes")
                    out[tok.start[0]] = (codes.upper() if codes else None,
                                         tok.start[1])
    except (tokenize.TokenError, IndentationError) as exc:
        raise CheckerError(path, 1, f"tokenize failed: {exc}") from exc
    return out


def _suppressed(noqa: dict[int, tuple[str | None, int]], first: int, last: int,
                code: str, used: set[tuple[int, str]] | None = None) -> bool:
    hit = False
    # Credit every matching token in the span, not just the first, so a
    # later token on the same statement is not reported stale (#926).
    for line in range(first, last + 1):
        if line in noqa:
            codes = noqa[line][0]
            if codes is None or code in re.split(r"[\s,]+", codes):
                if used is not None and codes is not None:
                    used.add((line, code))
                hit = True
    return hit


# --------------------------------------------------------------------------
# Analysis


def _literal_all(tree: ast.Module) -> set[str]:
    names: set[str] = set()
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign):
            hit = any(isinstance(t, ast.Name) and t.id == "__all__" for t in stmt.targets)
            value = stmt.value
        elif isinstance(stmt, (ast.AnnAssign, ast.AugAssign)):
            hit = isinstance(stmt.target, ast.Name) and stmt.target.id == "__all__"
            value = stmt.value
        else:
            continue
        if hit and isinstance(value, (ast.List, ast.Tuple, ast.Set)):
            names.update(e.value for e in value.elts
                         if isinstance(e, ast.Constant) and isinstance(e.value, str))
    return names


def _has_dynamic_call(nodes: list[ast.AST]) -> bool:
    return any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
               and n.func.id in DYNAMIC_CALLS for n in nodes)


def _after_main_guard(tree: ast.Module) -> list[ast.AST]:
    """Module-level class/function definitions after the final module-level
    `if __name__ == ...` guard (#930): below it they are invisible to direct
    execution while still collected under import. A nested (non-module-level)
    guard is not an anchor, and non-definition statements are not this
    rule's concern."""
    guard = -1
    for i, stmt in enumerate(tree.body):
        if (isinstance(stmt, ast.If) and isinstance(stmt.test, ast.Compare)
                and isinstance(stmt.test.left, ast.Name)
                and stmt.test.left.id == "__name__"):
            guard = i
    if guard < 0:
        return []
    return [s for s in tree.body[guard + 1:]
            if isinstance(s, (*_FUNC_NODES, ast.ClassDef))]


def check_source(source: str, path: str = "<string>") -> list[Finding]:
    """Analyse one module's source; return findings in deterministic order."""
    try:
        tree = ast.parse(source, filename=path)
        top = symtable.symtable(source, path, "exec")
    except SyntaxError as exc:
        raise CheckerError(path, exc.lineno or 1, f"syntax error: {exc.msg}") from exc
    except (ValueError, RecursionError) as exc:
        raise CheckerError(path, 1, f"cannot parse: {exc}") from exc

    noqa = _noqa_lines(path, source)
    used: set[tuple[int, str]] = set()  # (line, code) tokens that dropped a finding
    is_init = Path(path).name == "__init__.py"
    exported = _literal_all(tree)
    # Annotation reads anywhere in the file credit an import in any block:
    # symtable records none of them under `from __future__ import annotations`
    # or for quoted annotations. Conservative (no shadowing analysis).
    annotated = {name for n in ast.walk(tree) for ann in _annotation_nodes(n)
                 for name in _annotation_reads(ann)}
    findings: list[Finding] = []

    def visit(table: symtable.SymbolTable, roots: list[ast.AST], kind: str) -> None:
        owned = _own(roots)
        if not _has_dynamic_call(owned.nodes):
            # `del x` and `x += 1` touch the binding; treat both as uses.
            deleted = {n.id for n in owned.nodes
                       if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Del)}
            deleted.update(n.target.id for n in owned.nodes
                           if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name))
            module_level = kind == "module"
            extra = _supplementary_reads(owned)

            def is_read(name: str) -> bool:
                sym = table.lookup(name)
                return (sym.is_referenced() or name in deleted or name in extra
                        or _used_below(table, name, module_level))

            if not is_init:
                for n in owned.nodes:
                    if isinstance(n, (ast.Import, ast.ImportFrom)):
                        _imports(n, table, module_level, is_read, exported)
            if kind == "function":
                for n in owned.nodes:
                    if isinstance(n, (ast.Assign, ast.AnnAssign)):
                        _assigns(n, table, is_read)
        for child_table, child in _match(path, table, owned.defs):
            child_kind = "class" if isinstance(child, ast.ClassDef) else "function"
            visit(child_table, list(child.body), child_kind)

    def _imports(stmt, table, module_level, is_read, exported) -> None:
        if isinstance(stmt, ast.ImportFrom) and stmt.module == "__future__":
            return
        for alias in stmt.names:
            if alias.name == "*":
                continue
            bound = alias.asname or alias.name.split(".")[0]
            if bound.startswith("_") or (module_level and bound in exported):
                continue
            if bound not in table.get_identifiers():
                raise CheckerError(path, stmt.lineno,
                                   f"import '{bound}' missing from its symbol table")
            sym = table.lookup(bound)
            if ((not module_level and sym.is_global()) or bound in annotated
                    or is_read(bound)):
                continue
            first = getattr(alias, "lineno", stmt.lineno)
            last = getattr(alias, "end_lineno", None) or first
            # Both spans are consulted (no short-circuit) so every matching
            # token is credited as live (#926).
            on_stmt = _suppressed(noqa, stmt.lineno, stmt.lineno, "F401", used)
            on_alias = _suppressed(noqa, first, last, "F401", used)
            if on_stmt or on_alias:
                continue
            findings.append(Finding(path, first, getattr(alias, "col_offset", stmt.col_offset),
                                    "F401", alias.name if not alias.asname else
                                    f"{alias.name} as {alias.asname}"))

    def _assigns(stmt, table, is_read) -> None:
        if isinstance(stmt, ast.Assign):
            targets = [t for t in stmt.targets if isinstance(t, ast.Name)]
        elif stmt.value is not None and isinstance(stmt.target, ast.Name):
            targets = [stmt.target]
        else:
            return
        for tgt in targets:
            if tgt.id.startswith("_"):
                continue
            if tgt.id not in table.get_identifiers():
                raise CheckerError(path, tgt.lineno,
                                   f"local '{tgt.id}' missing from its symbol table")
            sym = table.lookup(tgt.id)
            if (sym.is_global() or sym.is_free() or sym.is_parameter()
                    or sym.is_nonlocal() or is_read(tgt.id)):
                continue
            if _suppressed(noqa, stmt.lineno, stmt.end_lineno or stmt.lineno,
                           "F841", used):
                continue
            findings.append(Finding(path, tgt.lineno, tgt.col_offset, "F841", tgt.id))

    visit(top, list(tree.body), "module")
    # TRNG001 (#930): pure AST structure over module-level statements, so
    # no symtable involvement, and deliberately unsuppressible -- no noqa
    # form is consulted for it anywhere.
    for node in _after_main_guard(tree):
        findings.append(Finding(path, node.lineno, node.col_offset,
                                "TRNG001", node.name))
    # RUF100: an explicit F401/F841 token that never dropped a finding in
    # this file cannot silence anything, so it is dead weight -- report it.
    # A blanket `# noqa` may be covering codes this checker never evaluates,
    # and a foreign code is by definition not ours to judge.
    judged = _EVALUATED_CODES - {"F401"} if is_init else _EVALUATED_CODES
    for line, (codes, col) in sorted(noqa.items()):
        if codes is None:
            continue
        stale = [c for c in dict.fromkeys(re.split(r"[\s,]+", codes))
                 if c in judged and (line, c) not in used]
        if stale:
            findings.append(Finding(path, line, col, "RUF100", ", ".join(stale)))
    return sorted(findings)


def check_files(root: Path, files: Iterable[str]) -> list[Finding]:
    findings: list[Finding] = []
    for rel in files:
        try:
            source = (root / rel).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise CheckerError(rel, 1, f"cannot read: {exc}") from exc
        findings.extend(check_source(source, rel))
    return sorted(findings)


# --------------------------------------------------------------------------
# sys.path.insert guard (#520)


def has_sys_path_insert(source: str, path: str = "<string>") -> bool:
    """Does the module call `sys.path.insert(...)` (AST, not text)?"""
    try:
        tree = ast.parse(source, filename=path)
    except (SyntaxError, ValueError, RecursionError) as exc:
        raise CheckerError(path, getattr(exc, "lineno", None) or 1,
                           f"cannot parse: {exc}") from exc
    for n in ast.walk(tree):
        f = n.func if isinstance(n, ast.Call) else None
        if (isinstance(f, ast.Attribute) and f.attr == "insert"
                and isinstance(f.value, ast.Attribute) and f.value.attr == "path"
                and isinstance(f.value.value, ast.Name) and f.value.value.id == "sys"):
            return True
    return False


def all_tracked_python(root: Path) -> list[str]:
    try:
        tracked = _git_files.tracked_files(root, "*.py")
    except _git_files.GitError as exc:
        raise SystemExit(f"error: {exc}") from exc
    return sorted(p for p in tracked
                  if not EXCLUDED_PARTS.intersection(Path(p).parts))


def check_sys_path_inserts(root: Path, files: Iterable[str],
                           allowlist: frozenset[str] = SYS_PATH_INSERT_ALLOWLIST,
                           helper: str = BOOTSTRAP_HELPER) -> list[str]:
    """Return one message per violation (new call or stale allowlist entry)."""
    files = list(files)
    having: set[str] = set()
    for rel in files:
        try:
            source = (root / rel).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise CheckerError(rel, 1, f"cannot read: {exc}") from exc
        if has_sys_path_insert(source, rel):
            having.add(rel)
    problems = [
        f"{rel}: SYSPATH sys.path.insert outside the bootstrap helper "
        f"({helper}); use the shared bootstrap (sim/import-convention.md)"
        for rel in sorted(having - allowlist - {helper})]
    problems += [
        f"{rel}: SYSPATH stale allowlist entry (no sys.path.insert call "
        f"remains; delete it from SYS_PATH_INSERT_ALLOWLIST)"
        for rel in sorted(allowlist - having)]
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Report unused imports (F401), simple unused function "
                    "locals (F841), stale '# noqa: F401/F841' tokens "
                    "(RUF100), and class/function definitions after the "
                    "module-level '__main__' guard (TRNG001) in tracked "
                    "first-party Python files.")
    ap.add_argument("--check", action="store_true", required=True,
                    help="scan and exit non-zero on findings")
    ap.add_argument("--root", type=Path, default=ROOT,
                    help="repository root (default: this checkout)")
    args = ap.parse_args(argv)

    files = select_files(tracked_files(args.root))
    try:
        findings = check_files(args.root, files)
    except CheckerError as exc:
        print(exc, file=sys.stderr)
        return 2
    try:
        # The baseline allowlist describes this checkout; another --root
        # (a fixture repository) is held to an empty one.
        baseline = (SYS_PATH_INSERT_ALLOWLIST if args.root.resolve() == ROOT
                    else frozenset())
        syspath = check_sys_path_inserts(args.root, all_tracked_python(args.root),
                                         baseline)
    except CheckerError as exc:
        print(exc, file=sys.stderr)
        return 2
    for f in findings:
        print(f.format())
    for msg in syspath:
        print(msg)
    if syspath:
        print(f"unused_names: {len(syspath)} sys.path.insert guard violation(s)",
              file=sys.stderr)
    if findings:
        print(f"unused_names: {len(findings)} finding(s) in {len(files)} file(s)",
              file=sys.stderr)
        return 1
    if syspath:
        return 1
    print(f"unused_names: OK ({len(files)} file(s) scanned)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
