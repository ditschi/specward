# Capability: spec-trace

Static part of the gate `specward check` (DESIGN §6): parse specs, hash scenario text, keep
`openspec/trace.lock`, and fail on drift, missing IDs, invalid `VERIFY` lines and lock tampering;
with `--junit`, match test results to scenarios (test proof).

Terms used below: *spec scenario* = scenario in `openspec/specs/*/spec.md`; *delta scenario* =
scenario in an active change `openspec/changes/<id>/specs/*/spec.md` (`<id>` ≠ `archive`);
*accepted* = the scenario ID has an entry in `trace.lock` whose `text_hash` equals the current hash;
*draft* = no lock entry. A test case *carries* a scenario ID as defined in
R-TRACE-11. *ID token*: `test_S_AREA_NNx` or `Test_S_AREA_NNx` with the boundaries of R-TRACE-11.
*Test name* of an ID token: the longest run of letters, digits and `_` that starts at the token.

### Requirement: R-TRACE-01 Parse the spec format strictly
WHEN `specward check` reads spec and delta files, the system SHALL extract every requirement
and scenario with ID, title, delta section and verification method, and SHALL report an error for
every heading, ID, `VERIFY` line or front matter line that does not follow the format.

#### Scenario: [S-TRACE-01a] Well-formed spec is parsed completely
- **GIVEN** a spec file with front matter `owner: human`, requirement `R-DEMO-01` and two scenarios
- **WHEN** the parser reads it
- **THEN** it returns these scenarios with their fields and reports no errors

| Scenario ID | Title | Requirement | VERIFY |
|---|---|---|---|
| S-DEMO-01a | Valve opens below band | R-DEMO-01 | test |
| S-DEMO-01b | No flapping | R-DEMO-01 | manual |

- **VERIFY**: test

#### Scenario: [S-TRACE-01b] Malformed scenario or requirement headings are errors
- **GIVEN** a spec file containing one of the headings below
- **WHEN** `specward check` runs
- **THEN** it fails with an error naming the file and line of that heading

| Heading line |
|---|
| `#### Scenario: Valve opens` |
| `#### Scenario: [s-demo-01a] Valve opens` |
| `#### Scenario: [S-DEMO-1a] Valve opens` |
| `#### Scenario: [S-DEMO-01] Valve opens` |
| `#### Scenario: S-DEMO-01a Valve opens` |
| `##### Scenario: [S-DEMO-01a] Valve opens` |
| `#### scenario: [S-DEMO-01a] Valve opens` |
| `###Requirement: R-DEMO-01 Control` |
| `### Requirement: Control without ID` |

- **VERIFY**: test

#### Scenario: [S-TRACE-01c] Missing, invalid or repeated VERIFY lines are errors
- **GIVEN** a scenario whose VERIFY lines are as in the table
- **WHEN** `specward check` runs
- **THEN** the result is as in the table

| VERIFY lines in the scenario | Result |
|---|---|
| `- **VERIFY**: test` | ok |
| `- **VERIFY**: manual` | ok |
| (none) | error "missing VERIFY" |
| `- **VERIFY**: test/example` | error "invalid VERIFY" |
| `- **VERIFY**: analysis` | error "invalid VERIFY" |
| `- **VERIFY**: test` and `- **VERIFY**: manual` | error "more than one VERIFY" |

- **VERIFY**: test

#### Scenario: [S-TRACE-01d] Duplicate scenario IDs are errors
- **GIVEN** the same scenario ID appears twice, as in the table
- **WHEN** `specward check` runs
- **THEN** the result is as in the table

| First occurrence | Second occurrence | Result |
|---|---|---|
| spec `a/spec.md` | spec `b/spec.md` | error "duplicate ID" |
| spec `a/spec.md` | same file `a/spec.md` | error "duplicate ID" |
| change `x`, ADDED | change `y`, ADDED | error "duplicate ID" |
| spec `a/spec.md` | change `x`, MODIFIED | ok |
| spec `a/spec.md` | change `x`, ADDED | error "ID already exists" |

- **VERIFY**: test

