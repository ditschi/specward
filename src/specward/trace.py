"""Static gate: `specward check` and the human `specward accept`."""

from __future__ import annotations

import subprocess
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from specward import lock, paths, proof, spec

MAX_LINES = 40
ACCEPTABLE = ("ADDED", "MODIFIED")
CHANGES_PREFIX = f"{paths.CHANGES}/"


class UsageError(Exception):
    """Bad invocation or repository layout (exit code 2)."""


@dataclass
class Result:
    errors: list[str]
    warnings: list[str]
    summary: str

    @property
    def code(self) -> int:
        return 1 if self.errors else 0

    def lines(self) -> list[str]:
        body = [f"FAIL {e}" for e in self.errors] + [f"WARN {w}" for w in self.warnings]
        if len(body) > MAX_LINES - 1:
            body = [*body[: MAX_LINES - 2], f"… {len(body) - (MAX_LINES - 2)} more"]
        return [*body, self.summary]


def require_openspec(root: Path) -> None:
    if not (root / "openspec").is_dir():
        raise UsageError(f"{root}: no openspec/ directory")


def require_commit(root: Path, ref: str) -> None:
    """`--base REF` must name a commit (`git rev-parse --verify`)."""
    cmd = ["git", "-C", str(root), "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"]
    if ref.startswith("-") or subprocess.run(cmd, capture_output=True).returncode != 0:
        raise UsageError(f"--base {ref!r}: not a commit")


def run_git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    cmd = ["git", "-C", str(root), "-c", "core.quotepath=off", *args]
    return subprocess.run(cmd, capture_output=True, text=True, errors="surrogateescape")


def merge_base(root: Path, ref: str) -> str:
    out = run_git(root, "merge-base", ref, "HEAD")
    if out.returncode != 0:
        raise UsageError(f"--base {ref!r}: no merge base with HEAD")
    return out.stdout.strip()


def changed_files(root: Path, rev: str) -> list[str]:
    """Files changed by the commits since `rev` (renames count as delete plus add)."""
    out = run_git(root, "diff", "--name-only", "--no-renames", rev, "HEAD")
    return out.stdout.splitlines()


def source_files(root: Path) -> list[str]:
    """Files git tracks or that are untracked and not ignored (R-TRACE-12)."""
    out = run_git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if out.returncode != 0:
        raise UsageError("--junit needs a git repository")
    return sorted(set(out.stdout.split("\0")) - {""})


def lock_at(root: Path, rev: str) -> dict[str, lock.Entry]:
    """`trace.lock` as committed at `rev`; empty when it does not exist there."""
    out = run_git(root, "show", f"{rev}:{lock.LOCK}")
    return lock.parse_lock(out.stdout) if out.returncode == 0 else {}


def lock_changes(old: dict[str, lock.Entry], new: dict[str, lock.Entry]) -> dict[str, str]:
    """{ID: owning change} for lock entries added, changed or removed."""
    return {
        sid: (new.get(sid) or old[sid]).change_id
        for sid in sorted(old.keys() | new.keys())
        if old.get(sid) != new.get(sid)
    }


def _outside_changes(files: list[str]) -> list[str]:
    return [
        f"{f}: a PR that changes trace.lock may touch only {CHANGES_PREFIX}"
        for f in files
        if f != lock.LOCK and not f.startswith(CHANGES_PREFIX)
    ]


def _touched_changes(files: list[str]) -> set[str]:
    """IDs of the change folders with a changed file inside."""
    return {f.split("/")[2] for f in files if f.startswith(CHANGES_PREFIX) and f.count("/") > 2}


def plan_pr_errors(root: Path, base: str) -> list[str]:
    """A PR that changes trace.lock touches only change folders (R-TRACE-13)."""
    rev = merge_base(root, base)
    files = changed_files(root, rev)
    if lock.LOCK not in files:
        return []
    errors = _outside_changes(files)
    touched = _touched_changes(files)
    try:
        changes = lock_changes(lock_at(root, rev), lock_at(root, "HEAD"))
    except lock.LockError as exc:
        return [*errors, f"{lock.LOCK}: {exc}"]
    return errors + [
        f"{sid}: lock change of {cid}, which this PR does not touch"
        for sid, cid in changes.items()
        if cid not in touched
    ]


def parse_dir(root: Path, rel_dir: str, errors: list[str], delta: bool) -> list[spec.ParsedFile]:
    parsed = []
    for rel in paths.spec_files(root, rel_dir, errors):
        try:
            text = paths.read_text(root, rel)
        except (paths.PathError, OSError) as exc:
            errors.append(str(exc))
            continue
        pf = spec.parse(text, rel, delta=delta)
        errors.extend(str(e) for e in pf.errors)
        parsed.append(pf)
    return parsed


