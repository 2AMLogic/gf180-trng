"""Deck composition and ngspice execution for one PVT point (one or more
seeded runs, for stochastic testbenches)."""

from __future__ import annotations

import functools
import math
import os
import re
import shutil
import signal
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import startup
from .corners import PvtPoint
from .pdk import Pdk
from .testbench import (
    Testbench,
    run_artifact_names,
    validate_artifact_namespace,
    validate_seed_ownership,
    write_input_snapshots,
)

NGSPICE = "ngspice"
DEFAULT_TIMEOUT_S = 300

# Grace period the OS-level watchdog (see `timeout_bin`) gives ngspice to
# exit after its initial SIGTERM before escalating to an unblockable
# SIGKILL. ngspice does not normally ignore SIGTERM, but a deadlocked run
# (the incident this module guards against) might never reach a point where
# it notices the signal at all -- SIGKILL is what actually guarantees exit.
KILL_GRACE_S = 30

# How far past the OS-level watchdog's own bound (timeout_s + KILL_GRACE_S)
# the in-process guard (`Popen.communicate(timeout=...)`) waits before it
# steps in itself. Purely a fallback margin -- in the common case (this
# harness alive for the whole run, watchdog present) the watchdog always
# fires first and this guard never triggers.
_GUARD_PAD_S = 30

# Exit codes coreutils `timeout(1)` uses when IT terminated the command
# (rather than the command exiting on its own): 124 on a plain SIGTERM
# timeout, 137 (128+SIGKILL) if `--kill-after` had to escalate, and 143
# (128+SIGTERM) if ngspice happened to die from the TERM itself. This is a
# secondary signal only -- see the elapsed-time check next to its use below,
# which is what actually carries the classification: when `--kill-after`
# has to escalate to SIGKILL, `timeout` (by default, non-`--foreground`)
# puts itself in the *same* process group as the command it is watching, so
# the group-wide SIGKILL it sends can also catch `timeout` itself, and this
# process then observes `timeout`'s own exit as "killed by signal 9"
# (returncode -9) rather than one of the codes below.
_WATCHDOG_EXIT_CODES = frozenset({124, 137, 143})

# `print` output for a length-1 vector: "m_vout = 6.9043645202e-01"
# Literal inf/infinity/nan spellings are matched too, but only so they can be
# reported as non-finite (issue #527) -- never accepted as a measurement.
_MEAS_RE = re.compile(
    r"^\s*m_(\w+)\s*=\s*"
    r"([-+]?(?:[0-9.]+(?:[eE][-+]?[0-9]+)?|(?i:inf(?:inity)?|nan)))\s*$"
)
# Fatal-diagnostic policy (issue #498). A run is only "ok" when ngspice exited
# 0 AND every requested measurement parsed AND no line of output *starts with*
# one of these markers. Anchoring at line start (after whitespace) and
# excluding "Warning" keeps ordinary warnings (e.g. "Warning: ...", notes
# mentioning the word "error" mid-line) from failing a run, while still
# catching ngspice's fatal "Error: ..." / "doAnalyses: ..." analysis aborts.
# Two `.meas` diagnostics are NON-fatal and are excluded: ngspice prints
# "Error: measure X when(WHEN) : out of interval" (a crossing that never
# happens) and 'Error: RHS "..." invalid' (a derived .meas whose inputs are
# missing) yet still exits 0 with the other measurements intact; both occur in
# committed evidence. A requested-but-absent measurement is already caught by
# the `missing` check, so these lines add nothing as a failure signal.
_ERROR_RE = re.compile(
    r"^\s*(?!Error:\s+measure\s.*:\s*out of interval)"
    r"(?!Error:\s+RHS\s.*\sinvalid)"
    r"(?:Error|ERROR|Fatal|fatal error|doAnalyses:)",
    re.MULTILINE,
)


class NgspiceMissing(RuntimeError):
    pass