#### Scenario: [S-TRACE-01e] Scenario ID must extend its requirement ID
- **GIVEN** requirement `R-DEMO-01`
- **WHEN** it contains scenario `[S-DEMO-02a]` or `[S-OTHER-01a]`
- **THEN** `specward check` fails with "scenario ID does not match requirement R-DEMO-01"
- **AND** a scenario heading before any requirement heading fails with "scenario outside requirement"
- **VERIFY**: test

#### Scenario: [S-TRACE-01f] Front matter allows only flat key-value lines
- **GIVEN** a spec file starting with a `---` front matter block containing the line below
- **WHEN** `specward check` runs
- **THEN** the result is as in the table

| Front matter line | Result |
|---|---|
| `owner: human` | ok |
| `exec-model: claude-opus-5-5` | ok |
| `owner:` followed by indented `  - human` | error "front matter must be flat key: value" |
| `just text` | error "front matter must be flat key: value" |
| (block opened with `---` but never closed) | error "unterminated front matter" |

- **VERIFY**: test

### Requirement: R-TRACE-02 Text hash ignores whitespace only
The system SHALL compute each scenario's text hash over its requirement heading and text plus the
scenario block (heading to the next heading), normalized so that only whitespace changes keep the
hash, and SHALL format it as `sha256:` followed by 64 lowercase hex digits.

#### Scenario: [S-TRACE-02a] Whitespace-only edits keep the hash
- **GIVEN** any requirement text and scenario block
- **WHEN** whitespace is changed only (indentation, trailing spaces, runs of spaces, blank lines,
  `\r\n` instead of `\n`)
- **THEN** the text hash is identical
- **VERIFY**: test

#### Scenario: [S-TRACE-02b] Any visible edit changes the hash
- **GIVEN** any requirement text and scenario block
- **WHEN** one non-whitespace character is inserted, removed or replaced in either of them,
  including the VERIFY line or a table cell
- **THEN** the text hash differs
- **AND** every hash matches `^sha256:[0-9a-f]{64}$`
- **VERIFY**: test

### Requirement: R-TRACE-03 trace.lock format
The system SHALL store acceptances in `openspec/trace.lock` as TOML with `version = 1` and one table
`[scenarios."<ID>"]` per scenario holding exactly `text_hash` and `change_id`, and SHALL treat any
deviation from this format as a gate failure.

#### Scenario: [S-TRACE-03a] Lock is written in canonical form
- **GIVEN** acceptances for `S-DEMO-01b` and `S-DEMO-01a` from change `add-demo`
- **WHEN** the lock is written
- **THEN** reading it back yields the same entries
- **AND** the file starts with a "generated by specward, do not edit" comment and `version = 1`
- **AND** scenario tables are sorted by ID, so writing the same entries twice gives identical bytes
- **VERIFY**: test

#### Scenario: [S-TRACE-03b] Malformed lock fails the gate
- **GIVEN** a `trace.lock` as in the table
- **WHEN** `specward check` runs
- **THEN** it fails with an error naming `trace.lock` and the reason, and exit code 1

| trace.lock content | Reason |
|---|---|
| not valid TOML | "invalid TOML" |
| `version = 2` | "unsupported lock version" |
| no `version` key | "unsupported lock version" |
| entry with extra key `accepted_by` | "unexpected key" |
| entry without `change_id` | "missing key" |
| `text_hash = "abc123"` | "invalid text_hash" |
| `change_id = "../../etc"` | "invalid change_id" |
| table key `"S-demo-1"` | "invalid scenario ID" |

- **VERIFY**: test

### Requirement: R-TRACE-04 Default check
WHEN `specward check` runs, the system SHALL fail on text drift after acceptance, lock entries
without a scenario, every parse error from R-TRACE-01 and every spec scenario that is not accepted,
and without `--base` SHALL only warn about open questions.

#### Scenario: [S-TRACE-04a] Unchanged accepted scenarios pass
- **GIVEN** spec scenarios `S-DEMO-01a` and `S-DEMO-01b`, both accepted with matching hashes
- **WHEN** `specward check` runs
- **THEN** exit code is 0 and output is exactly one line starting with `check: ok`
- **VERIFY**: test

#### Scenario: [S-TRACE-04b] Edits after acceptance are drift
- **GIVEN** accepted spec scenario `S-DEMO-01a`
- **WHEN** one of the edits below is made and `specward check` runs
- **THEN** it fails with "S-DEMO-01a: text changed since acceptance"

