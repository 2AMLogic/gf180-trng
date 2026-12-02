"""Frontmatter parsing and integrity verification for evidence records.

The reading half of ``report.py``, which builds, renders and writes a
record: this module reads a written record back and checks that it still
describes the bytes beside it (``verify_record_file``, or ``verify_record``
for one still in memory). ``report.py`` re-exports every public name
defined here, so callers keep importing them from ``harness.report``.

``report.py`` imports this module at its top level for those re-exports,
so this module never imports ``report`` at its own top level (a cycle).
The two names it borrows from the writer half -- ``sha256_file`` and
``RAW_DIRNAME`` -- are resolved through the ``report`` module object
inside the functions that use them, at call time. That also keeps a
``mock.patch.object(report, "sha256_file")`` spy in the tests effective
here.
"""

from __future__ import annotations

import json
import re
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Callable, TypeVar

from . import pdk_models

RAW_FILE_LINE = re.compile(r"^\s*-\s+(?P<name>\S+)\s+sha256:(?P<digest>[0-9a-f]{64})\s*$")


class RawSectionError(ValueError):
    """A record's frontmatter ``raw`` provenance is malformed or ambiguous."""


_EntryT = TypeVar("_EntryT")


def _parse_file_section(
    text: str,
    *,
    section: str,
    scalar_key: str,
    entry_re: re.Pattern[str],
    entry_hint: str,
    parse_entry: Callable[[re.Match[str]], _EntryT],
) -> tuple[str, list[_EntryT]] | None:
    """The one frontmatter file-section scanner both record formats share.

    ``parse_raw_section`` (``raw:`` / ``path:``) and ``parse_stored_section``
    (``stored_evidence:`` / ``manifest:``) read the same shape, so this is
    the only copy of it. Deliberately a small line scanner over the shape
    ``render_frontmatter`` emits, not a YAML parse: the harness is
    stdlib-only (see README.md), and this is the inverse of exactly one
    renderer.

    Strict about that shape: only the initial ``---`` ... ``---`` frontmatter
    block is read (an example in the Markdown body is ignored), and anything
    malformed raises ``RawSectionError`` rather than yielding a parsed
    prefix: an unterminated frontmatter block, an unsupported or duplicate
    ``<section>:`` declaration, a duplicate ``<scalar_key>:`` or ``files:``
    declaration, an unknown line inside the section, or a file entry that
    does not match ``entry_re`` (reported as ``entry_hint``). Returns
    ``None`` when the frontmatter or the ``<section>:`` block is absent.
    """
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        return None
    try:
        end = lines.index("---", 1)
    except ValueError:
        raise RawSectionError(
            "frontmatter is not terminated by a closing '---' line"
        ) from None
    front = lines[1:end]

    scalar = ""
    entries: list[_EntryT] = []
    seen_section = False
    i = 0
    while i < len(front):
        line = front[i]
        i += 1
        if line.rstrip() != f"{section}:":
            if line.startswith(f"{section}:"):
                raise RawSectionError(f"unsupported {section} declaration: {line!r}")
            continue
        if seen_section:
            raise RawSectionError(f"duplicate '{section}:' declaration in frontmatter")
        seen_section = True
        seen_scalar = seen_files = False
        while i < len(front) and front[i][:1] in (" ", "\t"):
            line = front[i]
            i += 1
            if not line.strip():
                continue
            if line.startswith(f"  {scalar_key}:") and not line.startswith("   "):
                if seen_scalar:
                    raise RawSectionError(f"duplicate '{section}.{scalar_key}' declaration")
                seen_scalar = True
                scalar = line.split(":", 1)[1].strip()
            elif line.rstrip() == "  files:":
                if seen_files:
                    raise RawSectionError(f"duplicate '{section}.files' declaration")
                seen_files = True
                while i < len(front) and front[i][:1] in (" ", "\t"):
                    entry = front[i]
                    i += 1
                    match = entry_re.match(entry)
                    if not match:
                        raise RawSectionError(
                            f"malformed {section}.files entry (want {entry_hint}): "
                            f"{entry.strip()!r}"
                        )
                    entries.append(parse_entry(match))
            else:
                raise RawSectionError(f"unexpected line inside {section}: {line.strip()!r}")
    return (scalar, entries) if seen_section else None


