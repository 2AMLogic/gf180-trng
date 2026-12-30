#!/usr/bin/env python3
"""Shared `klt` CLI plumbing for every `layout/` driver script.

`layout/verify.py`, `layout/floorplan/floorplan.py`, and each cell/block/ring
`build.py` all drive the `klt` command line the same way: run it with
`--format json`, read stdout-or-stderr, parse the JSON payload, and raise on
an empty run, unparseable output, or an `{"error": ...}` payload. This module
is the one copy of that boilerplate (issue #137 -- it used to be five
independent, near-byte-identical copies, one per caller).

The same five callers also each defined their own `klt_version()` (report
what `klt` is installed) and `normalise_gds()` (zero the BGNLIB/BGNSTR
timestamp fields `klt gen`/`klt gen-compose` stamp into GDSII, so committed
golden artefacts are byte-comparable across runs -- see
`layout/README.md` and klayout-tools#320); those moved in here too
(issue #156), for the same reason `_run_klt`/`FlowError`/`resolve_pdk` did.

`klt_origin()` (what commit a `klt` install was built from -- `klt --version`
alone cannot tell two builds apart, see its own docstring) is added here
(issue #143, consolidated with `layout/verify.py`'s richer fork in #335):
`design/synth.py` needs the identical provenance record
`layout/reports/environment.json` carries, and this module is where that
kind of shared plumbing belongs.

`_rect()` (issue #215) is the one-line helper that turns a layer/bbox into
`klt draw`'s own wiring-shape JSON dict. `layout/rings/ro_ring11/build.py`,
`layout/rings/ro_ring11_ring2/build.py`, and
`layout/blocks/combiner_sampler/build.py` each defined a byte-identical copy
and already import `_run_klt`/`klt_version`/`normalise_gds`/`resolve_pdk`
from this module, so it moved in alongside them rather than staying a
fourth independent copy.

`_openroad_on_path()`/`_ensure_openroad_reachable()` (issue #892) are the
OpenROAD provisioning fallback: prepend a `$PATH` entry holding an
`openroad` shim pointed at `layout/openroad_docker.sh` when no native
`openroad` is installed but `docker` is. `layout/digital/build.py` and
`layout/digital/gen_sdf.py` each defined a byte-identical copy -- and only
`build.py`'s carried the contract docstring, so the PATH-mutation contract
was documented for one caller and not the other -- while both already
import from this module, so the pair moved in alongside the rest.
`layout/digital/gen_sdf.py` still does not `import build` (a bare `build`
module name risks shadowing one of the many sibling
`layout/{cells,blocks,rings}/<name>/build.py` scripts, see that file's
"Corner and clock" note); importing `layout._klt` is not that import, so
that decision stands unchanged.

`missing_tools()`/`report_missing()` (issue #902) are the klt/PDK
availability gate seven entry points used to hand-roll: four inline copies
(`layout/cells/_build_cli.py`'s `make_pdk_main`, `layout/verify.py`,
`layout/floorplan/floorplan.py`,
`layout/blocks/combiner_sampler/build.py`) and three `_check_environment()`
collectors (`design/synth.py`, `layout/digital/build.py`,
`layout/digital/gen_sdf.py`), each printing its own copy of the two reason
strings -- copies that had already drifted (two skip wordings, one probe
set missing `klt`). `missing_tools()` maps probe *results* to the canonical
reasons, so a caller that probes for values it needs after the gate anyway
(the report headers print them, the generators build with them) probes each
tool exactly once, and a caller that deliberately does not require a tool
simply omits that probe. `report_missing()` owns the print /
`--require-tools`-fail / skip verdict; `hint` carries the two-line skip's
second line where a caller had one. The strings are a contract --
`layout/tests/test_build_cli.py` pins them, committed docs quote them --
and `layout/tests/test_tool_gate.py` pins the verdict text and the order
the reasons come back in.

Not a package member of anything else under `layout/` -- it computes its own
`REPO_ROOT` from its own location (`layout/_klt.py` sits directly under
`layout/`, so one `.parent` up is the repo root) rather than importing a
caller's `REPO_ROOT`, so callers keep resolving their own GDS/report paths
exactly as before.
"""

from __future__ import annotations

import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

#: GDSII record type codes for BGNLIB/BGNSTR, the two records `klt
#: gen`/`klt gen-compose` stamp wall-clock time into.
_BGNLIB = 0x0102
_BGNSTR = 0x0502

#: Asks the `klt` venv's own interpreter what it installed. `importlib.metadata`
#: only sees distributions on the interpreter running it, and `klt` lives in its
#: own pipx/uv venv, so the question has to be asked over there.
_KLT_ORIGIN_PROBE = (
    "import importlib.metadata as m;"
    "print(m.distribution('klayout-tools').read_text('direct_url.json') or '')"
)


