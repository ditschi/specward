"""`specward check --junit`: S-TRACE-10a…12d, 14a, 16a."""

import os
import shutil
import subprocess

import pytest
from test_check import DELTA_ADDED, SPEC, accepted

OPENS = "test_S_DEMO_01a_opens"


@pytest.fixture(autouse=True)
def in_repo(repo, monkeypatch):
    """`--junit` paths are relative to the current directory, like any CLI file argument."""
    monkeypatch.chdir(repo.root)


@pytest.fixture
def demo(repo):
    repo.write_spec("demo", SPEC)
    repo.write_lock(accepted(SPEC))
    return repo


@pytest.mark.parametrize(
    ("cases", "error"),
    [
        ([(OPENS, "passed")], None),
        ([(f"{OPENS}[low]", "passed"), (f"{OPENS}[high]", "passed")], None),
        ([(f"{OPENS}[low]", "passed"), (f"{OPENS}[high]", "failed")], "failed"),
        ([(OPENS, "skipped")], "skipped"),
        ([(OPENS, "error")], "error"),
        ([], "no test"),
    ],
    ids=["passed", "all-params-passed", "one-param-failed", "skipped", "error", "no-test"],
)
def test_S_TRACE_10a_test_case_outcomes_decide_the_proof(demo, cases, error):
    demo.write_junit(cases)
    code, out = demo.run("check", "--junit", "build/junit.xml")
    if error is None:
        assert code == 0, out
        assert "S-DEMO-01a" not in out
    else:
        assert code == 1, out
        assert f"S-DEMO-01a: not proven ({error})" in out


def test_S_TRACE_10b_manual_and_delta_scenarios_need_no_test_case(demo):
    demo.write_delta("add-demo", "demo", DELTA_ADDED)
    demo.write_junit([(OPENS, "passed")])
    code, out = demo.run("check", "--junit", "build/junit.xml")
    assert code == 0, out
    assert "S-DEMO-01b" not in out
    assert "S-DEMO-02a" not in out


THREE = SPEC.replace(
    "#### Scenario: [S-DEMO-01b]",
    "#### Scenario: [S-DEMO-01c] Valve closes above band\n"
    "- **GIVEN** valve open\n- **WHEN** temperature rises to 21.4\n"
    "- **THEN** the valve closes\n- **VERIFY**: test\n\n#### Scenario: [S-DEMO-01b]",
)


@pytest.mark.parametrize("flags", [(), ("--base", "main")], ids=["default", "base"])
def test_S_TRACE_10c_summary_counts_verified_and_manual_scenarios(repo, flags):
    repo.write_spec("demo", THREE)
    repo.write_lock(accepted(THREE))
    repo.write_junit([(OPENS, "passed"), ("test_S_DEMO_01c_closes", "passed")])
    repo.write_test_file(
        "tests/test_demo.py",
        f"def {OPENS}():\n    assert True\n\n\ndef test_S_DEMO_01c_closes():\n    assert True\n",
    )
    repo.git_commit()
    code, out = repo.run("check", "--junit", "build/junit.xml", *flags)
    assert code == 0, out
    assert out.count("\n") == 1, out
    assert "3 spec scenarios (3 accepted, 2 verified, 1 manual)" in out
    assert "verification not checked" not in out


@pytest.mark.parametrize(
    ("report", "code", "lines"),
    [
        (None, 2, 1),
        ("<testsuites><testsuite>", 1, 2),
        ("<html><body/></html>", 1, 2),
    ],
    ids=["missing", "not-xml", "wrong-root"],
)
def test_S_TRACE_10d_unreadable_report(demo, report, code, lines):
    if report is not None:
        demo.write_junit(report)
    got, out = demo.run("check", "--junit", "build/junit.xml")
    assert got == code, out
    assert len(out.splitlines()) == lines, out
    if code == 1:
        assert "build/junit.xml: not a JUnit report" in out


RUST = f"tests::{OPENS}"
GRADLE = f"{OPENS}()"


