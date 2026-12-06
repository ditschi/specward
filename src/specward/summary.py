"""PR summary for the reviewer (R-TRACE-15): warnings only, never decides pass/fail."""

from __future__ import annotations

import re
from pathlib import Path

from specward import lock, paths, trace

PROTECTED = (
    "openspec/specs/",
    lock.LOCK,
    ".github/",
    "justfile",
    "pyproject.toml",
    ".pre-commit-config.yaml",
    "AGENTS.md",
    ".claude/",
)
# `openspec/changes/<id>/…` or `openspec/changes/archive/<YYYY-MM-DD>-<id>/…`
CHANGE_RE = re.compile(rf"{paths.CHANGES}/(?:archive/\d{{4}}-\d{{2}}-\d{{2}}-)?([^/]+)/")


def _items(items: list[str]) -> str:
    return ", ".join(items) or "none"


def _protected(f: str) -> bool:
    return any(f == p or (p.endswith("/") and f.startswith(p)) for p in PROTECTED)


def _has_deletions(count: str) -> bool:
    """`--numstat` prints `-` for binary files."""
    return count.isdigit() and count != "0"


def _deleted_test_lines(root: Path, rev: str) -> list[str]:
    at_base = set(
        trace.run_git(root, "ls-tree", "-r", "--name-only", rev, "--", "tests/").stdout.split("\n")
    )
    out = trace.run_git(root, "diff", "--numstat", "--no-renames", rev, "HEAD", "--", "tests/")
    rows = (line.split("\t", 2) for line in out.stdout.splitlines())
    return [f"{f} (-{d})" for _, d, f in rows if _has_deletions(d) and f in at_base]


def _manual(root: Path, cids: set[str], entries: dict[str, lock.Entry]) -> list[str]:
    errors: list[str] = []
    in_changes = {sid for sid, e in entries.items() if e.change_id in cids}
    dirs = [
        paths.SPECS,
        *(f"{paths.CHANGES}/{c}/specs" for c in paths.active_changes(root, errors)),
    ]
    return sorted(
        {
            s.id
            for d in dirs
            for pf in trace.parse_dir(root, d, errors, delta=d != paths.SPECS)
            for s in pf.scenarios
            if s.verify == "manual" and s.id in in_changes
        }
    )


def _change_kind(sid: str, old: dict[str, lock.Entry], new: dict[str, lock.Entry]) -> str:
    if sid not in old:
        return "added"
    if sid not in new:
        return "removed"
    return "changed"


def _lock_line(old: dict[str, lock.Entry], new: dict[str, lock.Entry]) -> str:
    kinds: dict[str, list[str]] = {"added": [], "changed": [], "removed": []}
    for sid in trace.lock_changes(old, new):
        kinds[_change_kind(sid, old, new)].append(sid)
    parts = [f"{kind} {', '.join(ids)}" for kind, ids in kinds.items() if ids]
    return "; ".join(parts) or "unchanged"


def write(root: Path, base: str, out: Path) -> None:
    """Append the summary of the commits since the merge base of `base` and HEAD to `out`."""
    rev = trace.merge_base(root, base)
    files = trace.changed_files(root, rev)
    cids = {m[1] for f in files if (m := CHANGE_RE.match(f))}
    try:
        old, new = trace.lock_at(root, rev), trace.lock_at(root, "HEAD")
        lock_line = _lock_line(old, new)
    except lock.LockError:
        new, lock_line = {}, "unreadable"
    lines = [
        "### specward summary",
        f"- protected paths touched: {_items([f for f in files if _protected(f)])}",
        f"- existing test files with deleted lines: {_items(_deleted_test_lines(root, rev))}",
        f"- manual scenarios to tick: {_items(_manual(root, cids, new))}",
        f"- trace.lock: {lock_line}",
    ]
    with out.open("a", encoding="utf-8", errors="backslashreplace") as fh:
        fh.write("\n".join(lines) + "\n")