class FlowError(Exception):
    """A tool invocation could not produce a verdict at all."""


def resolve_pdk():
    """Resolve the gf180mcu install through the repo's one PDK resolver.

    `sim/harness/pdk.py` is that resolver (its own docstring: "No PDK path is
    ever hardcoded ... Everything resolves through this module"), so the
    layout flow uses it rather than re-implementing discovery and risking a
    DRC/LVS run against a different PDK install than the simulations cite.
    Returns None when no install is found.
    """
    try:
        from sim.harness import pdk as pdk_mod
    except ImportError:  # pragma: no cover - repo layout guarantees this
        return None
    try:
        return pdk_mod.find_pdk()
    except Exception:
        return None


def _run_klt(args: list[str], timeout_s: int = 600) -> dict:
    """Run `klt <args> --format json` from the repo root and parse stdout.

    Every path handed to `klt` is repo-root-relative and the working
    directory is the repo root, so the paths echoed back into the reports
    are stable across machines. `timeout_s` defaults to 600 (the value every
    caller but `layout/floorplan/floorplan.py` used); that caller passes 900
    explicitly, since its own `gen-compose` invocations run over more
    geometry than a single cell/block/ring build.
    """
    argv = ["klt", *args, "--format", "json"]
    done = subprocess.run(
        argv, capture_output=True, text=True, cwd=str(REPO_ROOT), timeout=timeout_s
    )
    # klt writes its success payload to stdout and its `{"error": ...}`
    # payload to stderr, so both streams have to be considered before
    # concluding a run produced nothing at all.
    raw = done.stdout.strip() or done.stderr.strip()
    if not raw:
        raise FlowError(
            f"`{' '.join(argv)}` produced no output (exit {done.returncode})"
        )
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        # Echo a bounded prefix of the offending output so the caller (CI logs
        # included) can see *what* failed to parse, not just that parsing
        # failed -- e.g. a Python traceback from an unhandled exception deep
        # inside `klt` itself starts with "Traceback (most recent call
        # last):", immediately distinguishing a tool crash from a stray log
        # line ahead of the JSON payload. Discovered the hard way (#196): a
        # bare `json.JSONDecodeError` gave no way to tell the two apart
        # without reproducing the failure locally from scratch.
        snippet = raw[:2000] + ("... [truncated]" if len(raw) > 2000 else "")
        raise FlowError(
            f"`{' '.join(argv)}` emitted unparseable JSON: {exc}\n"
            f"raw output (exit {done.returncode}):\n{snippet}"
        ) from exc
    if "error" in payload:
        raise FlowError(f"`{' '.join(argv)}` failed: {payload['error'].get('message')}")
    return payload


