# Tasks: generalize-test-proof

Work orders for the executor session (may run unattended). Work top to bottom; one commit per card
plus a separate red-test commit (`test: ...`) before each implementation; conventional commits
ending with the trailer `Model: <model id>`, never `Co-Authored-By`, never `--no-verify`. Push
only to `agent/generalize-test-proof`. Do not edit `specs/spec-trace/spec.md` of this change,
accepted spec text (except card 2.2, hash-equal to the delta), `openspec/trace.lock`, or existing
tests, except these (each keeps or strengthens what it asserts):
- `tests/conftest.py`: `Repo` runs `git init -b main` on creation (card 1.3); `write_junit` gets an
  optional `path` (default `build/junit.xml`, card 1.2).
- `test_S_TRACE_10c_*`: also writes `tests/test_demo.py` with an asserting function for each of its
  two case names, so R-TRACE-16 adds no warning and "one line" stays true (card 1.5).
- `test_S_TRACE_12b_*`: the file content becomes `def test_S_DEMO_01a_opens(:` (row 1), because
  files without an ID token are no longer scanned (card 1.3).

Unattended rules: DESIGN §5 "Unattended runs" (two-way → best guess + decision entry; one-way or a
done command failing three times → finish independent cards, push, stop without a PR).

Sources to read first: `AGENTS.md`, `docs/design/DESIGN.md` §5–§7 and §9, `docs/cli.md`,
`proposal.md`, `specs/spec-trace/spec.md` (this change), `src/specward/proof.py`,
`src/specward/trace.py`, `tests/conftest.py`, `tests/test_proof.py`.

Line budget: about 100 lines in `src/specward/` (842 → about 945). Clearly more → decision entry
with the reason.

## 0. Setup

- [x] **0.1 Branch.** `agent/generalize-test-proof` from `origin/main` (after this plan PR is
  merged and the lock commit is on `main`). Done: `just check` green and it reports the 12
  scenarios of this change as accepted.

## 1. Code (red test first, each)

- [x] **1.1 S-TRACE-11b name matching.** Red: `test_S_TRACE_11b_*` covering every row
  (parametrize is fine). Then replace `CARRY_RE`/`scenario_id` in `proof.py`: find the first
  `test_S_` or `Test_S_` whose preceding character is absent or not `[A-Za-z0-9_]`
  (`(?<![A-Za-z0-9_])(?:test|Test)_S_`); a well-formed ID there must be followed by the end of the
  name or a character that is not `[A-Za-z0-9]`, otherwise the case is malformed. Only the JUnit
  `name` is used, never `classname`. Add one helper `proof.test_name(text) -> str | None`: the run
  of `[A-Za-z0-9_]` from the first ID token (`tests::test_S_X_01a_y` → `test_S_X_01a_y`,
  `test_S_X_01a opens` → `test_S_X_01a`, `Test_S_X_01a_y/low` → `Test_S_X_01a_y`, `[low]` and `()`
  dropped); cards 1.4 and 1.5 use it for both the report and the scan. S-TRACE-11a and the
  existing `[param]` tests stay green. "ok" rows assert exit 0 and no `FAIL` line (R-TRACE-16
  warnings may appear until sources exist).
  Done: `just test -k S_TRACE_1` green; `just check` green.
- [x] **1.2 S-TRACE-10e report directory.** Red: `test_S_TRACE_10e_*` (every row). Then `--junit`
  accepts a directory. In `trace.check` (it owns `UsageError`; `proof` cannot import it): the
  existing check becomes `junit.exists()` (missing → "--junit <path>: no such file", unchanged);
  a directory → `sorted(path.rglob("*.xml"))`, empty → `UsageError("--junit <path>: no JUnit
  report")`, path as given. Pass the file list to `proof` and concatenate the cases (each file
  through the existing `read_junit`, so a bad file reports its own path; the first bad file is
  enough). Fixture: `write_junit(cases, path="build/junit.xml")`. `--junit` help text: "JUnit
  report or directory of reports".
  Done: `just test -k S_TRACE_1` green; `just check` green.
