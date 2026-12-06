# Delta: spec-trace (generalize-test-proof)

Terms as in `openspec/specs/spec-trace/spec.md`, except that a test case *carries* a scenario ID
as defined in R-TRACE-11 below (this replaces the definition in the spec's term list when the
change is archived). *ID token*: `test_S_AREA_NNx` or `Test_S_AREA_NNx` with the boundaries of
R-TRACE-11. *Test name* of an ID token: the longest run of letters, digits and `_` that starts at
the token.

## MODIFIED Requirements

### Requirement: R-TRACE-10 Passing test proof for accepted scenarios
WHEN `specward check --junit PATH` runs, the system SHALL read the test cases of PATH — a JUnit
report, or a directory whose `*.xml` files (recursively) are all read as JUnit reports and merged —
and SHALL require for every spec scenario with `VERIFY: test` at least one test case that carries
its ID, and SHALL fail the scenario unless all those test cases passed. `VERIFY: manual` scenarios
and delta scenarios need no test case.

#### Scenario: [S-TRACE-10a] Test case outcomes decide the proof
- **GIVEN** accepted spec scenario `S-DEMO-01a` with `VERIFY: test`
- **WHEN** `specward check --junit build/junit.xml` runs with the test cases below in the report
- **THEN** the result is as in the table

| Test cases in the report | Result |
|---|---|
| `test_S_DEMO_01a_opens` passed | ok |
| `test_S_DEMO_01a_opens[low]` passed, `test_S_DEMO_01a_opens[high]` passed | ok |
| `test_S_DEMO_01a_opens[low]` passed, `test_S_DEMO_01a_opens[high]` failed | error "S-DEMO-01a: not proven (failed)" |
| `test_S_DEMO_01a_opens` skipped (also how pytest reports xfail) | error "S-DEMO-01a: not proven (skipped)" |
| `test_S_DEMO_01a_opens` error | error "S-DEMO-01a: not proven (error)" |
| no test case carrying `S-DEMO-01a` | error "S-DEMO-01a: not proven (no test)" |

- **VERIFY**: test

#### Scenario: [S-TRACE-10b] Manual and delta scenarios need no test case
- **GIVEN** a report without any test case carrying the scenarios below
- **WHEN** `specward check --junit build/junit.xml` runs
- **THEN** none of them is an error

| Scenario |
|---|
| accepted spec scenario `S-DEMO-01b` with `VERIFY: manual` |
| draft scenario `S-DEMO-02a` with `VERIFY: test`, ADDED in active change `add-demo` |

- **VERIFY**: test

#### Scenario: [S-TRACE-10c] Summary counts verified and manual scenarios
- **GIVEN** three accepted spec scenarios: two with `VERIFY: test` and a passing test case each, one with `VERIFY: manual`
- **WHEN** `specward check --junit build/junit.xml` runs, with and without `--base main`
- **THEN** both runs print one line that contains "3 spec scenarios (3 accepted, 2 verified, 1 manual)"
- **AND** neither line contains "verification not checked"
- **VERIFY**: test

#### Scenario: [S-TRACE-10d] Unreadable report
- **GIVEN** the `--junit` argument below
- **WHEN** `specward check --junit <file>` runs
- **THEN** output and exit code are as in the table

| `--junit` file | Output | Exit code |
|---|---|---|
| does not exist | 1 usage error line | 2 |
| is not well-formed XML | error "build/junit.xml: not a JUnit report" + 1 summary line | 1 |
| root element is neither `testsuites` nor `testsuite` | error "build/junit.xml: not a JUnit report" + 1 summary line | 1 |

- **VERIFY**: test

#### Scenario: [S-TRACE-10e] A directory of reports is merged
- **GIVEN** accepted spec scenario `S-DEMO-01a` with `VERIFY: test` and the directory `build/junit/` with the content below
- **WHEN** `specward check --junit build/junit` runs
- **THEN** the result is as in the table (ok: exit code 0 and no error line; error: exit code 1 and the output contains the line)

| Content of `build/junit/` | Result |
|---|---|
| `rust.xml` with `tests::test_S_DEMO_01a_opens` passed, `gradle/TEST-Valve.xml` with `test_S_DEMO_01a_opens()` passed | ok |
| `rust.xml` with `tests::test_S_DEMO_01a_opens` passed, `gradle/TEST-Valve.xml` with `test_S_DEMO_01a_opens()` failed | error "S-DEMO-01a: not proven (failed)" |
| `rust.xml` with `tests::test_S_DEMO_01a_opens` passed, `notes.txt` | ok (only `*.xml` files are read) |
| `rust.xml` with `tests::test_S_DEMO_01a_opens` passed, `broken.xml` not well-formed XML | error "build/junit/broken.xml: not a JUnit report" |
| no `*.xml` file | 1 usage error line, exit code 2 |

- **VERIFY**: test