def parse_raw_section(text: str) -> tuple[str, list[tuple[str, str]]]:
    """Read ``raw.path`` and ``raw.files`` back out of a rendered record.

    Deliberately a small line scanner over the shape ``render_frontmatter``
    emits, not a YAML parse: the harness is stdlib-only (see README.md), and
    this is the inverse of exactly one renderer.

    Strict about that shape: only the initial ``---`` ... ``---`` frontmatter
    block is read (a ``raw:`` example in the Markdown body is ignored), and
    anything malformed raises ``RawSectionError`` rather than yielding a
    parsed prefix: an unterminated frontmatter block, a duplicate ``raw:`` /
    ``path:`` / ``files:`` declaration, an unknown line inside ``raw:``, or a
    file entry that is not ``- <name>  sha256:<64 hex>``. A record with no
    ``raw:`` section at all returns ``("", [])``.
    """
    parsed = _parse_file_section(
        text,
        section="raw",
        scalar_key="path",
        entry_re=RAW_FILE_LINE,
        entry_hint="'- <name>  sha256:<64 hex>'",
        parse_entry=lambda m: (m.group("name"), m.group("digest")),
    )
    return ("", []) if parsed is None else parsed


STORED_FILE_LINE = re.compile(
    r"^\s*-\s+(?P<name>\S+)\s+size:(?P<size>\d+)\s+sha256:(?P<digest>[0-9a-f]{64})\s*$"
)


def parse_stored_section(text: str) -> tuple[str, list[tuple[str, int, str]]] | None:
    """Read ``stored_evidence`` (manifest path and table) out of a record.

    ``None`` means the record has no such block (a legacy ``raw:`` record).
    Same strictness as ``parse_raw_section``: only the initial frontmatter is
    read and anything malformed raises ``RawSectionError``.
    """
    return _parse_file_section(
        text,
        section="stored_evidence",
        scalar_key="manifest",
        entry_re=STORED_FILE_LINE,
        entry_hint="'- <name>  size:<bytes>  sha256:<64 hex>'",
        parse_entry=lambda m: (m.group("name"), int(m.group("size")), m.group("digest")),
    )


def verify_stored_record(path: Path, repo_root: Path, stored: tuple[str, list[tuple[str, int, str]]],
                         text: str) -> list[str]:
    """Check a stored-evidence record against its committed manifest.

    The table must equal the manifest's entries (name, size, sha256); the
    manifest must be ``manifests/artifacts/<stem>.manifest.json`` and well
    formed; the record must carry no ``raw:`` block and have no
    ``sim/records/raw/<stem>/`` directory beside it. The stored bytes are not
    re-hashed here; ``klt artifact verify <manifest>`` does that on a fleet
    worker, against the store.
    """
    from . import evidence_store  # local: keeps report importable on its own
    from . import report as _report  # local: report imports this module at top level

    manifest_rel, table = stored
    stem = path.stem
    expected_rel = f"{evidence_store.MANIFEST_SUBDIR}/{stem}{evidence_store.MANIFEST_SUFFIX}"
    problems: list[str] = []
    if manifest_rel != expected_rel:
        problems.append(f"stored_evidence.manifest {manifest_rel!r} != {expected_rel!r}")
    if not table:
        problems.append("stored_evidence.files lists no files")
    names = [n for n, _s, _d in table]
    if len(set(names)) != len(names):
        problems.append("stored_evidence.files names a file twice")
    try:
        raw_path, _raw_files = parse_raw_section(text)
    except RawSectionError:
        raw_path = "x"
    if raw_path:
        problems.append("stored record also has a raw: block")
    raw_dir = path.resolve().parent / _report.RAW_DIRNAME / stem
    if raw_dir.exists():
        problems.append(f"stored record has a raw directory beside it: {raw_dir}")
    data, schema = evidence_store.load_manifest(repo_root / expected_rel)
    problems += [f"manifest: {p}" for p in schema]
    if data is not None:
        manifest_table = evidence_store.manifest_table(data)
        if manifest_table != sorted(table):
            mine, theirs = set(table), set(manifest_table)
            for row in sorted(mine - theirs):
                problems.append(f"table row {row!r} is not in the manifest")
            for row in sorted(theirs - mine):
                problems.append(f"manifest entry {row!r} is not in the table")
    listed = [(n, d) for n, _s, d in table]
    problems += verify_manifest_reference(text, listed)
    problems += verify_inputs_reference(text, listed)
    problems += verify_pdk_content_reference(text, listed, None)
    problems += verify_startup_reference(text, listed)
    return problems


