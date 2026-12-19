"""`specward accept`: S-TRACE-09a…09c."""

import re
import tomllib

import pytest
from conftest import Terminal

OLD_HASH = "sha256:" + "1" * 64

DELTA = """\
## ADDED Requirements

### Requirement: R-DEMO-02 Frost guard
WHEN the temperature falls below 5.0, the system SHALL open the valve.

#### Scenario: [S-DEMO-02a] Frost guard opens the valve
- **THEN** the valve opens
- **VERIFY**: test

## MODIFIED Requirements

### Requirement: R-DEMO-01 Valve control
WHILE heating is on, the system SHALL open the valve below the band.

#### Scenario: [S-DEMO-01a] Valve opens below band
- **THEN** the valve opens within 5 s
- **VERIFY**: test

## REMOVED Requirements

### Requirement: R-DEMO-01 Valve control
WHILE heating is on, the system SHALL open the valve below the band.

#### Scenario: [S-DEMO-01b] No flapping
- **THEN** the valve switches at most once per band crossing
- **VERIFY**: manual
"""


@pytest.fixture
def demo(repo):
    repo.write_delta("add-demo", "demo", DELTA)
    repo.write_lock({"S-DEMO-01a": (OLD_HASH, "add-old"), "S-DEMO-01b": (OLD_HASH, "add-old")})
    return repo


@pytest.mark.parametrize(
    "term",
    [Terminal(answer=None, tty=False), Terminal(answer=None, ci=True)],
    ids=["stdin-not-tty", "ci-env-set"],
)
def test_S_TRACE_09a_refuses_to_run_without_a_human(demo, term):
    before = demo.lock_path.read_bytes()
    code, out = demo.accept("add-demo", term)
    assert code == 2
    assert "accept is a human action" in out
    assert demo.lock_path.read_bytes() == before


def _listed_hashes(out: str) -> dict[str, str]:
    """Hash prefixes `accept` shows the human, by scenario ID."""
    return dict(re.findall(r"^\s+\w+\s+(S-\S+)\s.*\s([0-9a-f]{12})$", out, re.MULTILINE))


@pytest.mark.parametrize(
    "answer",
    ["yes", " yes ", "y", "", "no"],
    ids=["yes", "yes-padded", "y", "empty", "no"],
)
def test_S_TRACE_09b_only_yes_writes_the_lock(demo, answer):
    before = demo.lock_path.read_bytes()
    code, out = demo.accept("add-demo", Terminal(answer=answer))
    assert out.count('Type "yes"') == 1
    if answer.strip() != "yes":
        assert code == 1
        assert demo.lock_path.read_bytes() == before
        return
    assert code == 0
    table = tomllib.loads(demo.lock_path.read_text(encoding="utf-8"))["scenarios"]
    assert table["S-DEMO-01b"] == {"text_hash": OLD_HASH, "change_id": "add-old"}
    assert {sid: e["change_id"] for sid, e in table.items()} == {
        "S-DEMO-02a": "add-demo",
        "S-DEMO-01a": "add-demo",
        "S-DEMO-01b": "add-old",
    }
    shown = _listed_hashes(out)
    assert shown.keys() == {"S-DEMO-02a", "S-DEMO-01a"}
    for sid, prefix in shown.items():
        assert table[sid]["text_hash"][7:19] == prefix
    _, check_out = demo.run("check")
    assert "S-DEMO-02a" not in check_out
    assert "S-DEMO-01a" not in check_out


ADDED_ONLY = DELTA.split("## MODIFIED")[0]


@pytest.mark.parametrize(
    ("change_id", "delta", "code", "reason"),
    [
        ("add-missing", None, 2, "unknown change"),
        ("add-demo", ADDED_ONLY + "\n> OPEN: which threshold?\n", 1, "open question"),
        ("add-demo", ADDED_ONLY.replace("- **VERIFY**: test\n", ""), 1, "missing VERIFY"),
        (
            "add-demo",
            "## REMOVED Requirements" + DELTA.split("## REMOVED Requirements")[1],
            1,
            "nothing to accept",
        ),
    ],
    ids=["unknown-change", "open-question", "parse-error", "nothing-to-accept"],
)
def test_S_TRACE_09c_refuses_changes_that_are_not_ready(repo, change_id, delta, code, reason):
    if delta is not None:
        repo.write_delta(change_id, "demo", delta)
    repo.write_lock({"S-DEMO-01b": (OLD_HASH, "add-old")})
    before = repo.lock_path.read_bytes()
    got, out = repo.accept(change_id, Terminal(answer=None))
    assert got == code
    assert reason in out
    assert repo.lock_path.read_bytes() == before