### Requirement: R-TRACE-11 Test cases with unknown or malformed IDs
A test case carries scenario ID `S-AREA-NNx` when its name contains `test_S_AREA_NNx` or
`Test_S_AREA_NNx` that starts at the beginning of the name or after a character other than a
letter, digit or `_`, and ends at the end of the name or before a character other than a letter or
digit; the first `test_S_` or `Test_S_` at such a start decides. WHEN `specward check --junit PATH`
runs, the system SHALL fail every test case whose name contains `test_S_` or `Test_S_` at such a
start without a well-formed scenario ID there, and every test case that carries an ID which is
neither a spec scenario nor an ADDED or MODIFIED scenario of an active change.

#### Scenario: [S-TRACE-11a] Test case names are checked against known IDs
- **GIVEN** spec scenario `S-DEMO-01a` and active change `add-demo` with ADDED scenario `S-DEMO-02a`
- **WHEN** `specward check --junit build/junit.xml` runs with the passed test case below in the report
- **THEN** the result is as in the table

| Test case name | Result |
|---|---|
| `test_S_DEMO_01a_opens` | ok |
| `test_S_DEMO_02a_closes[slow]` | ok |
| `test_S_DEMO_09z_opens` | error "test_S_DEMO_09z_opens: unknown scenario S-DEMO-09z" |
| `test_S_DEMO_1a_opens` | error "test_S_DEMO_1a_opens: malformed scenario ID" |
| `test_S_DEMO_01ab_opens` | error "test_S_DEMO_01ab_opens: malformed scenario ID" |
| `test_version_flag` | ok (carries no ID) |

- **VERIFY**: test

#### Scenario: [S-TRACE-11b] The ID may stand anywhere in the test case name
- **GIVEN** accepted spec scenario `S-DEMO-01a` with `VERIFY: test`, and a report whose only test case passed and has the name below
- **WHEN** `specward check --junit build/junit.xml` runs
- **THEN** the result is as in the table (ok: exit code 0 and no error line; error: exit code 1 and the output contains the line)

| Test case name | Result |
|---|---|
| `tests::test_S_DEMO_01a_opens` | ok |
| `Test_S_DEMO_01a_opens/low` | ok |
| `test_S_DEMO_01a_opens()` | ok |
| `test_S_DEMO_01a opens` | ok |
| `Valve.test_S_DEMO_01a_opens` | ok |
| `contest_S_DEMO_01a_opens` | error "S-DEMO-01a: not proven (no test)" |
| `test_s_demo_01a_opens` | error "S-DEMO-01a: not proven (no test)" |
| `tests::test_S_DEMO_1a_opens` | error "tests::test_S_DEMO_1a_opens: malformed scenario ID" |

- **VERIFY**: test

### Requirement: R-TRACE-12 ID tests must assert something
WHEN `specward check --junit PATH` runs, the system SHALL scan every file that git tracks or that
is untracked and not ignored, whose extension is in the table below and whose text contains an ID
token with a well-formed scenario ID. Python files SHALL be parsed; a file that does not parse
fails, and so does every function whose name carries a scenario ID and whose body contains neither
an `assert` statement nor a call to `pytest.raises`. In the other languages, for every ID token the
*body* runs from the first `{` after the token to its matching `}`, where braces inside
double-quoted strings, `//` comments and `/* */` comments do not count; the body SHALL contain one
of the language's assertion tokens outside such strings and comments, and a token without a
matching `}` fails the file. Outside a git repository `--junit` is a usage error.

| Language | Extensions | Assertion tokens |
|---|---|---|
| Python | `.py` | `assert` statement, `pytest.raises` call (parsed) |
| Rust | `.rs` | `assert` |
| C, C++ | `.c` `.h` `.cc` `.cpp` `.cxx` `.hpp` | `EXPECT_` `ASSERT_` `REQUIRE` `CHECK` `TEST_ASSERT` `assert(` |
| Go | `.go` | `.Error(` `.Errorf(` `.Fatal(` `.Fatalf(` `.Fail(` `.FailNow(` `assert.` `require.` |
| JavaScript, TypeScript | `.js` `.mjs` `.ts` `.tsx` | `expect(` `assert` |
| Kotlin, Java | `.kt` `.java` | `assert` `should` `verify` |

#### Scenario: [S-TRACE-12a] Hollow ID tests fail
- **GIVEN** `tests/test_demo.py` with function `test_S_DEMO_01a_opens` whose body is as below, and a passing test case for it in the report
- **WHEN** `specward check --junit build/junit.xml` runs
- **THEN** the result is as in the table

| Body | Result |
|---|---|
| `assert valve.open` | ok |
| `with pytest.raises(ValueError): parse("x")` | ok |
| `for v in valves: assert v.open` | ok |
| `pass` | error naming `tests/test_demo.py`, the line of the `def` and "test_S_DEMO_01a_opens asserts nothing" |
| a docstring only | error "… asserts nothing" |
| `check_valve(valve)` (the helper asserts) | error "… asserts nothing" |

- **VERIFY**: test

#### Scenario: [S-TRACE-12b] Unparsable files with ID tests fail
- **GIVEN** a tracked file with the content below
- **WHEN** `specward check --junit build/junit.xml` runs
- **THEN** the result is as in the table

