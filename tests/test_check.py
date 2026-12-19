"""`specward check`: S-TRACE-04a…08a."""

import os
import shutil

import pytest
from conftest import Terminal

from specward import spec

SPEC = """\
# Capability: demo

### Requirement: R-DEMO-01 Valve control
WHILE heating is on, the system SHALL open the valve below the band.

#### Scenario: [S-DEMO-01a] Valve opens below band
- **GIVEN** setpoint 21.0, valve closed
- **WHEN** temperature drops to 20.6
- **THEN** the valve opens

| Temp | Before | After |
|---|---|---|
| 20.6 | zu | auf |

- **VERIFY**: test

#### Scenario: [S-DEMO-01b] No flapping
- **GIVEN** any temperature sequence
- **THEN** the valve switches at most once per band crossing
- **VERIFY**: manual
"""

# Active change `add-demo`: S-DEMO-01a with a reworded THEN line.
DELTA_MODIFIED = """\
## MODIFIED Requirements

### Requirement: R-DEMO-01 Valve control
WHILE heating is on, the system SHALL open the valve below the band.

#### Scenario: [S-DEMO-01a] Valve opens below band
- **GIVEN** setpoint 21.0, valve closed
- **WHEN** temperature drops to 20.6
- **THEN** the valve opens within 5 s

| Temp | Before | After |
|---|---|---|
| 20.6 | zu | auf |

- **VERIFY**: test
"""

DELTA_ADDED = """\
## ADDED Requirements

### Requirement: R-DEMO-02 Frost guard
WHEN the temperature falls below 5.0, the system SHALL open the valve.

#### Scenario: [S-DEMO-02a] Frost guard opens the valve
- **GIVEN** valve closed
- **WHEN** temperature drops to 4.9
- **THEN** the valve opens
- **VERIFY**: test
"""

BAD_HASH = "sha256:" + "0" * 64


def hashes(text: str) -> dict[str, str]:
    return {s.id: s.text_hash for s in spec.parse(text, "x").scenarios}


def accepted(text: str, change_id: str = "add-old", only: tuple[str, ...] = ()) -> dict:
    """Lock entries that accept the scenarios of `text` as they are now."""
    return {sid: (h, change_id) for sid, h in hashes(text).items() if not only or sid in only}


def test_S_TRACE_04a_unchanged_accepted_scenarios_pass(repo):
    repo.write_spec("demo", SPEC)
    repo.write_lock(accepted(SPEC))
    code, out = repo.run("check")
    assert code == 0
    assert len(out.splitlines()) == 1
    assert out.startswith("check: ok")


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("- **THEN** the valve opens\n", "- **THEN** the valve starts to open\n"),
        ("| 20.6 | zu | auf |", "| 20.6 | zu | zu |"),
        ("- **VERIFY**: test", "- **VERIFY**: manual"),
        ("SHALL open the valve below the band.", "SHALL open the valve under the band."),
        ("R-DEMO-01 Valve control", "R-DEMO-01 Valve regulation"),
    ],
    ids=["then-line", "table-cell", "verify", "requirement-sentence", "requirement-title"],
)
def test_S_TRACE_04b_edits_after_acceptance_are_drift(repo, old, new):
    repo.write_lock(accepted(SPEC))
    assert old in SPEC
    repo.write_spec("demo", SPEC.replace(old, new, 1))
    code, out = repo.run("check")
    assert code == 1
    assert "S-DEMO-01a: text changed since acceptance" in out


def test_S_TRACE_04c_lock_entry_without_scenario_fails(repo):
    repo.write_spec("demo", SPEC)
    repo.write_lock({**accepted(SPEC), "S-DEMO-01c": (BAD_HASH, "add-old")})
    code, out = repo.run("check")
    assert code == 1
    assert "S-DEMO-01c: in trace.lock but scenario not found" in out


def test_S_TRACE_04d_spec_scenarios_without_acceptance_fail(repo):
    repo.write_spec("demo", SPEC)
    repo.write_lock(accepted(SPEC, only=("S-DEMO-01a",)))
    code, out = repo.run("check")
    assert code == 1
    assert "S-DEMO-01b: not accepted" in out
    assert "S-DEMO-01a" not in out


SPEC_NEW = SPEC.replace("- **THEN** the valve opens\n", "- **THEN** the valve opens within 5 s\n")


def _archive(repo):
    changes = repo.root / "openspec" / "changes"
    (changes / "archive").mkdir()
    shutil.move(changes / "add-demo", changes / "archive" / "add-demo")


@pytest.mark.parametrize(
    ("situation", "error"),
    [
        (lambda r: None, None),
        (lambda r: r.write_delta("add-demo", "demo", DELTA_MODIFIED.replace("5 s", "3 s")), True),
        (lambda r: (_archive(r), r.write_spec("demo", SPEC_NEW)), None),
        (_archive, True),
    ],
    ids=["delta-unchanged", "delta-edited", "archived-merged", "archived-not-merged"],
)
def test_S_TRACE_04e_active_change_acceptance_uses_its_delta(repo, situation, error):
    repo.write_spec("demo", SPEC)
    repo.write_delta("add-demo", "demo", DELTA_MODIFIED)
    repo.write_lock({**accepted(SPEC), **accepted(DELTA_MODIFIED, "add-demo")})
    situation(repo)
    code, out = repo.run("check")
    if error is None:
        assert code == 0, out
    else:
        assert code == 1
        assert "S-DEMO-01a: text changed since acceptance" in out