| Edit |
|---|
| THEN line reworded |
| example table cell changed from `auf` to `zu` |
| VERIFY changed from `test` to `manual` |
| requirement sentence of `R-DEMO-01` reworded |
| requirement title changed |

- **VERIFY**: test

#### Scenario: [S-TRACE-04c] Lock entry without scenario fails
- **GIVEN** `trace.lock` has an entry for `S-DEMO-01c`
- **WHEN** no spec file and no active change delta contains `S-DEMO-01c`
- **THEN** `specward check` fails with "S-DEMO-01c: in trace.lock but scenario not found"
- **VERIFY**: test

#### Scenario: [S-TRACE-04d] Spec scenarios without acceptance fail
- **GIVEN** spec scenario `S-DEMO-01a` accepted and `S-DEMO-01b` without lock entry
- **WHEN** `specward check` runs
- **THEN** it fails with "S-DEMO-01b: not accepted"
- **VERIFY**: test

#### Scenario: [S-TRACE-04e] Acceptance of an active change is checked against its delta
- **GIVEN** active change `add-demo` whose delta has MODIFIED scenario `S-DEMO-01a`
- **AND** the lock entry for `S-DEMO-01a` has `change_id = "add-demo"` and the hash of the delta text
- **WHEN** `specward check` runs
- **THEN** the result is as in the table

| Situation | Result |
|---|---|
| delta text unchanged, spec still has the old text | ok |
| delta text edited after acceptance | error "text changed since acceptance" |
| change folder moved to `openspec/changes/archive/` and spec text equals accepted delta text | ok |
| change folder archived but spec text still the old text | error "text changed since acceptance" |

- **VERIFY**: test

### Requirement: R-TRACE-05 Check against a base
WHEN `specward check --base REF` runs, the system SHALL verify that REF names a commit, apply all
default-check rules, and additionally fail every open question and every draft scenario in an active
change, and, when `--junit` is not given, SHALL state in its summary that test verification is not
checked.

#### Scenario: [S-TRACE-05b] Open questions fail only with --base
- **GIVEN** a spec or delta file containing a line starting with `> OPEN:`
- **WHEN** `specward check` runs as below
- **THEN** the result is as in the table

| Invocation | Result |
|---|---|
| `specward check` | ok, warning "open question" |
| `specward check --base main` | error "open question" |

- **VERIFY**: test

#### Scenario: [S-TRACE-05c] Draft delta scenarios fail only with --base
- **GIVEN** active change `add-demo` with ADDED scenario `S-DEMO-02a` without lock entry
- **WHEN** `specward check --base main` runs
- **THEN** it fails with "S-DEMO-02a: draft in active change add-demo"
- **AND** the summary line contains "verification not checked"
- **AND** without `--base` the same repo passes without mentioning `S-DEMO-02a` as error
- **VERIFY**: test

### Requirement: R-TRACE-07 Path safety
The system SHALL read only regular files inside the repository root, SHALL never follow symlinks
for spec, delta or lock files, and SHALL accept only change IDs matching `^[a-z0-9][a-z0-9-]*$`.

#### Scenario: [S-TRACE-07a] Symlinks are rejected
- **GIVEN** one of the paths below is a symlink (target inside or outside the repo)
- **WHEN** `specward check` runs
- **THEN** it fails with "symlink not allowed" naming that path

| Symlinked path |
|---|
| `openspec/specs/demo/spec.md` |
| `openspec/specs/demo` |
| `openspec/changes/add-demo` |
| `openspec/trace.lock` |

- **VERIFY**: test

#### Scenario: [S-TRACE-07b] Invalid change IDs are rejected
- **GIVEN** a change ID as in the table, as argument of `specward accept` or as folder name
  under `openspec/changes/`
- **WHEN** the command runs
- **THEN** the result is as in the table

| Change ID | Result |
|---|---|
| `add-demo` | ok |
| `fix-2` | ok |
| `../outside` | error "invalid change ID" |
| `Add_Demo` | error "invalid change ID" |
| `-x` | error "invalid change ID" |

- **VERIFY**: test

### Requirement: R-TRACE-08 Terse output and exit codes
The system SHALL print one summary line when the check passes, at most 40 lines when it fails,
and SHALL exit with 0 on pass, 1 on gate failure and 2 on usage errors.