- [x] **1.3 R-TRACE-12 scope (Python rows).** Red: S-TRACE-12b rows 1 and 3 (the existing 12b
  test with the new content, see the header, plus row 3) and S-TRACE-12d rows 3–5
  (`test_S_TRACE_12d_*`). Rows that need the brace scanner (12b row 2, 12d rows 1–2) are written in
  card 1.4. Fixture: `Repo` runs `git init -b main` on creation (untracked-not-ignored files are
  scanned, so no commit is needed); keep the `git_commit` docstring accurate. 12d tests: row 1 may
  `git add`; row 3 writes `.gitignore` with `target/`; row 5 deletes `<root>/.git`. Then:
  - `trace.py` lists files with `run_git(root, "ls-files", "-z", "--cached", "--others",
    "--exclude-standard")` (`run_git` already sets `core.quotepath=off`) only when `--junit` is
    given; `returncode != 0` → `UsageError("--junit needs a git repository")`; passes the relative
    paths to `proof`. A root inside another repository's work tree counts as a git repository.
  - Add `paths.read_bytes(root, rel)` next to `read_text` (via `safe_path`). Symlinks, gitlinks and
    listed-but-deleted files are skipped silently.
  - `proof.hollow_tests(root, files)`: keep files whose extension is in the R-TRACE-12 table and
    whose raw bytes contain a well-formed ID token (prefilter before decoding, so binary or broken
    files without IDs are never read as text); decode as UTF-8, a decode error → "<file>: cannot
    parse". `.py` → the existing `ast` check. Other extensions → card 1.4 (until then: no error).
  Done: `just test -k S_TRACE_1` green; `just check` green.