@functools.lru_cache(maxsize=1)
def timeout_bin() -> str | None:
    """Locate the coreutils ``timeout(1)`` watchdog, or ``None`` if absent.

    ``timeout(1)`` is what makes the per-run bound survive this harness
    process itself being killed: it runs as ngspice's direct parent -- a
    *sibling* of this Python process in the process tree, not a descendant
    of it -- so if this harness is SIGKILLed mid-run (the actual failure
    mode behind the incident this module guards against: the harness's own
    Python process died, orphaning ``ngspice`` to init with nothing left to
    enforce any bound), ``timeout(1)`` is simply reparented to init/systemd
    right alongside it and keeps running its own alarm regardless -- it
    still fires and kills ``ngspice`` on schedule. ``subprocess.run(...,
    timeout=...)``'s enforcement, by contrast, lives entirely inside this
    interpreter and dies with it.

    macOS ships no ``timeout`` by default; Homebrew's ``coreutils`` package
    installs the same tool as ``gtimeout`` (to avoid clobbering a BSD tool
    of the same name), so both spellings are tried.
    """
    for name in ("timeout", "gtimeout"):
        exe = shutil.which(name)
        if exe:
            return exe
    return None


def _kill_process_group(pid: int) -> None:
    """Best-effort SIGKILL of ``pid``'s whole process group.

    Only meaningful when the process was started with
    ``start_new_session=True`` (so its pgid is its own pid, not this
    interpreter's) -- otherwise this would signal every process this
    harness itself belongs to. Swallows the case where the group is
    already gone (it may have exited on its own between the timeout firing
    and this call).
    """
    try:
        pgid = os.getpgid(pid)
    except ProcessLookupError:
        return
    try:
        os.killpg(pgid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def ngspice_command(deck_path: Path, watchdog: str | None, timeout_s: int) -> list[str]:
    """The one place the ngspice batch command line is built.

    Both launch paths (OS watchdog and the no-``timeout(1)`` fallback) use
    it, so they enforce the same start-up policy (:mod:`harness.startup`:
    ``-n`` plus a pinned ``SPICE_SCRIPTS`` environment, applied by
    :func:`harness.startup.environment` at spawn time).
    """
    base = [NGSPICE, *startup.batch_flags(), str(deck_path)]
    if watchdog is None:
        return base
    return [watchdog, f"--kill-after={KILL_GRACE_S}s", f"{timeout_s}s", *base]


def ngspice_version() -> str:
    exe = shutil.which(NGSPICE)
    if not exe:
        raise NgspiceMissing(
            "ngspice not found on PATH.\n"
            "  macOS:  brew install ngspice\n"
            "  Debian: apt-get install ngspice"
        )
    out = subprocess.run(
        [exe, "--version"], capture_output=True, text=True, check=False
    ).stdout
    for line in out.splitlines():
        if "ngspice-" in line:
            return line.strip().lstrip("* ").strip()
    return out.strip().splitlines()[0] if out.strip() else "unknown"


def _analysis_context(tb: Testbench, point: PvtPoint) -> dict[str, float]:
    """Python-side substitution values for ``tb.json``'s ``analyses`` lines.

    ``compose_deck`` inserts each ``analyses`` entry as an *interactive*
    control-block command (``dc``/``meas``/...), not a native ``.dc``/
    ``.meas`` card -- and ngspice's interactive commands do not evaluate
    ``.param``-defined symbols in a numeric-argument position: ``dc vd 0
    vdd_val 0.01`` and ``dc vd 0 {vdd_val} 0.01`` (curly-brace and bare-token
    substitution both tried) fail identically with ``Error: Bad syntax!``
    against ngspice-47. A testbench whose sweep bounds or comparison
    thresholds must track the PVT point's own supply -- anything voltage-swept
    beyond a single hardcoded nominal point -- has no ngspice-side way to
    reference ``vdd_val`` in these lines. This substitutes the numbers in
    Python instead, before the deck is written, via ``str.format(**context)``
    on each ``analyses`` entry: an entry containing e.g. ``{vdd_val}`` gets the
    literal numeric value substituted textually, so ngspice only ever sees a
    plain number. ``vdd_val``/``vdd_nom``/``temp_c`` mirror the ``.param``
    values set above; ``vdd_half`` covers the common mid-supply comparison
    point (e.g. a CMOS inverter/gate switching threshold measurement).
    """
    return {
        "vdd_val": point.vdd,
        "vdd_nom": tb.nominal_supply_v,
        "vdd_half": point.vdd / 2.0,
        "temp_c": point.temp_c,
    }


def compose_deck(
    tb: Testbench,
    pdk: Pdk,
    point: PvtPoint,
    seed: int | None = None,
    snapshot_dir: Path | None = None,
) -> str:
    """Build the complete, self-contained ngspice deck for one PVT point.

    ``seed`` -- when given -- is emitted as ``.option seed=<seed>`` ahead of
    the model include. It governs the netlist-parameter draws (device
    mismatch, Monte Carlo skew) and the control-language random functions.
    It does **not** govern ``trnoise()`` sources: on the measured ngspice-46
    build their white noise comes from a generator seeded from the process
    id at start-up, and no tested seed or start-up control changes that
    (``sim/tool-experiments/2026-10-11-ngspice-trnoise-seed-replay/``,
    DR-0031). Required by the harness for any testbench whose
    ``analysis_type`` is stochastic.

    ``snapshot_dir`` -- when given and ``tb`` carries bytes captured at load --
    makes the deck include the frozen snapshots in that directory (see
    :func:`testbench.write_input_snapshots`) instead of the live working-tree
    files, so every corner of an invocation consumes identical SPICE inputs.
    A hand-built ``tb`` without captured bytes falls back to the live paths.
    """
    if seed is not None:
        validate_seed_ownership(tb)
    dut_include = tb.design_netlist
    fragment_include = tb.netlist
    if snapshot_dir is not None:
        if tb.design_netlist is not None and tb.dut_snapshot_name:
            dut_include = snapshot_dir / tb.dut_snapshot_name
        if tb.fragment_snapshot_name:
            fragment_include = snapshot_dir / tb.fragment_snapshot_name
    lines: list[str] = [
        f"* {tb.slug} @ {point.corner_id} -- GENERATED by sim/harness, do not edit",
        f"* corner={point.corner.name} ({point.corner.description})",
        f"* temp={point.temp_c} C  vdd={point.vdd} V  pdk={pdk.variant}@{pdk.version}",
        "",
        "* ---- PVT parameters -------------------------------------------------",
        f".param vdd_nom={tb.nominal_supply_v!r}",
        f".param vdd_val={point.vdd!r}",
        f".param temp_c={point.temp_c!r}",
    ]
    for key, value in tb.params.items():
        lines.append(f".param {key}={value}")

    lines += [
        "",
        "* ---- gf180mcu models ------------------------------------------------",
        f'.include "{pdk.design_include}"',
    ]
    if seed is not None:
        lines.append(f".option seed={seed}")
    # Design-switch overrides (e.g. sw_stat_mismatch=1) must come AFTER the
    # design.ngspice include above, or its own defaults win instead.
    for key, value in tb.design_params.items():
        lines.append(f".param {key}={value}")
    if tb.extra_lib_sections:
        # A section like "statistical" is a self-contained, mismatch-enabled
        # replacement for the plain per-family corner sections (it redefines
        # the same subckts with extra mismatch params) -- ngspice silently
        # *ignores* a second definition of the same subckt, so loading both
        # would leave the mismatch-enabled model shadowed by the plain one.
        # tb.json's "corners" still selects the PVT grid's process-corner
        # axis for bookkeeping (the record's corner.process field); only the
        # library sections actually `.lib`-included are overridden here.
        for section in tb.extra_lib_sections:
            lines.append(f'.lib "{pdk.model_lib}" {section}')
    else:
        for section in point.corner.sections:
            lines.append(f'.lib "{pdk.model_lib}" {section}')

    lines += [
        "",
        f".temp {point.temp_c!r}",
    ]
    for option in tb.options:
        lines.append(f".options {option}")

    if tb.design_netlist is not None:
        lines += [
            "",
            "* ---- device under test (schematic-derived, design/netlist.py) -------",
            f'.include "{dut_include}"',
        ]

    lines += [
        "",
        "* ---- testbench ------------------------------------------------------",
        f'.include "{fragment_include}"',
        "",
        "* ---- measurement ----------------------------------------------------",
        ".control",
        "set numdgt=10",
        "set noaskquit",
    ]
    analysis_context = _analysis_context(tb, point)
    lines += [f"  {analysis.format(**analysis_context)}" for analysis in tb.analyses]
    for name, expr in tb.measure.items():
        lines.append(f"  let m_{name} = {expr}")
    for name in tb.measure:
        lines.append(f"  print m_{name}")
    lines += [".endc", ".end", ""]
    return "\n".join(lines)


@dataclass
class RunResult:
    """The outcome of one seeded ngspice invocation at one PVT point."""

    point: PvtPoint
    seed: int | None
    status: str                                   # "ok" | "failed" | "error" | "timeout"
    measurements: dict[str, float] = field(default_factory=dict)
    missing: list[str] = field(default_factory=list)
    # Requested measurements ngspice printed but whose value is not a finite
    # number (overflow such as `1e999`, or a literal inf/nan). Kept apart
    # from `missing` so "absent" and "invalid" stay distinguishable.
    non_finite: list[str] = field(default_factory=list)
    seconds: float = 0.0
    deck_name: str = ""
    log_name: str = ""
    message: str = ""
    # Process id of the launched child (``Popen.pid``) as seen by this
    # harness; 0 when no process was started. Used by
    # :func:`duplicate_realization_problem` (#605).
    pid: int = 0


def _scan_measurements(text: str) -> tuple[dict[str, float], dict[str, str]]:
    """Split printed ``m_<name> = <value>`` lines into finite measurements and
    non-finite ones (name -> the raw printed text).

    ``float()`` does not raise on an out-of-range exponent: ``1e999`` becomes
    ``inf`` silently, so finiteness is checked explicitly rather than relying
    on the regex or on ``ValueError`` (issue #527). When a name is printed
    more than once, the last line wins, whichever bucket it lands in.
    """
    finite: dict[str, float] = {}
    non_finite: dict[str, str] = {}
    for line in text.splitlines():
        match = _MEAS_RE.match(line)
        if not match:
            continue
        name, raw = match.group(1), match.group(2)
        try:
            value = float(raw)
        except ValueError:  # e.g. a bare "." -- not a number at all
            continue
        if math.isfinite(value):
            finite[name] = value
            non_finite.pop(name, None)
        else:
            non_finite[name] = raw
            finite.pop(name, None)
    return finite, non_finite


def _timeout_result(
    point: PvtPoint,
    seed: int | None,
    deck_path: Path,
    log_path: Path,
    elapsed: float,
    timeout_s: int,
    output: str,
    *,
    watchdog_fired: bool,
) -> RunResult:
    """Build the ``RunResult`` + breadcrumb log for a run the timeout killed.

    Used from both the OS-level watchdog path (``timeout(1)``/``gtimeout``
    exited with a code that means *it* killed ngspice) and the in-process
    fallback guard (``Popen.communicate(timeout=...)`` itself expired,
    either because no watchdog binary is on ``PATH`` or because the
    watchdog was somehow stuck too). Either way, the corner must report as
    killed-by-timeout rather than as a generic ngspice failure -- see
    ``sim/README.md`` and issue #83.
    """
    via = "timeout(1)/gtimeout" if watchdog_fired else "harness in-process guard"
    message = (
        f"ngspice timed out: no result after {elapsed:.1f}s "
        f"(bound {timeout_s}s + {KILL_GRACE_S}s kill-grace), killed by {via} "
        f"via process-group SIGKILL; deck {deck_path.name}"
    )
    log_path.write_text(
        f"TIMEOUT after {elapsed:.1f}s (bound {timeout_s}s, killed by {via})\n"
        f"deck: {deck_path.name}\n\n{output}"
    )
    return RunResult(
        point=point,
        seed=seed,
        status="timeout",
        seconds=elapsed,
        deck_name=deck_path.name,
        log_name=log_path.name,
        message=message,
    )


def validate_timeout_s(timeout_s: object) -> int:
    """Return ``timeout_s`` if it is a strictly positive integer, else raise.

    coreutils ``timeout(1)`` treats a zero duration as "no timeout", so a
    zero bound would silently disable the independent OS-level watchdog
    that survives this harness dying (#83); a negative bound is simply
    invalid. Both are rejected up front, before anything is created or
    launched, rather than being replaced by a default or treated as
    unbounded.
    """
    if isinstance(timeout_s, bool) or not isinstance(timeout_s, int) or timeout_s <= 0:
        raise ValueError(
            f"timeout_s must be a positive integer number of seconds (got {timeout_s!r}); "
            "a zero or negative bound would disable the per-run watchdog"
        )
    return timeout_s


def _stage_run(
    tb: Testbench,
    pdk: Pdk,
    point: PvtPoint,
    workdir: Path,
    *,
    seed: int | None,
    run_index: int,
    startup_snapshot: startup.Snapshot | None,
) -> tuple[Path, Path]:
    """Materialize input snapshots, startup script, and composed deck in ``workdir``."""
    workdir.mkdir(parents=True, exist_ok=True)
    deck_name, log_name = run_artifact_names(point.corner_id, seed, run_index)
    deck_path = workdir / deck_name
    log_path = workdir / log_name
    # Freeze the SPICE inputs captured at load into the corner's own
    # directory and compose the deck against those copies, never the
    # working-tree originals (which may change between corner launches).
    write_input_snapshots(tb, workdir)
    # Likewise the ngspice start-up script: the bytes captured once by the
    # caller before its first launch (captured here only for a direct caller
    # that did not pass one), served to the child as SPICE_SCRIPTS=workdir.
    if startup_snapshot is None:
        startup_snapshot = startup.capture()
    startup.write_snapshot(startup_snapshot, workdir)
    deck_path.write_text(compose_deck(tb, pdk, point, seed=seed, snapshot_dir=workdir))
    return deck_path, log_path


def _execute_ngspice(
    deck_path: Path,
    log_path: Path,
    workdir: Path,
    point: PvtPoint,
    seed: int | None,
    timeout_s: int,
) -> tuple[str, int, float, int] | RunResult:
    """Run ngspice under the dual OS-watchdog / in-process timeout guard.

    Writes ``log_path`` and returns ``(output, returncode, elapsed, pid)`` on
    normal exit, or returns a timeout :class:`RunResult` if either guard fires.
    """
    watchdog = timeout_bin()
    cmd = ngspice_command(deck_path, watchdog, timeout_s)
    if watchdog is not None:
        # This harness process may die before the watchdog's own bound
        # elapses; pad the in-process guard well past it so the watchdog is
        # given the chance to act first, and this guard is only a fallback
        # for the (harness-alive) case where the watchdog is somehow stuck.
        guard_s = timeout_s + KILL_GRACE_S + _GUARD_PAD_S
    else:
        # No coreutils timeout(1)/gtimeout on PATH: fall back to the
        # in-process guard alone. It cannot survive this harness process
        # itself dying (see issue #83) -- `--check-env` warns about this.
        guard_s = timeout_s

    started = time.monotonic()
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=workdir,
            env=startup.environment(scripts_dir=workdir.resolve()),
            start_new_session=True,
        )
    except FileNotFoundError as exc:
        raise NgspiceMissing(str(exc)) from exc

    try:
        stdout, stderr = proc.communicate(timeout=guard_s)
        returncode = proc.returncode
    except subprocess.TimeoutExpired:
        # The in-process guard itself expired -- kill the whole process
        # group (the watchdog too, if present) rather than trust anything
        # further to exit on its own.
        elapsed = time.monotonic() - started
        _kill_process_group(proc.pid)
        try:
            stdout, stderr = proc.communicate(timeout=10)
        except subprocess.TimeoutExpired:  # pragma: no cover - defensive only
            stdout, stderr = "", ""
        return _timeout_result(
            point, seed, deck_path, log_path, elapsed, timeout_s,
            (stdout or "") + "\n" + (stderr or ""), watchdog_fired=False,
        )

    output = stdout + "\n" + stderr
    elapsed = time.monotonic() - started

    # The watchdog enforced the bound itself -- communicate() returned
    # normally (no TimeoutExpired) because the wrapped process already
    # exited, not because ngspice finished on its own. Detected primarily
    # by elapsed time (robust regardless of exactly which process the
    # watchdog's own exit status reflects -- see `_WATCHDOG_EXIT_CODES`
    # above), with the known exit codes as a fast-path/secondary signal.
    if watchdog is not None and (
        returncode in _WATCHDOG_EXIT_CODES or elapsed >= timeout_s
    ):
        return _timeout_result(
            point, seed, deck_path, log_path, elapsed, timeout_s, output,
            watchdog_fired=True,
        )

    log_path.write_text(output)
    return output, returncode, elapsed, proc.pid