#### Scenario: [S-TRACE-08a] Output length and exit codes
- **GIVEN** a repository in the state below
- **WHEN** `specward check` runs
- **THEN** output and exit code are as in the table

| State | Output | Exit code |
|---|---|---|
| no problems | 1 line | 0 |
| 3 drifted scenarios | 3 error lines + 1 summary line | 1 |
| 60 drifted scenarios | 39 lines, the last one "… 22 more" plus 1 summary line (40 total) | 1 |
| `--root` points to a directory without `openspec/` | 1 usage error line | 2 |
| `--base` names a ref that does not exist | 1 usage error line | 2 |

- **VERIFY**: test

### Requirement: R-TRACE-09 Human acceptance
WHEN the human runs `specward accept <change-id>` in an interactive terminal, the system SHALL
show the ADDED and MODIFIED delta scenarios of that change, ask once for confirmation of the whole
change, and on "yes" write their current hashes with that change ID to `trace.lock`. It SHALL refuse
to run non-interactively or in CI.

#### Scenario: [S-TRACE-09a] Refuses to run without a human
- **GIVEN** active change `add-demo` with a valid delta
- **WHEN** `specward accept add-demo` runs with stdin not a TTY, or with env `CI` set
- **THEN** it exits with code 2 and "accept is a human action" and `trace.lock` is unchanged
- **VERIFY**: test

#### Scenario: [S-TRACE-09b] Confirmation writes the lock, anything else does not
- **GIVEN** active change `add-demo` with ADDED `S-DEMO-02a`, MODIFIED `S-DEMO-01a` and REMOVED
  `S-DEMO-01b`, in an interactive terminal
- **WHEN** the human answers as in the table
- **THEN** `trace.lock` is as in the table

| Answer | trace.lock afterwards |
|---|---|
| `yes` | entries for `S-DEMO-02a` and `S-DEMO-01a` with the delta hashes and `change_id = "add-demo"`; entry for `S-DEMO-01b` unchanged |
| `y` | unchanged |
| (empty) | unchanged |
| `no` | unchanged |

- **VERIFY**: test

#### Scenario: [S-TRACE-09c] Refuses changes that are not ready
- **GIVEN** an interactive terminal
- **WHEN** `specward accept <id>` runs for a change in the state below
- **THEN** it exits with the code below, prints the reason, and `trace.lock` is unchanged

| Change state | Exit code | Reason |
|---|---|---|
| folder `openspec/changes/<id>/` does not exist | 2 | "unknown change" |
| delta contains `> OPEN:` | 1 | "open question" |
| delta has a parse error (e.g. missing VERIFY) | 1 | the parse error |
| delta has no ADDED or MODIFIED scenarios | 1 | "nothing to accept" |

- **VERIFY**: test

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

### Requirement: R-TRACE-13 Plan PR rule
WHEN `specward check --base REF` runs, the system SHALL compare the commits since the merge base
of REF and `HEAD` (*changed files*, renames counted as delete plus add, *lock changes* = lock
entries added, changed or removed against `trace.lock` at the merge base). If `trace.lock` is a
changed file, every other changed file SHALL lie under `openspec/changes/`, and every lock change
SHALL belong to a change the PR touches: its `change_id` (the old one for a removed entry) names a
folder `openspec/changes/<change_id>/` that contains a changed file.

#### Scenario: [S-TRACE-13a] A PR that changes trace.lock touches only change folders
- **GIVEN** a base commit with spec scenario `S-DEMO-01a` accepted by change `add-old`, and a branch whose commits change the files below; an added lock entry carries the hash of `S-DEMO-02a` in the delta of `add-demo`
- **WHEN** `specward check --base main` runs on the branch
- **THEN** the result is as in the table (ok: exit code 0; error: exit code 1 and the output contains the line)