def klt_version() -> str | None:
    """Return the installed `klt --version` string, or None if absent."""
    if shutil.which("klt") is None:
        return None
    try:
        done = subprocess.run(
            ["klt", "--version"], capture_output=True, text=True, timeout=60
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return (done.stdout or done.stderr).strip() or None


def _load_klayout():
    """Return the optional KLayout database module, or None if unavailable."""
    try:
        import klayout.db as db  # noqa: PLC0415
    except ImportError:
        return None
    return db


def report_missing_klayout(tool: str, *, require_tools: bool) -> int:
    """Report the missing Python module on stderr and return the CLI exit code."""
    msg = f"{tool}: the `klayout` Python module is not installed"
    if require_tools:
        print(msg, file=sys.stderr)
        return 2
    print(msg + "; skipping", file=sys.stderr)
    return 0


#: The availability gate's two canonical reason strings, written exactly
#: once (issue #902 -- seven entry points used to print their own copies,
#: and the copies had drifted). Contract: `layout/tests/test_build_cli.py`
#: pins them, committed docs quote them.
KLT_MISSING_REASON = "klayout-tools (`klt`) is not on PATH"
PDK_MISSING_REASON = "no gf180mcu PDK install found (see sim/harness/pdk.py)"

#: Sentinel for "this probe was not requested" -- distinct from `None`,
#: which always means "probed and found absent".
_NOT_PROBED = object()


def missing_tools(
    *, klt_version: str | None = _NOT_PROBED, pdk: object = _NOT_PROBED
) -> list[str]:
    """The availability gate's canonical reasons, from probe results.

    Pass each probe's RESULT: `klt_version()`'s return and `resolve_pdk()`'s
    return, where None means the tool is absent. Results rather than flags
    probing internally, so a caller that needs the values after the gate
    (the report headers print them, the generators build with them) probes
    each tool exactly once, and `layout/cells/_build_cli.py`'s injected
    probe hooks (#589) keep working unchanged. Omit a probe this caller
    does not require -- `layout/digital/gen_sdf.py` never requires `klt`
    (see its `_check_environment`) -- so not requiring a tool is explicit
    rather than an accident of copy-paste.

    Reasons come back in the gate's canonical order: `klt` first, then the
    PDK.
    """
    missing: list[str] = []
    if klt_version is not _NOT_PROBED and klt_version is None:
        missing.append(KLT_MISSING_REASON)
    if pdk is not _NOT_PROBED and pdk is None:
        missing.append(PDK_MISSING_REASON)
    return missing


def report_missing(
    missing: list[str],
    *,
    require_tools: bool,
    what: str,
    hint: str | None = None,
) -> int | None:
    """Print the availability gate's verdict for `missing`, or None to go.

    Byte-for-byte the verdict the four inline gates used to print (issue
    #902): each reason as `  - <reason>`; under `--require-tools` the FAIL
    line and exit 1; otherwise `SKIP: <what> -- the tools above are not
    available.` and exit 0, with `hint` appended as the second line
    (`      <hint> (see layout/README.md).`) where the caller carried one --
    `layout/verify.py` and `layout/floorplan/floorplan.py` do, the
    generators do not.

    Returns the exit code to propagate, or None when nothing is missing and
    the flow should proceed. The exits are bare 0/1 on purpose: every call
    site's own EXIT_OK/EXIT_FAIL are those same values, so callers return
    it directly.
    """
    if not missing:
        return None
    for line in missing:
        print(f"  - {line}")
    if require_tools:
        print("FAIL: --require-tools was given and the flow cannot run")
        return 1
    skip = f"SKIP: {what} -- the tools above are not available."
    if hint is not None:
        skip += f"\n      {hint} (see layout/README.md)."
    print(skip)
    return 0


def klt_origin() -> dict | None:
    """Return what a `klt` install was built from, or None if unknowable.

    `klt --version` reports `0.1.0` for every build of klayout-tools to date,
    including installs straight off the tip of its main branch -- which is
    what `pipx install klayout-tools` / `uv tool install klayout-tools` from
    the repository URL gives you. So the version string does not identify a
    build, and on 2026-08-02 two `0.1.0` installs produced different LVS
    reports for the same fixture (#73). The commit does identify it.

    Two sources, in order:

    1. The distribution's own `direct_url.json` -- present for an install
       from a git URL (`pip install "klayout-tools @ git+...@<sha>"`), and
       naming the URL and the resolved commit.
    2. `klt version --format json` -- for an install from a package index
       (`pip install "klayout-tools"`, the form
       `.github/workflows/pdk-nightly.yml` pins since #281), which has no
       `direct_url.json`. klayout-tools records the commit, tag and dirty
       state its wheel was built from at build time (klayout-tools#1202),
       and reports them there. `url` is then `None` -- the index a wheel
       came from is not recorded anywhere this can read -- and `tag` /
       `is_release` say which release the commit is.

    Best effort by construction: a build that records neither, or a layout
    this does not recognise, reports nothing rather than guessing. A None
    here means "not recorded", never "the same as last time".
    """
    executable = shutil.which("klt")
    if executable is None:
        return None
    origin = _direct_url_origin(executable)
    if origin is not None and origin.get("commit"):
        return origin
    return _build_identity_origin(executable) or origin


def _direct_url_origin(executable: str) -> dict | None:
    """`klt_origin()`'s first source: the install's `direct_url.json`."""
    try:
        # The console script's shebang names the interpreter of the venv the
        # distribution is installed into -- the one that can answer.
        script = Path(executable).resolve().read_text(errors="replace")
    except OSError:
        return None
    shebang = script.split("\n", 1)[0]
    if not shebang.startswith("#!"):
        return None
    try:
        done = subprocess.run(
            [*shebang[2:].split(), "-c", _KLT_ORIGIN_PROBE],
            capture_output=True,
            text=True,
            timeout=60,
        )
        record = json.loads(done.stdout.strip())
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return None
    if not isinstance(record, dict):
        return None
    return {
        "url": record.get("url"),
        "commit": (record.get("vcs_info") or {}).get("commit_id"),
    }


def _build_identity_origin(executable: str) -> dict | None:
    """`klt_origin()`'s second source: `klt version --format json`.

    Only a *clean* recorded build identity is returned: a `dirty` build's
    commit does not describe what ran, so it reports nothing.
    """
    try:
        done = subprocess.run(
            [executable, "version", "--format", "json"],
            capture_output=True,
            text=True,
            timeout=60,
        )
        record = json.loads(done.stdout.strip())
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return None
    if not isinstance(record, dict):
        return None
    commit = record.get("git_commit")
    if not isinstance(commit, str) or not commit or record.get("dirty") is not False:
        return None
    return {
        "url": None,
        "commit": commit,
        "tag": record.get("git_tag"),
        "is_release": record.get("is_release"),
    }


#: `provenance.pdk` keys that describe the machine a report was generated on
#: (klt's record of *how* it found the PDK, and the search roots it did not
#: use), not the PDK that was verified against. `provenance.pdk.name` /
#: `.version` are what was verified, and stay.
#:
#: klt >= 0.10.0 adds two more of the same kind (issue #1221), read from the
#: nearest `.pdk-store.json` and from where the PDK tree sits: `install`
#: (`{sha256, version, via, synced}` -- what placed the install, and when
#: *that machine* fetched it; `null` where no marker exists) and
#: `store_layout` (the directory shape the tree sits in: `manager_family`,
#: `legacy_manager`, `flat`, or `null`). Both are properties of the host's
#: PDK store, so a report regenerated on a marker-carrying host could never
#: match a fresh run on a marker-free one.
_PDK_DISCOVERY_KEYS = (
    "source",
    "ambiguous_sources",
    "install",
    "store_layout",
)


def committed_pdk_provenance(payload: dict) -> dict:
    """`payload` without machine-local PDK-discovery provenance.

    The one copy of the rule "PDK-discovery provenance does not belong in a
    committed report" (issue #897): every writer of a committed `klt` report
    (`design/synth.py`, `layout/digital/build.py`, `layout/digital/lvs.py`,
    `layout/verify.py`, `layout/floorplan/floorplan.py`) applies it at write
    time, so what is on disk is what the freshness gate compares.

    Path-scoped, not a key filter: only the keys in `_PDK_DISCOVERY_KEYS`
    (`source`, `ambiguous_sources`, `install`, `store_layout`) directly under
    `provenance.pdk` are removed; a key of any of those names anywhere else
    in a report (e.g. `reference_generation.source`) is untouched. A payload
    whose `provenance` or `provenance.pdk` is absent, `None`, or not a dict
    is returned as a shallow copy with no key added. Modified dicts are
    copied, never mutated in place.
    """
    restated = dict(payload)
    provenance = restated.get("provenance")
    if not isinstance(provenance, dict):
        return restated
    pdk = provenance.get("pdk")
    if not isinstance(pdk, dict):
        return restated
    pdk = {k: v for k, v in pdk.items() if k not in _PDK_DISCOVERY_KEYS}
    restated["provenance"] = {**provenance, "pdk": pdk}
    return restated


def _rect(layer: list[int], x0: float, y0: float, x1: float, y1: float) -> dict:
    """Return one `klt draw` wiring-shape dict for a rectangle on `layer`."""
    return {"layer": layer, "rect_um": [x0, y0, x1, y1]}


def normalise_gds(raw: bytes) -> bytes:
    """Return `raw` with every BGNLIB/BGNSTR timestamp field zeroed."""
    out = bytearray(raw)
    offset = 0
    while offset + 4 <= len(out):
        length, record = struct.unpack_from(">HH", out, offset)
        if length < 4:
            break
        if record in (_BGNLIB, _BGNSTR):
            for index in range(offset + 4, offset + length):
                out[index] = 0
        offset += length
    return bytes(out)


def _openroad_on_path() -> bool:
    return shutil.which("openroad") is not None


def _ensure_openroad_reachable() -> list[str]:
    """Return human-readable reasons `openroad` cannot be reached, or `[]`.

    Mutates `os.environ["PATH"]` (this process only, inherited by every
    subprocess it spawns -- including `klt`'s own `openroad` subprocess
    call) to prepend a directory containing an `openroad` shim pointed at
    `layout/openroad_docker.sh`, if and only if no native `openroad` is
    already on `$PATH` and `docker` is available. Never overrides a native
    `openroad` -- a real local install always wins.
    """
    if _openroad_on_path():
        return []
    if shutil.which("docker") is None:
        return [
            "openroad is not on PATH and docker is not on PATH either -- "
            "see layout/digital/README.md's 'OpenROAD' section"
        ]
    shim_dir = Path(tempfile.mkdtemp(prefix="klt-openroad-shim-"))
    shim = shim_dir / "openroad"
    shim.symlink_to(REPO_ROOT / "layout" / "openroad_docker.sh")
    os.environ["PATH"] = f"{shim_dir}{os.pathsep}{os.environ.get('PATH', '')}"
    return []