def test_S_TRACE_04e_summary_counts_accepted_delta_scenarios(repo):
    repo.write_spec("demo", SPEC)
    repo.write_delta("add-demo", "demo", DELTA_MODIFIED)
    repo.write_delta("add-frost", "demo", DELTA_ADDED)
    repo.write_lock({**accepted(SPEC), **accepted(DELTA_MODIFIED, "add-demo")})
    code, out = repo.run("check")
    assert code == 0, out
    assert "2 spec scenarios (2 accepted), 2 in active changes (1 accepted)" in out


@pytest.mark.parametrize(
    ("flags", "code"),
    [((), 0), (("--base", "main"), 1)],
    ids=["default", "base"],
)
def test_S_TRACE_05b_open_questions_fail_only_with_base(repo, flags, code):
    text = SPEC.replace("# Capability: demo\n", "# Capability: demo\n\n> OPEN: band width?\n")
    repo.write_spec("demo", text)
    repo.write_lock(accepted(text))
    repo.git_commit()
    got, out = repo.run("check", *flags)
    assert got == code, out
    assert "open question" in out
    assert ("WARN" if code == 0 else "FAIL") in out


@pytest.mark.parametrize(
    ("flags", "code"),
    [((), 0), (("--base", "main"), 1)],
    ids=["default", "base"],
)
def test_S_TRACE_05c_draft_delta_scenarios_fail_only_with_base(repo, flags, code):
    repo.write_spec("demo", SPEC)
    repo.write_delta("add-demo", "demo", DELTA_ADDED)
    repo.write_lock(accepted(SPEC))
    repo.git_commit()
    got, out = repo.run("check", *flags)
    assert got == code, out
    if code == 1:
        assert "S-DEMO-02a: draft in active change add-demo" in out
        assert "verification not checked" in out.splitlines()[-1]
    else:
        assert "S-DEMO-02a" not in out


SYMLINKED = [
    "openspec/specs/demo/spec.md",
    "openspec/specs/demo",
    "openspec/changes/add-demo",
    "openspec/trace.lock",
]


@pytest.mark.parametrize("target", ["inside", "outside"])
@pytest.mark.parametrize("rel", SYMLINKED, ids=SYMLINKED)
def test_S_TRACE_07a_symlinks_are_rejected(repo, rel, target):
    repo.write_spec("demo", SPEC)
    repo.write_delta("add-demo", "demo", DELTA_ADDED)
    repo.write_lock(accepted(SPEC))
    link = repo.root / rel
    dest = (repo.root if target == "inside" else repo.root.parent) / "moved"
    shutil.move(link, dest)
    os.symlink(dest, link)
    code, out = repo.run("check")
    assert code == 1
    assert "symlink not allowed" in out
    assert rel in out


@pytest.mark.parametrize(
    ("change_id", "ok"),
    [
        ("add-demo", True),
        ("fix-2", True),
        ("../outside", False),
        ("Add_Demo", False),
        ("-x", False),
    ],
    ids=["add-demo", "fix-2", "dotdot", "Add_Demo", "dash-x"],
)
def test_S_TRACE_07b_invalid_change_ids_are_rejected(repo, change_id, ok):
    # As argument of `specward accept`.
    code, out = repo.accept(change_id, Terminal(answer="no"))
    if ok:
        assert "invalid change ID" not in out
    else:
        assert code == 2
        assert "invalid change ID" in out

    # As folder name under openspec/changes/ (not representable for "../outside").
    if "/" not in change_id:
        repo.write_delta(change_id, "demo", DELTA_ADDED)
        code, out = repo.run("check")
        if ok:
            assert code == 0, out
        else:
            assert code == 1
            assert "invalid change ID" in out


def spec_with(n: int) -> str:
    """A spec with n scenarios, 26 per requirement."""
    parts = []
    for i in range(n):
        req, letter = divmod(i, 26)
        if letter == 0:
            parts.append(f"### Requirement: R-DEMO-{req + 1:02d} Rule {req + 1}\n")
            parts.append("WHEN x, the system SHALL y.\n\n")
        parts.append(f"#### Scenario: [S-DEMO-{req + 1:02d}{chr(97 + letter)}] Case {i}\n")
        parts.append("- **THEN** y\n- **VERIFY**: test\n\n")
    return "".join(parts)


def _drifted(repo, n: int):
    text = spec_with(n)
    repo.write_spec("demo", text)
    repo.write_lock({sid: (BAD_HASH, "add-old") for sid in hashes(text)})


def _clean(repo):
    repo.write_spec("demo", SPEC)
    repo.write_lock(accepted(SPEC))


def _clean_git(repo):
    _clean(repo)
    repo.git_commit()


@pytest.mark.parametrize(
    ("setup", "argv", "code", "n_lines"),
    [
        (_clean, (), 0, 1),
        (lambda r: _drifted(r, 3), (), 1, 4),
        (lambda r: _drifted(r, 60), (), 1, 40),
        (lambda r: None, ("--root-empty",), 2, 1),
        (_clean_git, ("--base", "nope"), 2, 1),
    ],
    ids=["no-problems", "3-drifted", "60-drifted", "root-without-openspec", "unknown-base"],
)
def test_S_TRACE_08a_output_length_and_exit_codes(repo, tmp_path, setup, argv, code, n_lines):
    setup(repo)
    if argv == ("--root-empty",):
        (tmp_path / "empty").mkdir()
        got, out = repo.run("check", root=tmp_path / "empty")
    else:
        got, out = repo.run("check", *argv)
    lines = out.splitlines()
    assert got == code, out
    if n_lines is not None:
        assert len(lines) == n_lines
    if code == 1:
        n_drift = min(n_lines - 1, 38)
        assert all("text changed since acceptance" in line for line in lines[:n_drift])
        assert lines[-1].startswith("check: FAIL")
    if n_lines == 40:
        assert lines[38] == "… 22 more"
