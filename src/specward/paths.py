"""Path safety for spec, delta and lock files (security core: stdlib only)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

CHANGE_ID_RE = re.compile(r"[a-z0-9][a-z0-9-]*")
SPECS = "openspec/specs"
CHANGES = "openspec/changes"


class PathError(Exception):
    """A path or change ID the gate refuses to use."""


def validate_change_id(change_id: str) -> str:
    if not CHANGE_ID_RE.fullmatch(change_id):
        raise PathError(f"invalid change ID: {change_id!r}")
    return change_id


def safe_path(root: Path, rel: str) -> Path:
    """Return root/rel; reject `..`, symlinks in any component, and escapes from root."""
    path = root
    for part in Path(rel).parts:
        if part in (".", "..") or Path(part).is_absolute():
            raise PathError(f"{rel}: path outside repository")
        path = path / part
        if path.is_symlink():
            raise PathError(f"{path.relative_to(root).as_posix()}: symlink not allowed")
    if not path.resolve().is_relative_to(root.resolve()):
        raise PathError(f"{rel}: path outside repository")
    return path


def _regular_file(root: Path, rel: str) -> Path:
    path = safe_path(root, rel)
    if not path.is_file():
        raise PathError(f"{rel}: not a regular file")
    return path


def read_bytes(root: Path, rel: str) -> bytes:
    """Content of a regular file inside root, reached without symlinks."""
    return _regular_file(root, rel).read_bytes()


def read_text(root: Path, rel: str) -> str:
    """Text of a regular UTF-8 file inside root, reached without symlinks."""
    path = _regular_file(root, rel)
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise PathError(f"{rel}: not valid UTF-8") from exc


@dataclass(frozen=True)
class _Subdirs:
    names: list[str] = field(default_factory=list)  # real folders
    errors: list[str] = field(default_factory=list)  # symlinked entries, unsafe rel_dir


def _subdirs(root: Path, rel_dir: str) -> _Subdirs:
    """The real folders in rel_dir, and errors for symlinked entries."""
    found = _Subdirs()
    try:
        base = safe_path(root, rel_dir)
    except PathError as exc:
        found.errors.append(str(exc))
        return found
    for entry in sorted(base.iterdir()) if base.is_dir() else []:
        if entry.is_symlink():
            found.errors.append(f"{rel_dir}/{entry.name}: symlink not allowed")
        elif entry.is_dir():
            found.names.append(entry.name)
    return found


def spec_files(root: Path, rel_dir: str, errors: list[str]) -> list[str]:
    """`<rel_dir>/*/spec.md`; a symlinked spec.md is listed so that reading it fails."""
    found = _subdirs(root, rel_dir)
    errors += found.errors
    rels = [f"{rel_dir}/{name}/spec.md" for name in found.names]
    return [rel for rel in rels if (root / rel).is_file() or (root / rel).is_symlink()]


def active_changes(root: Path, errors: list[str]) -> list[str]:
    """Folders under `openspec/changes/` except `archive`; invalid names go to errors."""
    found = _subdirs(root, CHANGES)
    errors += found.errors
    ids = []
    for name in found.names:
        if name == "archive":
            continue
        try:
            ids.append(validate_change_id(name))
        except PathError as exc:
            errors.append(f"{CHANGES}/{name}: {exc}")
    return ids