def _classify_run(
    tb: Testbench,
    point: PvtPoint,
    seed: int | None,
    deck_path: Path,
    log_path: Path,
    output: str,
    returncode: int,
    elapsed: float,
    pid: int,
) -> RunResult:
    """Classify a completed ngspice log into a :class:`RunResult`."""
    measurements, invalid = _scan_measurements(output)
    # A requested value that is present but non-finite is invalid, not
    # absent: it fails the run under its own reason (issue #527).
    non_finite = [name for name in tb.measure if name in invalid]
    missing = [
        name for name in tb.measure
        if name not in measurements and name not in invalid
    ]

    first_error = next(
        (line.strip() for line in output.splitlines() if _ERROR_RE.match(line)), ""
    )

    if missing or non_finite or returncode != 0 or first_error:
        # Parsed (finite) measurements and the raw log are kept in the failed
        # result so the evidence stays available for diagnosis; the raw log
        # also keeps any non-finite text exactly as ngspice printed it.
        parts = []
        if returncode != 0:
            parts.append(f"ngspice exit {returncode}")
        if first_error:
            parts.append(first_error)
        if non_finite:
            parts.append(
                f"non-finite measurements: {', '.join(non_finite)} ("
                + ", ".join(f"{name} = {invalid[name]}" for name in non_finite)
                + ")"
            )
        if missing:
            parts.append(
                "no measurements parsed" if not measurements and not non_finite
                else f"missing measurements: {', '.join(missing)}"
            )
        return RunResult(
            point=point,
            seed=seed,
            status="failed",
            measurements=measurements,
            missing=missing,
            non_finite=non_finite,
            seconds=elapsed,
            deck_name=deck_path.name,
            log_name=log_path.name,
            message="; ".join(parts),
            pid=pid,
        )

    return RunResult(
        point=point,
        seed=seed,
        status="ok",
        measurements=measurements,
        seconds=elapsed,
        deck_name=deck_path.name,
        log_name=log_path.name,
        pid=pid,
    )