def verify_raw_files(
    raw_dir: Path, raw_files: list[tuple[str, str]], *, check_unlisted: bool = True
) -> list[str]:
    """Re-hash ``raw_files`` against ``raw_dir``; return one line per problem.

    Empty list means the record's checksums still describe the bytes on
    disk. Three ways that can fail, all seen in the collision this guards
    (#60): a listed file is gone, a listed file's digest has changed
    (overwritten by another run), or the directory holds raw output the
    record never listed (another run's decks/logs landed in it).
    """
    from . import report as _report  # local: report imports this module at top level

    problems: list[str] = []
    if not raw_dir.is_dir():
        return [f"{raw_dir}: raw directory is missing"]
    for fname, digest in raw_files:
        path = raw_dir / fname
        if not path.is_file():
            problems.append(f"{fname}: listed in raw.files but not present in {raw_dir}")
            continue
        actual = _report.sha256_file(path)
        if actual != digest:
            problems.append(
                f"{fname}: sha256 on disk {actual} != {digest} recorded in raw.files"
            )
    if check_unlisted:
        listed = {name for name, _ in raw_files}
        for path in sorted(raw_dir.iterdir()):
            if path.is_file() and path.name not in listed:
                problems.append(
                    f"{path.name}: present in {raw_dir} but absent from raw.files"
                )
    return problems


def verify_record(record: dict, *, check_unlisted: bool = True) -> list[str]:
    """``verify_raw_files`` for an in-memory record from ``build_record``."""
    return verify_raw_files(
        Path(record["raw_dir"]), list(record["raw_files"]), check_unlisted=check_unlisted
    )


def _is_within(child: Path, parent: Path) -> bool:
    try:
        child.relative_to(parent)
    except ValueError:
        return False
    return True


def validate_raw_artifacts(
    repo_root: Path, raw_root: Path, raw_path: str, raw_files: list[tuple[str, str]]
) -> tuple[Path | None, list[tuple[str, Path]], list[str]]:
    """Check a record's declared artifacts live inside its raw directory.

    ``raw_path`` must be repository-relative (no absolute form, no ``..``)
    and resolve strictly inside ``raw_root`` (the evidence raw root, itself
    inside ``repo_root``). Each ``raw_files`` name must be a simple file name
    and, after resolving symlinks, stay inside the raw directory. Returns
    ``(raw_dir, [(name, path)], problems)``; when ``problems`` is non-empty
    nothing may be read or hashed. Pure path logic: never opens a file.
    """
    pure = PurePosixPath(raw_path)
    if not raw_path or "\\" in raw_path or pure.is_absolute() or PureWindowsPath(raw_path).drive:
        return None, [], [f"raw.path {raw_path!r} must be a repository-relative path"]
    if ".." in pure.parts:
        return None, [], [f"raw.path {raw_path!r} must not contain '..'"]
    root = repo_root.resolve()
    base = raw_root.resolve()
    raw_dir = repo_root / raw_path
    resolved = raw_dir.resolve()
    if not _is_within(resolved, root):
        return None, [], [f"raw.path {raw_path!r} resolves outside the repository"]
    if resolved == base or not _is_within(resolved, base):
        return None, [], [
            f"raw.path {raw_path!r} resolves outside the evidence raw root "
            f"{base.relative_to(root) if _is_within(base, root) else base}"
        ]
    problems: list[str] = []
    artifacts: list[tuple[str, Path]] = []
    for name, _digest in raw_files:
        if name in (".", "..") or "/" in name or "\\" in name or PureWindowsPath(name).drive:
            problems.append(f"raw.files name {name!r} must be a simple file name")
            continue
        candidate = raw_dir / name
        if not _is_within(candidate.resolve(), resolved):
            problems.append(f"raw.files name {name!r} resolves outside the raw directory")
            continue
        artifacts.append((name, candidate))
    return raw_dir, artifacts, problems