| Changed files (lock changes) | Result |
|---|---|
| `openspec/changes/add-demo/specs/demo/spec.md`, `openspec/trace.lock` (added `S-DEMO-02a`, change `add-demo`) | ok |
| `src/app.py` | ok |
| `openspec/changes/add-demo/specs/demo/spec.md`, `src/app.py`, `openspec/trace.lock` (added `S-DEMO-02a`, change `add-demo`) | error "src/app.py: a PR that changes trace.lock may touch only openspec/changes/" |
| `openspec/changes/add-demo/specs/demo/spec.md`, `openspec/trace.lock` (added `S-DEMO-02a`, change `add-other`) | error "S-DEMO-02a: lock change of add-other, which this PR does not touch" |
| `openspec/changes/add-demo/specs/demo/spec.md`, `openspec/trace.lock` (added `S-DEMO-02a`, change `add-demo`; removed `S-DEMO-01a`) | error "S-DEMO-01a: lock change of add-old, which this PR does not touch" |

- **VERIFY**: test

#### Scenario: [S-TRACE-13b] Without --base there is no plan PR rule
- **GIVEN** the branch of the third row of S-TRACE-13a
- **WHEN** `specward check` runs without `--base`
- **THEN** no error mentions "may touch only"
- **VERIFY**: test

### Requirement: R-TRACE-14 Skipped tests of delta scenarios fail
WHEN `specward check --junit FILE` runs, the system SHALL fail every scenario that exists only as
an ADDED or MODIFIED scenario of an active change (not in `openspec/specs/`) and has a skipped test case carrying its ID.
Failed and missing test cases stay allowed for these scenarios.

#### Scenario: [S-TRACE-14a] Delta tests may be red or missing, not skipped
- **GIVEN** active change `add-demo` with ADDED scenario `S-DEMO-02a` (`VERIFY: test`)
- **WHEN** `specward check --junit build/junit.xml` runs with the test cases below in the report
- **THEN** the result is as in the table

| Test cases in the report | Result |
|---|---|
| `test_S_DEMO_02a_closes` passed | ok |
| `test_S_DEMO_02a_closes` failed | ok |
| no test case carrying `S-DEMO-02a` | ok |
| `test_S_DEMO_02a_closes` skipped (also how pytest reports xfail) | error "S-DEMO-02a: test skipped" |
| `test_S_DEMO_02a_closes[low]` passed, `test_S_DEMO_02a_closes[high]` skipped | error "S-DEMO-02a: test skipped" |

- **VERIFY**: test

### Requirement: R-TRACE-15 PR summary
WHEN `specward check --base REF --summary FILE` runs, the system SHALL append a markdown summary
of the changes since the merge base to FILE and SHALL NOT let the summary change errors, output
or exit code. `--summary` without `--base` is a usage error.

#### Scenario: [S-TRACE-15a] Summary lists what a reviewer must not miss
- **GIVEN** a base commit and a branch in the state below
- **WHEN** `specward check --base main --summary build/summary.md` runs on the branch
- **THEN** `build/summary.md` contains the line in the table

| Branch state | Line in the summary |
|---|---|
| changes `justfile` and `src/app.py` | `- protected paths touched: justfile` |
| changes only `src/app.py` | `- protected paths touched: none` |
| deletes 2 lines from `tests/test_app.py`, which exists at the base | `- existing test files with deleted lines: tests/test_app.py (-2)` |
| adds the new file `tests/test_new.py` | `- existing test files with deleted lines: none` |
| changes `openspec/changes/add-demo/tasks.md`; `S-DEMO-02b` (`VERIFY: manual`) is accepted with change `add-demo` | `- manual scenarios to tick: S-DEMO-02b` |
| moves `openspec/changes/add-demo/` to `openspec/changes/archive/2026-01-31-add-demo/`; `S-DEMO-02b` is now in `openspec/specs/`, lock entry change `add-demo` | `- manual scenarios to tick: S-DEMO-02b` |
| changes `trace.lock`: adds `S-DEMO-02a`, removes `S-DEMO-01b` | `- trace.lock: added S-DEMO-02a; removed S-DEMO-01b` |
| does not change `trace.lock` | `- trace.lock: unchanged` |

- **VERIFY**: test

#### Scenario: [S-TRACE-15b] Summary is warnings only and needs --base
- **GIVEN** a branch that changes `justfile`
- **WHEN** `specward check` runs as below
- **THEN** the result is as in the table

| Invocation | Result |
|---|---|
| `--base main --summary build/summary.md` | exit code and output as without `--summary`; `build/summary.md` appended |
| `--summary build/summary.md` | 1 usage error line "--summary needs --base", exit code 2 |

- **VERIFY**: test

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