def run_one(
    tb: Testbench,
    pdk: Pdk,
    point: PvtPoint,
    workdir: Path,
    seed: int | None = None,
    run_index: int = 0,
    timeout_s: int = DEFAULT_TIMEOUT_S,
    startup_snapshot: startup.Snapshot | None = None,
) -> RunResult:
    """Simulate one (PVT point, seed) pair. Never raises for sim failure.

    ``workdir`` holds both the generated deck and the raw ngspice log --
    it is the eventual ``sim/records/raw/<record-stem>/`` directory (or a
    scratch directory for a ``--no-write`` run).

    The ngspice invocation is bounded by ``timeout_s`` two ways at once
    (see issue #83, filed after a hung ngspice ran ~4.5h undetected because
    the harness process that launched it had itself been killed):

    - An OS-level watchdog (``timeout(1)``/``gtimeout``, see
      :func:`timeout_bin`) wraps the ngspice invocation directly. It runs
      as ngspice's parent, independent of this Python process staying
      alive, so it still fires even if this harness is itself killed
      mid-run.
    - ``Popen.communicate(timeout=...)`` is a secondary, in-process guard
      for the common case (harness alive for the whole run), padded past
      the watchdog's own bound so the watchdog gets first chance to act.

    Both the ngspice invocation and (when present) the watchdog wrapping it
    run in a fresh process session (``start_new_session=True``), so a kill
    -- whether the watchdog's own default group-kill or this function's
    :func:`_kill_process_group` fallback -- reaches every descendant, not
    just the direct child.

    Raises ``ValueError`` (before creating ``workdir`` or spawning anything)
    if ``timeout_s`` is not a strictly positive integer; see
    :func:`validate_timeout_s`.
    """
    validate_timeout_s(timeout_s)
    validate_artifact_namespace(tb, [(point.corner_id, seed, run_index)])
    deck_path, log_path = _stage_run(
        tb, pdk, point, workdir,
        seed=seed, run_index=run_index, startup_snapshot=startup_snapshot,
    )
    executed = _execute_ngspice(deck_path, log_path, workdir, point, seed, timeout_s)
    if isinstance(executed, RunResult):
        return executed
    output, returncode, elapsed, pid = executed
    return _classify_run(
        tb, point, seed, deck_path, log_path, output, returncode, elapsed, pid,
    )


