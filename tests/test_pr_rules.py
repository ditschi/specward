"""`specward check --base`: plan PR rule S-TRACE-13a/b, summary S-TRACE-15a/b."""

import pytest
from test_check import DELTA_ADDED, SPEC, accepted

DELTA = "openspec/changes/add-demo/specs/demo/spec.md"


@pytest.fixture(autouse=True)
def in_repo(repo, monkeypatch):
    """`--summary` paths are relative to the current directory, like `--junit`."""
    (repo.root / "build").mkdir()
    monkeypatch.chdir(repo.root)


@pytest.fixture
def based(repo):
    """Base commit on `main`: S-DEMO-01a/01b accepted by change `add-old`."""
    repo.write_spec("demo", SPEC)
    repo.write_lock(accepted(SPEC))
    repo.git_commit()
    return repo


def _branch(repo, files, lock_change="add-demo", remove=()):
    """Commit the given changes on branch `feature`."""
    if DELTA in files:
        repo.write_delta("add-demo", "demo", DELTA_ADDED)
    if "src/app.py" in files:
        repo.write_test_file("src/app.py", "print('hi')\n")
    if "openspec/trace.lock" in files:
        entries = accepted(SPEC) | accepted(DELTA_ADDED, lock_change)
        repo.write_lock({k: v for k, v in entries.items() if k not in remove})
    repo.git_branch_commit("feature")


@pytest.mark.parametrize(
    ("files", "lock_change", "remove", "error"),
    [
        ([DELTA, "openspec/trace.lock"], "add-demo", (), None),
        (["src/app.py"], "add-demo", (), None),
        (
            [DELTA, "src/app.py", "openspec/trace.lock"],
            "add-demo",
            (),
            "src/app.py: a PR that changes trace.lock may touch only openspec/changes/",
        ),
        (
            [DELTA, "openspec/trace.lock"],
            "add-other",
            (),
            "S-DEMO-02a: lock change of add-other, which this PR does not touch",
        ),
        (
            [DELTA, "openspec/trace.lock"],
            "add-demo",
            ("S-DEMO-01a",),
            "S-DEMO-01a: lock change of add-old, which this PR does not touch",
        ),
    ],
    ids=["plan-pr", "code-only", "lock-and-code", "foreign-change", "removed-entry"],
)
def test_S_TRACE_13a_lock_changing_pr_touches_only_change_folders(
    based, files, lock_change, remove, error
):
    _branch(based, files, lock_change, remove)
    code, out = based.run("check", "--base", "main")
    if error is None:
        assert code == 0, out
    else:
        assert code == 1, out
        assert error in out


def test_S_TRACE_13b_without_base_there_is_no_plan_pr_rule(based):
    _branch(based, [DELTA, "src/app.py", "openspec/trace.lock"])
    code, out = based.run("check")
    assert code == 0, out
    assert "may touch only" not in out


ARCHIVED = "openspec/changes/archive/2026-01-31-add-demo/specs/demo/spec.md"


def _protected(repo):
    repo.write_test_file("justfile", "check:\n")
    repo.write_test_file("src/app.py", "print('hi')\n")


def _code_only(repo):
    repo.write_test_file("src/app.py", "print('hi')\n")


def _test_lines_deleted(repo):
    repo.write_test_file("tests/test_app.py", "def test_a():\n    assert 1\n")


def _new_test_file(repo):
    repo.write_test_file("tests/test_new.py", "def test_b():\n    assert 1\n")


MANUAL_DELTA = DELTA_ADDED + (
    "\n#### Scenario: [S-DEMO-02b] Frost guard is audible\n"
    "- **GIVEN** frost\n- **THEN** a beep sounds\n- **VERIFY**: manual\n"
)


def _manual_tasks(repo):
    repo.write_test_file("openspec/changes/add-demo/tasks.md", "- [x] done\n")


