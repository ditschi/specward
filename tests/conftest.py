"""Shared fixture: a minimal synthetic repository with an `openspec/` tree."""

from __future__ import annotations

import contextlib
import io
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from unittest import mock

import pytest

from specward import spec
from specward.cli import main

# Child element of a JUnit `testcase` per outcome, as pytest writes them.
JUNIT_CHILD = {
    "passed": "",
    "failed": '<failure message="assert False">trace</failure>',
    "skipped": '<skipped type="pytest.skip" message="skipped" />',
    "error": '<error message="fixture failed">trace</error>',
}


class _Stdin(io.StringIO):
    def __init__(self, tty: bool) -> None:
        super().__init__()
        self.tty = tty

    def isatty(self) -> bool:
        return self.tty


@dataclass(frozen=True)
class Terminal:
    """How `specward accept` is run: the human's answer (None: must not prompt), TTY, CI env."""

    answer: str | None = "yes"
    tty: bool = True
    ci: bool = False

    def input(self, prompt: str) -> str:
        print(prompt)
        if self.answer is None:
            raise AssertionError("must not prompt")
        return self.answer


def run_accept(root: Path, change_id: str, term: Terminal = Terminal()) -> tuple[int, str]:
    """Run `specward accept` through the CLI; return (exit code, stdout + stderr)."""
    out = io.StringIO()
    env = {k: v for k, v in os.environ.items() if k != "CI"} | ({"CI": "true"} if term.ci else {})
    with (
        mock.patch.dict(os.environ, env, clear=True),
        mock.patch("sys.stdin", _Stdin(term.tty)),
        mock.patch("builtins.input", term.input),
        contextlib.redirect_stdout(out),
        contextlib.redirect_stderr(out),
    ):
        code = main(["accept", "--root", str(root), "--", change_id])
    return code, out.getvalue()


@dataclass
class Repo:
    root: Path
    capsys: pytest.CaptureFixture[str]

    def write_spec(self, area: str, text: str) -> Path:
        return self._write(self.root / "openspec" / "specs" / area / "spec.md", text)

    def write_delta(self, change_id: str, area: str, text: str) -> Path:
        path = self.root / "openspec" / "changes" / change_id / "specs" / area / "spec.md"
        return self._write(path, text)

    def write_lock(self, entries: dict[str, tuple[str, str]] | str) -> Path:
        """Write `trace.lock` from {id: (text_hash, change_id)} or from raw text."""
        if isinstance(entries, str):
            text = entries
        else:
            text = "version = 1\n" + "".join(
                f'\n[scenarios."{sid}"]\ntext_hash = "{h}"\nchange_id = "{cid}"\n'
                for sid, (h, cid) in sorted(entries.items())
            )
        return self._write(self.lock_path, text)

    def accept_specs(self) -> Path:
        """Accept every scenario currently in `openspec/specs/` (as change `add-old`)."""
        entries = {
            s.id: (s.text_hash, "add-old")
            for path in sorted((self.root / "openspec" / "specs").rglob("spec.md"))
            for s in spec.parse(path.read_text(encoding="utf-8"), "x").scenarios
        }
        return self.write_lock(entries)

    def git_commit(self) -> None:
        """Commit the current tree on `main` (the fixture runs `git init` on creation)."""
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        subprocess.run([*git, "add", "-A"], cwd=self.root, check=True)
        commit = ["commit", "-q", "--no-verify", "--no-gpg-sign", "--allow-empty", "-m", "init"]
        subprocess.run([*git, *commit], cwd=self.root, check=True)

    def git_branch_commit(self, branch: str) -> None:
        """Commit the current tree (deletions included) on a new branch off the current one."""
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        subprocess.run([*git, "checkout", "-q", "-b", branch], cwd=self.root, check=True)
        subprocess.run([*git, "add", "-A"], cwd=self.root, check=True)
        commit = ["commit", "-q", "--no-verify", "--no-gpg-sign", "--allow-empty", "-m", branch]
        subprocess.run([*git, *commit], cwd=self.root, check=True)

    def write_junit(
        self, cases: list[tuple[str, str]] | str, path: str = "build/junit.xml"
    ) -> Path:
        """Write a report (default `build/junit.xml`) from (name, outcome) pairs, or raw text."""
        if isinstance(cases, str):
            text = cases
        else:
            body = "".join(
                f'<testcase classname="tests.test_demo" name="{name}" time="0.001">'
                f"{JUNIT_CHILD[outcome]}</testcase>"
                for name, outcome in cases
            )
            text = (
                '<?xml version="1.0" encoding="utf-8"?><testsuites>'
                f'<testsuite name="pytest" tests="{len(cases)}">{body}</testsuite></testsuites>'
            )
        return self._write(self.root / path, text)

    def write_test_file(self, rel: str, text: str) -> Path:
        return self._write(self.root / rel, text)

    @property
    def lock_path(self) -> Path:
        return self.root / "openspec" / "trace.lock"

    def run(self, *argv: str, root: Path | None = None) -> tuple[int, str]:
        """Call the CLI with `--root`; return (exit code, stdout + stderr)."""
        self.capsys.readouterr()
        try:
            code = main([*argv, "--root", str(root or self.root)])
        except SystemExit as exc:
            code = exc.code if isinstance(exc.code, int) else 2
        captured = self.capsys.readouterr()
        return code, captured.out + captured.err

    def accept(self, change_id: str, term: Terminal = Terminal()) -> tuple[int, str]:
        return run_accept(self.root, change_id, term)

    @staticmethod
    def _write(path: Path, text: str) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path


@pytest.fixture
def repo(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Repo:
    root = tmp_path / "repo"
    (root / "openspec" / "specs").mkdir(parents=True)
    (root / "openspec" / "changes").mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=True)
    return Repo(root, capsys)