def duplicate_realization_problem(tb: Testbench, results: list[RunResult]) -> str:
    """Why a multi-seed ``tran-noise`` point may hold duplicated noise, or "".

    On the measured ngspice-46 build ``trnoise`` is seeded from the process
    id, not ``.option seed`` (DR-0031), so runs that share a process id (one
    container or PID namespace per run) would replay one realization under N
    distinct seeds. Two cheap checks, applied to the completed runs of one
    PVT point:

    - two runs recorded the same child process id; or
    - two runs have bit-identical values for every requested measurement.

    This guards against duplication only; it does not establish statistical
    independence between runs.
    """
    if tb.analysis_type != "tran-noise":
        return ""
    ok = [r for r in results if r.status == "ok"]
    if len(ok) < 2:
        return ""
    problems: list[str] = []
    by_pid: dict[int, list[int | None]] = {}
    for r in ok:
        if r.pid:
            by_pid.setdefault(r.pid, []).append(r.seed)
    for pid, seeds in by_pid.items():
        if len(seeds) > 1:
            problems.append(
                f"seeds {', '.join(str(s) for s in seeds)} ran as the same process id {pid}"
            )
    by_values: dict[tuple, list[int | None]] = {}
    for r in ok:
        key = tuple(r.measurements.get(name) for name in tb.measure)
        if tb.measure and all(v is not None for v in key):
            by_values.setdefault(key, []).append(r.seed)
    for seeds in by_values.values():
        if len(seeds) > 1:
            problems.append(
                f"seeds {', '.join(str(s) for s in seeds)} have bit-identical measurements"
            )
    if not problems:
        return ""
    return (
        "possible duplicated trnoise realizations (" + "; ".join(problems) + "); "
        "trnoise is seeded from the process id, not the seed (DR-0031)"
    )