@pytest.mark.parametrize(
    ("files", "error"),
    [
        ({"rust.xml": [(RUST, "passed")], "gradle/TEST-Valve.xml": [(GRADLE, "passed")]}, None),
        (
            {"rust.xml": [(RUST, "passed")], "gradle/TEST-Valve.xml": [(GRADLE, "failed")]},
            "S-DEMO-01a: not proven (failed)",
        ),
        ({"rust.xml": [(RUST, "passed")], "notes.txt": "no report"}, None),
        (
            {"rust.xml": [(RUST, "passed")], "broken.xml": "<testsuites><testsuite>"},
            "build/junit/broken.xml: not a JUnit report",
        ),
    ],
    ids=["merged", "one-failed", "only-xml", "broken"],
)
def test_S_TRACE_10e_a_directory_of_reports_is_merged(demo, files, error):
    for rel, cases in files.items():
        demo.write_junit(cases, path=f"build/junit/{rel}")
    code, out = demo.run("check", "--junit", "build/junit")
    if error is None:
        assert code == 0, out
        assert "FAIL" not in out
    else:
        assert code == 1, out
        assert error in out


def test_S_TRACE_10e_directory_without_reports_is_a_usage_error(demo):
    demo.write_junit("no report", path="build/junit/notes.txt")
    code, out = demo.run("check", "--junit", "build/junit")
    assert code == 2, out
    assert len(out.splitlines()) == 1, out
    assert "--junit build/junit: no JUnit report" in out


@pytest.mark.parametrize(
    ("name", "error"),
    [
        (OPENS, None),
        ("test_S_DEMO_02a_closes[slow]", None),
        ("test_S_DEMO_09z_opens", "test_S_DEMO_09z_opens: unknown scenario S-DEMO-09z"),
        ("test_S_DEMO_1a_opens", "test_S_DEMO_1a_opens: malformed scenario ID"),
        ("test_S_DEMO_01ab_opens", "test_S_DEMO_01ab_opens: malformed scenario ID"),
        ("test_version_flag", None),
    ],
    ids=["spec", "delta", "unknown", "malformed-number", "malformed-letter", "no-id"],
)
def test_S_TRACE_11a_test_case_names_are_checked_against_known_ids(demo, name, error):
    demo.write_delta("add-demo", "demo", DELTA_ADDED)
    demo.write_junit([(name, "passed"), (OPENS, "passed")])
    code, out = demo.run("check", "--junit", "build/junit.xml")
    if error is None:
        assert code == 0, out
    else:
        assert code == 1, out
        assert error in out


NO_TEST = "S-DEMO-01a: not proven (no test)"


@pytest.mark.parametrize(
    ("name", "error"),
    [
        (f"tests::{OPENS}", None),
        ("Test_S_DEMO_01a_opens/low", None),
        (f"{OPENS}()", None),
        ("test_S_DEMO_01a opens", None),
        (f"Valve.{OPENS}", None),
        ("contest_S_DEMO_01a_opens", NO_TEST),
        ("test_s_demo_01a_opens", NO_TEST),
        ("tests::test_S_DEMO_1a_opens", "tests::test_S_DEMO_1a_opens: malformed scenario ID"),
    ],
    ids=["rust", "go-subtest", "junit4", "free-text", "classname", "contest", "lower", "malformed"],
)
def test_S_TRACE_11b_the_id_may_stand_anywhere_in_the_test_case_name(demo, name, error):
    demo.write_junit([(name, "passed")])
    code, out = demo.run("check", "--junit", "build/junit.xml")
    if error is None:
        assert code == 0, out
        assert "FAIL" not in out
    else:
        assert code == 1, out
        assert error in out


HOLLOW = "tests/test_demo.py:4: test_S_DEMO_01a_opens asserts nothing"


@pytest.mark.parametrize(
    ("body", "error"),
    [
        ("assert valve.open", None),
        ('with pytest.raises(ValueError):\n        parse("x")', None),
        ("for v in valves:\n        assert v.open", None),
        ("pass", HOLLOW),
        ('"""Opens the valve."""', HOLLOW),
        ("check_valve(valve)", HOLLOW),
    ],
    ids=["assert", "pytest-raises", "assert-in-loop", "pass", "docstring", "helper"],
)
def test_S_TRACE_12a_hollow_id_tests_fail(demo, body, error):
    demo.write_test_file("tests/test_demo.py", f"import pytest\n\n\ndef {OPENS}():\n    {body}\n")
    demo.write_junit([(OPENS, "passed")])
    code, out = demo.run("check", "--junit", "build/junit.xml")
    if error is None:
        assert code == 0, out
    else:
        assert code == 1, out
        assert error in out