| File and content | Result |
|---|---|
| `tests/test_demo.py`: `def test_S_DEMO_01a_opens(:` | error "tests/test_demo.py: cannot parse" |
| `src/lib.rs`: `fn test_S_DEMO_01a_opens() {` and no matching `}` | error "src/lib.rs: cannot parse" |
| `tests/data/broken.py`: `def broken(:` (no ID token) | no error (the file is not scanned) |

- **VERIFY**: test

#### Scenario: [S-TRACE-12c] Hollow ID tests fail in brace languages
- **GIVEN** a tracked file whose line 1 is as below, and a passing test case for `S-DEMO-01a` in the report
- **WHEN** `specward check --junit build/junit.xml` runs
- **THEN** the result is as in the table (ok: exit code 0 and no error line; error: exit code 1 and the output contains the line)

| File and line 1 | Result |
|---|---|
| `tests/cli.rs`: `fn test_S_DEMO_01a_opens() { assert_eq!(open(), 1); }` | ok |
| `src/lib.rs`: `fn test_S_DEMO_01a_opens() { let _ = open(); }` | error "src/lib.rs:1: test_S_DEMO_01a_opens asserts nothing" |
| `src/lib.rs`: `fn test_S_DEMO_01a_opens() { println!("assert {}", open()); }` | error "src/lib.rs:1: test_S_DEMO_01a_opens asserts nothing" |
| `src/lib.rs`: `fn test_S_DEMO_01a_opens() { open(); /* assert later */ }` | error "src/lib.rs:1: test_S_DEMO_01a_opens asserts nothing" |
| `test/valve_test.cpp`: `TEST(Valve, test_S_DEMO_01a_opens) { EXPECT_TRUE(open()); }` | ok |
| `test/valve_test.cpp`: `TEST_CASE("test_S_DEMO_01a opens") { REQUIRE(open()); }` | ok |
| `test/valve_test.cpp`: `TEST_CASE("test_S_DEMO_01a opens") { open(); }` | error "test/valve_test.cpp:1: test_S_DEMO_01a asserts nothing" |
| `valve_test.go`: `func Test_S_DEMO_01a_opens(t *testing.T) { if !open() { t.Fatal("closed") } }` | ok |
| `valve.test.ts`: `test("test_S_DEMO_01a opens", () => { expect(open()).toBe(true) })` | ok |
| `ValveTest.kt`: `fun test_S_DEMO_01a_opens() { assertTrue(open()) }` | ok |
| `ValveTest.java`: `void test_S_DEMO_01a_opens() { open(); }` | error "ValveTest.java:1: test_S_DEMO_01a_opens asserts nothing" |

- **VERIFY**: test

#### Scenario: [S-TRACE-12d] Which files are scanned
- **GIVEN** a git repository with the file below, each containing `fn test_S_DEMO_01a_opens() { open(); }` (or the same hollow test in the file's language), and a passing test case for `S-DEMO-01a` in the report
- **WHEN** `specward check --junit build/junit.xml` runs
- **THEN** the result is as in the table

| File | Result |
|---|---|
| `src/lib.rs`, tracked | error "src/lib.rs:1: test_S_DEMO_01a_opens asserts nothing" |
| `scratch/demo.rs`, untracked and not ignored | error "scratch/demo.rs:1: test_S_DEMO_01a_opens asserts nothing" |
| `target/demo.rs`, ignored by `.gitignore` | no error (not scanned) |
| `Tests/Valve.swift` (extension not in the table) | no error (not scanned; see R-TRACE-16) |
| any of the above, but the root is not a git repository | 1 usage error line, exit code 2 |

- **VERIFY**: test

## ADDED Requirements

### Requirement: R-TRACE-16 Unchecked ID tests warn
WHEN `specward check --junit PATH` runs, the system SHALL warn "<test name>: assertion not checked"
once per test name of a test case that carries a scenario ID when the R-TRACE-12 scan found no
function (Python) or ID token (other languages) with that test name. The warning SHALL NOT change
the exit code.

#### Scenario: [S-TRACE-16a] ID tests without a checked source warn
- **GIVEN** accepted spec scenario `S-DEMO-01a` with `VERIFY: test`, and a report whose only test case passed and has the name below
- **WHEN** `specward check --junit build/junit.xml` runs with the source below
- **THEN** output and exit code are as in the table

| Test case name | Source | Output | Exit code |
|---|---|---|---|
| `test_S_DEMO_01a_opens[low]` | `tests/test_demo.py` defines `test_S_DEMO_01a_opens` with an `assert` | 1 summary line | 0 |
| `tests::test_S_DEMO_01a_opens` | `src/lib.rs`: `fn test_S_DEMO_01a_opens() { assert!(open()); }` | 1 summary line | 0 |
| `test_S_DEMO_01a opens` | `test/valve_test.cpp`: `TEST_CASE("test_S_DEMO_01a opens") { REQUIRE(open()); }` | 1 summary line | 0 |
| `test_S_DEMO_01a_opens` | only in `Tests/Valve.swift` | warning "test_S_DEMO_01a_opens: assertion not checked" + 1 summary line | 0 |
| `test_S_DEMO_01a_opens` | no file contains it | warning "test_S_DEMO_01a_opens: assertion not checked" + 1 summary line | 0 |

- **VERIFY**: test