def _read_lock(root: Path, errors: list[str]) -> dict[str, lock.Entry]:
    path = root / lock.LOCK
    if not (path.exists() or path.is_symlink()):
        return {}
    try:
        return lock.parse_lock(paths.read_text(root, lock.LOCK))
    except paths.PathError as exc:
        errors.append(str(exc))
    except lock.LockError as exc:
        errors.append(f"{lock.LOCK}: {exc}")
    return {}


@dataclass
class _Index:
    """Scenarios by ID and the lock entries that `check` compares them with."""

    in_spec: dict[str, spec.Scenario]
    in_delta: dict[str, tuple[str, spec.Scenario]]  # ID -> (change ID, scenario)
    entries: dict[str, lock.Entry]

    def _lock_target(self, sid: str, entry: lock.Entry) -> spec.Scenario | None:
        # Decision 1: an entry of an active change is compared to that change's delta.
        cid, delta_s = self.in_delta.get(sid, (None, None))
        return delta_s if cid == entry.change_id else self.in_spec.get(sid, delta_s)

    def lock_errors(self) -> list[str]:
        errors = []
        for sid, entry in sorted(self.entries.items()):
            target = self._lock_target(sid, entry)
            if target is None:
                errors.append(f"{sid}: in trace.lock but scenario not found")
            elif target.text_hash != entry.text_hash:
                errors.append(f"{sid}: text changed since acceptance")
        not_accepted = sorted(self.in_spec.keys() - self.entries.keys())
        return errors + [f"{sid}: not accepted" for sid in not_accepted]

    def drafts(self) -> list[tuple[str, str]]:
        """(ID, change ID) of delta scenarios not accepted for their change."""
        return [
            (sid, cid)
            for sid, (cid, _) in sorted(self.in_delta.items())
            if sid not in self.entries or self.entries[sid].change_id != cid
        ]

    def proof_errors(
        self, root: Path, reports: list[Path], warnings: list[str]
    ) -> tuple[list[str], str]:
        """Test proof errors (warnings appended) and the `N verified, M manual` summary part."""
        required = sorted(sid for sid, s in self.in_spec.items() if s.verify == "test")
        manual = sum(s.verify == "manual" for s in self.in_spec.values())
        known = self.in_spec.keys() | self.in_delta.keys()
        delta_only = self.in_delta.keys() - self.in_spec.keys()
        report = proof.check_report(reports, required, known, delta_only)
        scan = proof.hollow_tests(root, source_files(root))
        warnings += proof.unchecked(report.cases, scan.names)
        return report.errors + scan.errors, f", {report.verified} verified, {manual} manual"

    def counts(self, verified: str, drafts: int) -> str:
        accepted = len(self.in_spec.keys() & self.entries.keys())
        return (
            f"{len(self.in_spec)} spec scenarios ({accepted} accepted{verified}), "
            f"{len(self.in_delta)} in active changes ({len(self.in_delta) - drafts} accepted)"
        )


def _parse_deltas(root: Path, errors: list[str]) -> list[tuple[str, spec.ParsedFile]]:
    return [
        (cid, pf)
        for cid in paths.active_changes(root, errors)
        for pf in parse_dir(root, f"{paths.CHANGES}/{cid}/specs", errors, delta=True)
    ]


def _open_questions(files: list[spec.ParsedFile]) -> list[str]:
    return [f"{pf.file}:{no}: open question" for pf in files for no in pf.open_lines]


def junit_reports(junit: Path) -> list[Path]:
    """The `--junit` file, or every `*.xml` file under the `--junit` directory (R-TRACE-10)."""
    if not junit.exists():
        raise UsageError(f"--junit {junit.as_posix()}: no such file")
    if not junit.is_dir():
        return [junit]
    if reports := sorted(junit.rglob("*.xml")):
        return reports
    raise UsageError(f"--junit {junit.as_posix()}: no JUnit report")


def _require_inputs(root: Path, base: str | None, junit: Path | None) -> list[Path]:
    """Usage errors first; returns the JUnit reports to read (none without `--junit`)."""
    require_openspec(root)
    if base is not None:
        require_commit(root, base)
    return junit_reports(junit) if junit is not None else []


def _index_specs(specs: list[spec.ParsedFile], errors: list[str]) -> dict[str, spec.Scenario]:
    in_spec: dict[str, spec.Scenario] = {}
    for s in (s for pf in specs for s in pf.scenarios):
        if s.id in in_spec:
            errors.append(f"{s.id}: duplicate ID ({in_spec[s.id].where}, {s.where})")
        in_spec.setdefault(s.id, s)
    return in_spec