def test_S_TRACE_12b_unparsable_test_file_fails(demo):
    demo.write_test_file("tests/test_demo.py", f"def {OPENS}(:\n")
    demo.write_junit([(OPENS, "passed")])
    code, out = demo.run("check", "--junit", "build/junit.xml")
    assert code == 1, out
    assert "tests/test_demo.py: cannot parse" in out


def test_S_TRACE_12b_unparsable_files_without_id_tokens_are_not_scanned(demo):
    demo.write_test_file("tests/data/broken.py", "def broken(:\n")
    demo.write_junit([(OPENS, "passed")])
    code, out = demo.run("check", "--junit", "build/junit.xml")
    assert code == 0, out
    assert "FAIL" not in out


HOLLOW_RS = f"fn {OPENS}() {{ open(); }}\n"
CATCH2 = "test_S_DEMO_01a opens"


def git_add(repo, rel):
    subprocess.run(["git", "add", rel], cwd=repo.root, check=True)


def test_S_TRACE_12b_unmatched_brace_fails_the_file(demo):
    demo.write_test_file("src/lib.rs", f"fn {OPENS}() {{\n    assert!(open());\n")
    git_add(demo, "src/lib.rs")
    demo.write_junit([(OPENS, "passed")])
    code, out = demo.run("check", "--junit", "build/junit.xml")
    assert code == 1, out
    assert "src/lib.rs: cannot parse" in out


@pytest.mark.parametrize(
    ("rel", "line", "case", "error"),
    [
        ("tests/cli.rs", f"fn {OPENS}() {{ assert_eq!(open(), 1); }}", OPENS, None),
        ("src/lib.rs", f"fn {OPENS}() {{ let _ = open(); }}", OPENS, f"src/lib.rs:1: {OPENS}"),
        (
            "src/lib.rs",
            f'fn {OPENS}() {{ println!("assert {{}}", open()); }}',
            OPENS,
            f"src/lib.rs:1: {OPENS}",
        ),
        (
            "src/lib.rs",
            f"fn {OPENS}() {{ open(); /* assert later */ }}",
            OPENS,
            f"src/lib.rs:1: {OPENS}",
        ),
        ("test/valve_test.cpp", f"TEST(Valve, {OPENS}) {{ EXPECT_TRUE(open()); }}", OPENS, None),
        ("test/valve_test.cpp", f'TEST_CASE("{CATCH2}") {{ REQUIRE(open()); }}', CATCH2, None),
        (
            "test/valve_test.cpp",
            f'TEST_CASE("{CATCH2}") {{ open(); }}',
            CATCH2,
            "test/valve_test.cpp:1: test_S_DEMO_01a",
        ),
        (
            "valve_test.go",
            'func Test_S_DEMO_01a_opens(t *testing.T) { if !open() { t.Fatal("closed") } }',
            "Test_S_DEMO_01a_opens",
            None,
        ),
        ("valve.test.ts", f'test("{CATCH2}", () => {{ expect(open()).toBe(true) }})', CATCH2, None),
        ("ValveTest.kt", f"fun {OPENS}() {{ assertTrue(open()) }}", OPENS, None),
        ("ValveTest.java", f"void {OPENS}() {{ open(); }}", OPENS, f"ValveTest.java:1: {OPENS}"),
    ],
    ids=[
        "rust-assert",
        "rust-hollow",
        "rust-assert-in-string",
        "rust-assert-in-comment",
        "gtest",
        "catch2",
        "catch2-hollow",
        "go",
        "jest",
        "kotlin",
        "java-hollow",
    ],
)
def test_S_TRACE_12c_hollow_id_tests_fail_in_brace_languages(demo, rel, line, case, error):
    demo.write_test_file(rel, line + "\n")
    git_add(demo, rel)
    demo.write_junit([(case, "passed")])
    code, out = demo.run("check", "--junit", "build/junit.xml")
    if error is None:
        assert code == 0, out
        assert "FAIL" not in out
    else:
        assert code == 1, out
        assert f"{error} asserts nothing" in out