- [x] **1.4 S-TRACE-12c brace languages.** Red: `test_S_TRACE_12c_*` (every row), S-TRACE-12b
  row 2, S-TRACE-12d rows 1–2. Name each row's JUnit case so that its test name equals the file's
  (e.g. `Test_S_DEMO_01a_opens` for Go), or assert only on `FAIL` lines. Then in `proof.py`, per
  well-formed ID token in a non-Python file:
  - skip a token that lies inside a body already scanned in the same file (an ID in an assert
    message or a nested string);
  - test name = `test_name(...)` from the token; line = the token's line;
  - opening brace = the first `{` after the token, raw search (the token itself may sit inside a
    string, as in Catch2 or Jest);
  - from there scan to the matching `}`, skipping `"…"` (with `\` escapes), `//…` to end of line
    and `/*…*/`; collect the text outside strings and comments;
  - no `{` or no matching `}` → "<file>: cannot parse" (once per file);
  - the collected body must contain one of the extension's tokens (plain substring), else
    "<file>:<line>: <test name> asserts nothing".
  Keep the token table as one dict `extension → tuple of tokens`; Python is not in it.
  Done: `just test -k S_TRACE_12` green; `just check` green.
- [x] **1.5 R-TRACE-16 unchecked warning.** Red: `test_S_TRACE_16a_*` (every row); in the same
  `test:` commit, `test_S_TRACE_10c_*` writes its source file (header exception). The scan
  returns the set of test names it saw (Python: function names carrying an ID; others: test names
  of ID tokens, except in files that failed with "cannot parse"); `trace.check` warns "<test name>: assertion not checked" for every distinct test
  name of an ID-carrying case in the report that is not in the set, sorted, as WARN lines
  (existing warning mechanism, counted under the 40-line cap, exit code unchanged).
  Done: `just test -k S_TRACE_16` green; `just check` green; `wc -l src/specward/*.py` within
  budget (else decision entry).

## 2. Docs, archive, PR

- [x] **2.1 Docs.**
  - DESIGN §6/§7: test proof is language-generic (naming rule incl. `Test_S_` for Go, brace rule
    and its limits from `proposal.md` plus "an ID token with no later `{` fails the file",
    `--junit` directory; `*.xml` is case-sensitive and every XML file under the directory must be
    a JUnit report); §9: replace the Copier row with "Copier template", trigger
    "a third project, or manual pack updates went wrong twice"; packs are plain files in
    `packs/<lang>/` and `packs/common/`.
  - `docs/cli.md`: `--junit PATH` (file or directory), "needs a git repository", the warning.
  - AGENTS.md line "Tests carry the scenario ID in their name": add the token rule (anywhere in
    the name, word boundaries, `Test_S_` for Go).
  - In `openspec/specs/spec-trace/spec.md`, the term "carries" is updated in card 2.2 (header
    text, not hashed).
  Done: `grep -c "Test_S_" AGENTS.md docs/cli.md docs/design/DESIGN.md` is ≥ 1 for each file;
  `just check` green.
- [x] **2.2 Archive.** In `openspec/specs/spec-trace/spec.md` replace R-TRACE-10, -11, -12 (text
  and scenarios) with the MODIFIED versions incl. 10e, 11b, 12b–12d, append R-TRACE-16, all
  hash-equal to the delta; update the "carries" term in the header to the delta's definition;
  `git mv` the folder to `openspec/changes/archive/<date>-generalize-test-proof/`.
  Done: `uv run specward check` ends with `0 in active changes (0 accepted)` and reports every spec
  scenario accepted; `trace.lock` unchanged by this card.
- [x] **2.3 Review and PR.** Review `git diff origin/main...HEAD` (code-review skill or careful
  self-review), fix confirmed findings (red test first), open the implementation PR. The body
  lists the decision entries for the decision review. After merge the human tags `v0.3.0`.

## Handoff

<!-- specward:handoff -->
status: done (2026-12-04), unattended executor run; implementation PR open
last card: 2.3
tests: `just test -k S_TRACE_1` green
lines: 1006 in `src/specward/` at start, 1158 after card 1.5 (+152, see D7, D14), 1163 after the review fix
gates: `just check` green; `uv run specward check`: 47 spec scenarios (47 accepted), 0 in active changes

decisions (planning session, reversible):
- D1 [two-way] One change, MODIFIED R-TRACE-10/11/12 plus ADDED R-TRACE-16 — alternatives: one
  change per requirement; why: the three parts only make sense together for a non-Python pilot,
  and the copied scenarios are re-accepted once instead of three times.
- D2 [two-way] The scan prefilters files by a well-formed ID token in the raw bytes — alternatives:
  parse every file with a supported extension; why: non-UTF-8 or deliberately broken files without
  IDs (test data) must not fail the gate. Side effect: S-TRACE-12b now says "files with ID tests".
- D3 [two-way] `--junit` outside a git repository is a usage error — alternatives: fall back to a
  directory walk; why: one file-listing path, and `.gitignore` decides what is source (`target/`,
  `node_modules/`). Every specward project is a git repository.
- D4 [two-way] The git listing lives in `trace.py` and is passed to `proof` — alternatives: run
  git in `proof`; why: `trace` imports `proof`, and git calls stay in one module.
- D5 [two-way] Opening brace found by raw search from the token — alternatives: skip strings
  there too; why: Catch2/Jest put the ID inside a string, so the scanner starts inside a string.
- D6 [two-way] Assertion tokens are plain substrings of the body outside strings and comments
  (`assertTrue` counts for `assert`) — alternatives: word-bounded tokens; why: matches
  `assert_eq!`, `assertThat`, `EXPECT_EQ` without per-language lists of names.

decisions (executor run, reversible):
- D7 [two-way] Line budget baseline: the plan counted 842 lines, but code-health 5b (#30) and 5c
  (#31) landed on `main` after the plan's base, so `src/specward/` starts at 1006 (already over the
  ~1,000 soft target) — chose to read the budget as "about +100 lines" (→ about 1,106);
  alternatives: cut existing code to reach 945, stop; why: the 5b refactors were a deliberate
  trade (dataclasses, small functions) and no card references moved code (proof.py, trace.py and
  conftest.py are unchanged by 5c). — confirmed
- D8 [two-way] `--junit` help and metavar — chose metavar `PATH` and help "JUnit report or
  directory of reports: accepted scenarios need passing tests" (the plan's text plus the existing
  suffix); alternatives: keep `FILE`, drop the suffix; why: the argument is no longer only a file,
  and the suffix still says what the flag does. — confirmed
- D9 [two-way] Order and duplicates of the git file listing — chose a sorted set of the `ls-files`
  paths (errors come out in path order; a conflicted file listed once per stage is scanned once);
  the git check runs inside the proof step, after the report is read; alternatives: git's order,
  check in `_require_inputs`; why: deterministic output, and the usage error still aborts with
  one line before anything is printed. — confirmed
- D10 [two-way] `paths.read_bytes` and `read_text` share a private `_regular_file` helper instead
  of `read_text` decoding `read_bytes` — why: `read_text` keeps its newline handling (spec hashes
  stay identical), and the regular-file check is not copied. — confirmed
- D11 [two-way] A brace file that cannot be parsed reports only "<file>: cannot parse", without
  the "asserts nothing" errors of earlier tokens in the same file — alternatives: report both;
  why: same as a Python file that does not parse (the file fails as a whole), and one line per
  broken file keeps the output short. — confirmed
- D12 [two-way] An unterminated `"…` or `/*…` inside a body is not skipped (the scanner's regex
  only matches complete strings and comments), so braces after it count — alternatives: treat
  the rest of the file as string/comment (then the body has no matching `}` → cannot parse);
  why: one regex, and a file that does not compile fails its own test run anyway. — confirmed
- D13 [two-way] The brace scan works on a small `_Source(rel, text)` dataclass — why: the strict
  health profile flagged `proof.py` for primitive parameters (61 % > 60 %) after the new helpers. — confirmed
- D14 [two-way] Code grew by 152 lines instead of about 100 — chose to keep it; alternatives:
  compress helpers to hit 100; why: the extra lines are the four small dataclasses the strict
  health profile asks for instead of tuples and primitive parameters (`_Source`, `_Body`, `Scan`,
  `ReportCheck`), formatter line breaks, and the 6-language token table; nothing is speculative. — confirmed;
  follow-up: a mini change after v0.3.0 revisits the ~1,000-line target in DESIGN §8.
- D15 [two-way] R-TRACE-16 details the plan left open — chose: `check_report` returns a
  `ReportCheck` dataclass (errors, verified, cases) so `trace` can compare the cases with the scan;
  test cases with an unknown scenario ID also warn when unchecked (they carry an ID); the warnings
  follow the open-question warnings; a bad report yields no cases and so no warnings;
  alternatives: a second report read in `trace`, warn only for known IDs; why: one read, and the
  spec says "a test case that carries a scenario ID" without limiting it to known ones. — confirmed
- D16 [two-way] Docs placement — chose: the language-generic proof (naming rule, scan scope,
  brace rule and limits, warning) replaces the `--junit` block in DESIGN §6; the packs sentence
  goes to §7 next to "copies these files by hand"; in §9 the old row is split into "Copier
  template" (new trigger) and "Lite/Voll tiers" (old trigger kept); alternatives: drop the tiers
  from §9; why: the plan only replaces the Copier trigger, tiers were not discussed. — changed:
  packs are a Copier template from the first pack (updates are expected every release: pinned tag
  in `ci.yml`, AGENTS snippet), the §9 Copier row is gone; the §7 sentence now says language
  support is built in and packs are project files (`.copier-answers.yml` records the languages).
- D17 [two-way] Archive details — chose folder date 2026-12-04 (the day of the archive card);
  the spec header gets the delta's terms *carries* (pointing to R-TRACE-11), *ID token* and
  *test name*; R-TRACE-16 is appended after R-TRACE-15; alternatives: plan date 2026-12-03, only
  the *carries* term; why: the other archives use the archive day, and R-TRACE-12/16 use the two
  extra terms. — confirmed
- D18 [two-way] Review fix: non-UTF-8 file names crashed `check --junit` (strict decoding of
  `git ls-files`) — chose `errors="surrogateescape"` in `run_git` (names round-trip to the file
  system), and backslash escapes when such a name is printed or written to the PR summary;
  alternatives: skip undecodable names in `source_files` only; why: fixes the root cause for every
  git listing, and a skipped file would hide hollow tests. — confirmed

readiness probe (subagent, 2026-12-03): 4 blockers, all fixed in the plan:
- Card 1.3 done could not go green before the brace scanner → brace rows moved to card 1.4.
- `just test -k "A or B"` is split by just → single-token `-k S_TRACE_1`.
- Existing S-TRACE-10c test would see two new warnings, existing 12b test has no ID token → named
  header exceptions (both keep or strengthen what they assert).
Should-fix, fixed: `UsageError` for an empty directory in `trace.check`; `write_junit(path=)`;
12d fixture steps; one `test_name` helper; `paths.read_bytes`, symlinks skipped; tokens inside a
scanned body skipped; budget 60 → 100; 2.1 done grep; `run_git` already quotes paths.

answered by the human in the planning grill (2026-12-03):
- Q2 Order: this change → v0.3.0; pilot #4 paperless-deadlines continues in parallel on v0.2.0;
  the Rust pilot scaffold follows v0.3.0 — yes.
- Q3/Q9 Naming: token anywhere in the JUnit `name`, `test_S_`/`Test_S_`, uppercase only, word
  boundaries, the first `test_S_`/`Test_S_` decides malformed — yes.
- Q4/Q12 Hollow check per language: Python `ast`; Rust, C/C++, Go, JS/TS, Kotlin/Java with the
  brace rule and the token table in R-TRACE-12; limits documented — yes (Kotlin/Java added for
  GuardedSleep).
- Q5 Scope: all git-tracked and untracked-not-ignored files with a supported extension — yes.
- Q6 Packs: `packs/<lang>/` + `packs/common/` in this repo, copied by hand, extracted from the
  pilots as minis; no Copier — yes.
- Q7 `#[ignore]` gap: only documented — yes.
- Q8 DESIGN changes go in the implementation PR — yes.
- Q10 One change `generalize-test-proof`: MODIFIED R-TRACE-10/11/12, ADDED R-TRACE-16 (unchecked
  ID tests warn "assertion not checked", they do not fail); packs later as minis — yes.
- Q11 `--junit` takes a file or a directory — yes.
- Q13 GuardedSleep: one ROADMAP line under "later" — yes.
- Q23 Two existing tests get the named, non-weakening edits in the header — yes. Q24 Budget about
  100 lines — yes.
- Q1, Q14–Q22, Q25–Q33 concern the Rust pilot (ROADMAP #7 `ci-parser`, `../ci-parser/HANDOFF.md`).

code review (2.3, high effort): fixed — non-UTF-8 file names crashed the scan (D18), stale test
module docstring. Open, not fixed (minor or documented limits): `rglob("*.xml")` also matches a
directory named `*.xml` (reported as "not a JUnit report"); brace-rule limits (char literal `'"'`,
an ID only in a `.h` comment with no later `{`); `proof_errors` appends to a `warnings` argument.

open questions: none.
decision review (2026-12-04): D7–D15, D17, D18 confirmed; D16 changed (packs become a Copier
template, fixed in the docs commit). Follow-up: a mini change revisits the DESIGN §8 line target (D14).

Next human steps: merge the implementation PR, tag `v0.3.0` (the 12 scenarios were accepted on
`main` in d3745b7).