def verify_record_file(path: Path, repo_root: Path, *, check_unlisted: bool = True) -> list[str]:
    """``verify_raw_files`` for a record already written to disk."""
    from . import report as _report  # local: report imports this module at top level

    try:
        text = path.read_text()
        stored = parse_stored_section(text)
        raw_path, raw_files = parse_raw_section(text)
    except RawSectionError as exc:
        return [f"{path.name}: malformed raw provenance: {exc}"]
    if stored is not None:
        return [f"{path.name}: {p}" for p in verify_stored_record(path, repo_root, stored, text)]
    if not raw_path:
        return [f"{path.name}: no raw.path in frontmatter"]
    if not raw_files:
        return [f"{path.name}: raw.files lists no files"]
    raw_dir, _artifacts, bad = validate_raw_artifacts(
        repo_root, path.resolve().parent / _report.RAW_DIRNAME, raw_path, raw_files
    )
    if bad or raw_dir is None:
        return [f"{path.name}: invalid raw provenance: {p}" for p in bad]
    problems = verify_raw_files(raw_dir, raw_files, check_unlisted=check_unlisted)
    problems += verify_manifest_reference(text, raw_files)
    problems += verify_inputs_reference(text, raw_files)
    problems += verify_pdk_content_reference(text, raw_files, raw_dir)
    problems += verify_startup_reference(text, raw_files)
    return problems


def _frontmatter_block(text: str, name: str) -> dict[str, str]:
    """Read the optional top-level ``<name>:`` frontmatter block.

    The one line scanner every top-level block reader below shares, in the
    same deliberately stdlib-only shape as ``parse_raw_section``: the block
    runs from its ``<name>:`` header to the first line that is not indented,
    and each ``key: value`` inside it is returned with the value stripped.
    A text without frontmatter, or without the block, yields ``{}``.
    """
    lines = text.splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        return {}
    front = lines[1:lines.index("---", 1)]
    out: dict[str, str] = {}
    in_block = False
    for line in front:
        if line.rstrip() == f"{name}:":
            in_block = True
            continue
        if in_block:
            if line[:1] not in (" ", "\t"):
                break
            key, _, value = line.strip().partition(":")
            out[key] = value.strip()
    return out


def parse_manifest_section(text: str) -> dict[str, str]:
    """Read the optional top-level ``manifest:`` block (empty if absent)."""
    return _frontmatter_block(text, "manifest")


def verify_manifest_reference(text: str, raw_files: list[tuple[str, str]]) -> list[str]:
    """The ``manifest.sha256`` a record declares must match its raw.files entry.

    (The snapshot's bytes themselves are covered by the raw.files re-hash.)
    Legacy records without a ``manifest:`` block yield no problems.
    """
    ref = parse_manifest_section(text)
    if not ref:
        return []
    listed = dict(raw_files)
    name, digest = ref.get("snapshot", ""), ref.get("sha256", "")
    if not name or name not in listed:
        return [f"manifest.snapshot {name!r} is not listed in raw.files"]
    if listed[name] != digest.removeprefix("sha256:"):
        return [f"manifest.sha256 {digest} != {listed[name]} recorded for {name} in raw.files"]
    return []


def parse_inputs_section(text: str) -> dict[str, str]:
    """Read the optional top-level ``inputs:`` block (empty if absent)."""
    return _frontmatter_block(text, "inputs")


def verify_inputs_reference(text: str, raw_files: list[tuple[str, str]]) -> list[str]:
    """Each SPICE-input digest a record declares must match its raw.files entry.

    Legacy records without an ``inputs:`` block yield no problems.
    """
    ref = parse_inputs_section(text)
    if not ref:
        return []
    listed = dict(raw_files)
    problems: list[str] = []
    for role in ("testbench", "netlist"):
        name = ref.get(f"{role}_snapshot", "")
        digest = ref.get(f"{role}_sha256", "")
        if not name or name not in listed:
            problems.append(f"inputs.{role}_snapshot {name!r} is not listed in raw.files")
        elif listed[name] != digest.removeprefix("sha256:"):
            problems.append(
                f"inputs.{role}_sha256 {digest} != {listed[name]} recorded for {name} in raw.files"
            )
    for dep in [d.strip() for d in ref.get("netlist_dependencies", "").split(",") if d.strip()]:
        if dep not in listed:
            problems.append(f"inputs.netlist_dependencies {dep!r} is not listed in raw.files")
    return problems