def _delta_conflict(s: spec.Scenario, ix: _Index) -> str | None:
    if s.id in ix.in_delta:
        return f"{s.id}: duplicate ID ({ix.in_delta[s.id][1].where}, {s.where})"
    if s.section == "ADDED" and s.id in ix.in_spec:
        return f"{s.id}: ID already exists ({ix.in_spec[s.id].where}, {s.where})"
    return None


def _index_deltas(deltas: list[tuple[str, spec.ParsedFile]], ix: _Index, errors: list[str]) -> None:
    for cid, pf in deltas:
        for s in pf.scenarios:
            if s.section not in ACCEPTABLE:
                continue
            if conflict := _delta_conflict(s, ix):
                errors.append(conflict)
            else:
                ix.in_delta[s.id] = (cid, s)


def check(root: Path, base: str | None = None, junit: Path | None = None) -> Result:
    """Default check, stricter against a base commit, test proof with a JUnit report."""
    reports = _require_inputs(root, base, junit)
    errors: list[str] = []
    warnings: list[str] = []
    specs = parse_dir(root, paths.SPECS, errors, delta=False)
    deltas = _parse_deltas(root, errors)
    entries = _read_lock(root, errors)
    ix = _Index(_index_specs(specs, errors), {}, entries)
    _index_deltas(deltas, ix, errors)
    errors += ix.lock_errors()
    drafts = ix.drafts()
    open_questions = _open_questions([*specs, *(pf for _, pf in deltas)])
    if base is not None:
        errors += [f"{sid}: draft in active change {cid}" for sid, cid in drafts]
        errors += plan_pr_errors(root, base) + open_questions
    else:
        warnings += open_questions

    verified = ""
    if junit is not None:
        found, verified = ix.proof_errors(root, reports, warnings)
        errors += found
    counts = ix.counts(verified, len(drafts))
    if base is not None and junit is None:
        counts += "; verification not checked (no --junit)"
    status = f"FAIL, {len(errors)} errors" if errors else "ok"
    return Result(errors, warnings, f"check: {status} — {counts}")


def _change_dir_error(root: Path, change_id: str) -> str | None:
    try:
        require_openspec(root)
        paths.validate_change_id(change_id)
        change_dir = paths.safe_path(root, f"{paths.CHANGES}/{change_id}")
    except (UsageError, paths.PathError) as exc:
        return str(exc)
    if not change_dir.is_dir():
        return f"unknown change {change_id!r}"
    return None


def _to_accept(
    deltas: list[spec.ParsedFile], change_id: str, errors: list[str]
) -> list[spec.Scenario]:
    errors.extend(f"{pf.file}:{no}: open question" for pf in deltas for no in pf.open_lines)
    todo = [s for pf in deltas for s in pf.scenarios if s.section in ACCEPTABLE]
    if not errors and not todo:
        errors.append(f"nothing to accept in change {change_id}")
    return todo


def _confirmed(todo: list[spec.Scenario], change_id: str, input_fn: Callable[[str], str]) -> bool:
    for s in todo:
        print(f"  {s.section:<8} {s.id}  {s.title}  {s.text_hash[7:19]}")
    answer = input_fn(f'Accept {len(todo)} scenarios of change {change_id}? Type "yes": ')
    return answer.strip() == "yes"


def accept(
    root: Path,
    change_id: str,
    *,
    stdin_isatty: bool,
    env: Mapping[str, str],
    input_fn: Callable[[str], str],
) -> int:
    """Human acceptance of a change's ADDED/MODIFIED scenarios (R-TRACE-09)."""
    if not stdin_isatty or "CI" in env:
        print("accept is a human action: run it yourself in an interactive terminal, not in CI")
        return 2
    if problem := _change_dir_error(root, change_id):
        print(f"specward: error: {problem}")
        return 2
    errors: list[str] = []
    deltas = parse_dir(root, f"{paths.CHANGES}/{change_id}/specs", errors, delta=True)
    entries = _read_lock(root, errors)
    todo = _to_accept(deltas, change_id, errors)
    if errors:
        print("\n".join(Result(errors, [], "accept: refused").lines()))
        return 1
    if not _confirmed(todo, change_id, input_fn):
        print(f"not accepted; {lock.LOCK} unchanged")
        return 1
    entries.update({s.id: lock.Entry(s.text_hash, change_id) for s in todo})
    lock.write_lock(paths.safe_path(root, lock.LOCK), entries)
    print(f"accepted {len(todo)} scenarios of change {change_id} into {lock.LOCK}")
    return 0