def plan_runs(tb: Testbench, seeds: list[int] | None) -> list[tuple[int | None, int]]:
    """The ``(seed, run_index)`` pairs one PVT point needs.

    This is where the "no seed, no evidence" rule from ``sim/README.md`` is
    enforced, together with the rule that every seed is distinct, so that
    both the serial (:func:`run_point`) and the parallel (``run_corners.py
    -j``) execution paths inherit them from one place.
    """
    if not tb.stochastic:
        return [(None, 0)]
    validate_seed_ownership(tb)
    if not seeds:
        raise ValueError(
            f"{tb.slug}: stochastic testbench (analysis_type={tb.analysis_type!r}) "
            "requires at least one seed -- sim/README.md: 'no seed, no evidence'"
        )
    # Each seed labels one run; report.py summarizes the per-seed values as
    # a sample (mean, stdev), so a repeated seed would count the seeded draws
    # of one realization twice. Reject rather than deduplicate, so the
    # requested and executed sample counts never silently differ. Distinct
    # seeds do not by themselves make trnoise() realizations distinct (they
    # differ because each run is a separate ngspice process; DR-0031), and
    # nothing here establishes statistical independence between runs.
    repeated = _repeated(seeds)
    if repeated:
        raise ValueError(
            f"{tb.slug}: duplicate seed(s) {', '.join(str(s) for s in repeated)} -- "
            "each stochastic run needs a distinct seed; a repeated seed would count "
            "the same realization twice"
        )
    return [(seed, i) for i, seed in enumerate(seeds)]


def _repeated(values: list) -> list:
    """Values that occur more than once, in first-occurrence order."""
    seen: set = set()
    repeated: list = []
    for value in values:
        if value in seen and value not in repeated:
            repeated.append(value)
        seen.add(value)
    return repeated


def run_point(
    tb: Testbench,
    pdk: Pdk,
    point: PvtPoint,
    workdir: Path,
    seeds: list[int] | None,
    timeout_s: int = DEFAULT_TIMEOUT_S,
    startup_snapshot: startup.Snapshot | None = None,
) -> list[RunResult]:
    """Run every seed (or the single deterministic run) for one PVT point."""
    validate_timeout_s(timeout_s)
    if startup_snapshot is None:
        startup_snapshot = startup.capture()
    return [
        run_one(
            tb, pdk, point, workdir, seed=seed, run_index=index, timeout_s=timeout_s,
            startup_snapshot=startup_snapshot,
        )
        for seed, index in plan_runs(tb, seeds)
    ]