def parse_pdk_content_section(text: str) -> dict[str, str]:
    """Read the optional top-level ``pdk_content:`` block (empty if absent)."""
    return _frontmatter_block(text, "pdk_content")


def verify_pdk_content_reference(
    text: str, raw_files: list[tuple[str, str]], raw_dir: Path | None = None
) -> list[str]:
    """The ``pdk_content`` block must agree with its manifest in raw.files.

    The manifest's bytes are covered by the raw.files re-hash; this checks
    the block names a listed file with the listed digest and -- when the raw
    directory is available -- that the identity, file count and completeness
    it declares are the ones recomputed from that manifest. Legacy records
    without a ``pdk_content:`` block yield no problems.
    """
    from . import report as _report  # local: report imports this module at top level

    ref = parse_pdk_content_section(text)
    if not ref:
        return []
    listed = dict(raw_files)
    name, digest = ref.get("manifest_file", ""), ref.get("sha256", "")
    if not name or name not in listed:
        return [f"pdk_content.manifest_file {name!r} is not listed in raw.files"]
    if listed[name] != digest.removeprefix("sha256:"):
        return [f"pdk_content.sha256 {digest} != {listed[name]} recorded for {name} in raw.files"]
    if raw_dir is None:
        return []
    path = raw_dir / name
    if not path.is_file() or _report.sha256_file(path) != listed[name]:
        return []  # already reported by the raw.files re-hash
    try:
        doc = json.loads(path.read_text())
    except (ValueError, UnicodeDecodeError) as exc:
        return [f"pdk_content.manifest_file {name} is not valid JSON: {exc}"]
    if not isinstance(doc, dict):
        return [f"pdk_content.manifest_file {name} is not a JSON object"]
    problems: list[str] = []
    identity = pdk_models.identity_from_document(doc)
    if ref.get("identity") != identity or doc.get("identity") != identity:
        problems.append(
            f"pdk_content.identity {ref.get('identity')} does not match {identity} "
            f"recomputed from {name}"
        )
    files = doc.get("files") if isinstance(doc.get("files"), list) else []
    if ref.get("file_count") != str(len(files)):
        problems.append(
            f"pdk_content.file_count {ref.get('file_count')} != {len(files)} listed in {name}"
        )
    doc_problems = doc.get("problems") if isinstance(doc.get("problems"), list) else []
    complete = "true" if not doc_problems else "false"
    if ref.get("complete") != complete or doc.get("complete") is not (complete == "true"):
        problems.append(f"pdk_content.complete {ref.get('complete')} disagrees with {name}")
    return problems


_STARTUP_KEY_PREFIX = "ngspice_startup_"


def parse_startup_section(text: str) -> dict[str, str]:
    """Read the ``ngspice_startup_*`` lines of the frontmatter ``tool:`` block.

    Keys are returned without the prefix (``spinit_sha256``,
    ``spinit_snapshot``, ...). Empty for records without the lines.
    """
    return {
        key[len(_STARTUP_KEY_PREFIX):]: value.strip('"')
        for key, value in _frontmatter_block(text, "tool").items()
        if key.startswith(_STARTUP_KEY_PREFIX)
    }


def verify_startup_reference(text: str, raw_files: list[tuple[str, str]]) -> list[str]:
    """A declared start-up snapshot must be listed with the declared digest.

    (The snapshot's bytes are covered by the raw.files re-hash.) Records
    without ``ngspice_startup_spinit_snapshot`` -- legacy records and the
    #575 format that hashed the live checkout file -- yield no problems.
    """
    ref = parse_startup_section(text)
    name = ref.get("spinit_snapshot", "")
    if not name:
        return []
    listed = dict(raw_files)
    digest = ref.get("spinit_sha256", "")
    if name not in listed:
        return [f"tool.ngspice_startup_spinit_snapshot {name!r} is not listed in raw.files"]
    if listed[name] != digest.removeprefix("sha256:"):
        return [
            f"tool.ngspice_startup_spinit_sha256 {digest} != {listed[name]} "
            f"recorded for {name} in raw.files"
        ]
    return []