def _manual_archived(repo):
    (repo.root / DELTA).unlink()
    (repo.root / "openspec/changes/add-demo/tasks.md").unlink()
    repo.write_test_file(ARCHIVED, MANUAL_DELTA)
    repo.write_test_file("openspec/changes/archive/2026-01-31-add-demo/tasks.md", "- [x]\n")
    repo.write_spec("demo", SPEC + MANUAL_DELTA.split("## ADDED Requirements\n", 1)[1])


def _lock_changed(repo):
    entries = accepted(SPEC) | accepted(DELTA_ADDED, "add-demo")
    del entries["S-DEMO-01b"]
    repo.write_lock(entries)


def _lock_added_and_changed(repo):
    other = "sha256:" + "f" * 64
    entries = accepted(SPEC) | accepted(DELTA_ADDED, "add-demo")
    entries |= {"S-DEMO-01a": (other, "add-old"), "S-DEMO-01b": (other, "add-old")}
    repo.write_lock(entries)


def _binary_test_file_changed(repo):
    """`git diff --numstat` prints `-` instead of a count for binary files."""
    (repo.root / "tests/data.bin").write_bytes(b"\x00\x02")


@pytest.mark.parametrize(
    ("change", "line"),
    [
        (_protected, "- protected paths touched: justfile"),
        (_code_only, "- protected paths touched: none"),
        (_test_lines_deleted, "- existing test files with deleted lines: tests/test_app.py (-2)"),
        (_new_test_file, "- existing test files with deleted lines: none"),
        (_manual_tasks, "- manual scenarios to tick: S-DEMO-02b"),
        (_manual_archived, "- manual scenarios to tick: S-DEMO-02b"),
        (_lock_changed, "- trace.lock: added S-DEMO-02a; removed S-DEMO-01b"),
        (
            _lock_added_and_changed,
            "- trace.lock: added S-DEMO-02a; changed S-DEMO-01a, S-DEMO-01b",
        ),
        (_binary_test_file_changed, "- existing test files with deleted lines: none"),
        (_code_only, "- trace.lock: unchanged"),
    ],
    ids=[
        "protected",
        "no-protected",
        "test-lines-deleted",
        "new-test-file",
        "manual-in-change",
        "manual-archived",
        "lock-changed",
        "lock-added-and-changed",
        "binary-test-file-changed",
        "lock-unchanged",
    ],
)
def test_S_TRACE_15a_summary_lists_what_a_reviewer_must_not_miss(repo, change, line):
    repo.write_spec("demo", SPEC)
    repo.write_test_file("tests/test_app.py", "def test_a():\n    x = 1\n    y = 2\n    assert 1\n")
    (repo.root / "tests/data.bin").write_bytes(b"\x00\x01\x02")
    entries = accepted(SPEC)
    if change in (_manual_tasks, _manual_archived):
        repo.write_delta("add-demo", "demo", MANUAL_DELTA)
        repo.write_test_file("openspec/changes/add-demo/tasks.md", "- [ ] todo\n")
        entries |= accepted(MANUAL_DELTA, "add-demo")
    repo.write_lock(entries)
    repo.git_commit()
    change(repo)
    repo.git_branch_commit("feature")
    repo.run("check", "--base", "main", "--summary", "build/summary.md")
    summary = (repo.root / "build/summary.md").read_text(encoding="utf-8")
    assert line in summary.splitlines(), summary


def test_S_TRACE_15b_summary_is_warnings_only(based):
    _protected(based)
    based.git_branch_commit("feature")
    plain = based.run("check", "--base", "main")
    (based.root / "build/summary.md").write_text("earlier\n", encoding="utf-8")
    assert based.run("check", "--base", "main", "--summary", "build/summary.md") == plain
    summary = (based.root / "build/summary.md").read_text(encoding="utf-8")
    assert summary.startswith("earlier\n")
    assert "- protected paths touched: justfile" in summary


def test_S_TRACE_15b_summary_needs_base(based):
    code, out = based.run("check", "--summary", "build/summary.md")
    assert code == 2
    assert out.strip().splitlines() == ["specward: error: --summary needs --base"]