@pytest.mark.parametrize("tracked", [True, False], ids=["tracked", "untracked"])
def test_S_TRACE_12d_tracked_and_untracked_files_are_scanned(demo, tracked):
    rel = "src/lib.rs" if tracked else "scratch/demo.rs"
    demo.write_test_file(rel, HOLLOW_RS)
    if tracked:
        git_add(demo, rel)
    demo.write_junit([(OPENS, "passed")])
    code, out = demo.run("check", "--junit", "build/junit.xml")
    assert code == 1, out
    assert f"{rel}:1: {OPENS} asserts nothing" in out


@pytest.mark.parametrize(
    ("rel", "text"),
    [
        ("target/demo.rs", HOLLOW_RS),
        ("Tests/Valve.swift", f"func {OPENS}() {{ open() }}\n"),
    ],
    ids=["ignored", "unknown-extension"],
)
def test_S_TRACE_12d_files_that_are_not_scanned(demo, rel, text):
    demo.write_test_file(".gitignore", "target/\n")
    demo.write_test_file(rel, text)
    demo.write_junit([(OPENS, "passed")])
    code, out = demo.run("check", "--junit", "build/junit.xml")
    assert code == 0, out
    assert "FAIL" not in out


def test_S_TRACE_12d_non_utf8_file_names_are_scanned(demo):
    (demo.root / "src").mkdir()
    (demo.root / "src" / os.fsdecode(b"l\xe9b.rs")).write_text(HOLLOW_RS)
    demo.write_junit([(OPENS, "passed")])
    code, out = demo.run("check", "--junit", "build/junit.xml")
    assert code == 1, out
    assert f"{OPENS} asserts nothing" in out


def test_S_TRACE_12d_junit_outside_a_git_repository_is_a_usage_error(demo):
    demo.write_test_file("src/lib.rs", HOLLOW_RS)
    demo.write_junit([(OPENS, "passed")])
    shutil.rmtree(demo.root / ".git")
    code, out = demo.run("check", "--junit", "build/junit.xml")
    assert code == 2, out
    assert len(out.splitlines()) == 1, out
    assert "--junit needs a git repository" in out


FROST = "test_S_DEMO_02a_closes"


@pytest.mark.parametrize(
    ("cases", "error"),
    [
        ([(FROST, "passed")], False),
        ([(FROST, "failed")], False),
        ([], False),
        ([(FROST, "skipped")], True),
        ([(f"{FROST}[low]", "passed"), (f"{FROST}[high]", "skipped")], True),
    ],
    ids=["passed", "failed", "no-test", "skipped", "one-param-skipped"],
)
def test_S_TRACE_14a_delta_tests_may_be_red_or_missing_not_skipped(demo, cases, error):
    demo.write_delta("add-demo", "demo", DELTA_ADDED)
    demo.write_junit([(OPENS, "passed"), *cases])
    code, out = demo.run("check", "--junit", "build/junit.xml")
    if error:
        assert code == 1, out
        assert out.count("S-DEMO-02a: test skipped") == 1
    else:
        assert code == 0, out


UNCHECKED = f"WARN {OPENS}: assertion not checked"


@pytest.mark.parametrize(
    ("name", "rel", "text", "warning"),
    [
        (f"{OPENS}[low]", "tests/test_demo.py", f"def {OPENS}():\n    assert True\n", False),
        (f"tests::{OPENS}", "src/lib.rs", f"fn {OPENS}() {{ assert!(open()); }}\n", False),
        (CATCH2, "test/valve_test.cpp", f'TEST_CASE("{CATCH2}") {{ REQUIRE(open()); }}\n', False),
        (OPENS, "Tests/Valve.swift", f"func {OPENS}() {{ XCTAssert(open()) }}\n", True),
        (OPENS, None, None, True),
    ],
    ids=["python", "rust", "catch2", "unknown-extension", "no-source"],
)
def test_S_TRACE_16a_id_tests_without_a_checked_source_warn(demo, name, rel, text, warning):
    if rel is not None:
        demo.write_test_file(rel, text)
    demo.write_junit([(name, "passed")])
    code, out = demo.run("check", "--junit", "build/junit.xml")
    assert code == 0, out
    if warning:
        assert out.splitlines()[0] == UNCHECKED, out
        assert len(out.splitlines()) == 2, out
    else:
        assert len(out.splitlines()) == 1, out
