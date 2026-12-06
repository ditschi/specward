# Change: generalize-test-proof

## Why

specward proves scenarios with any JUnit report, but the rest of the test proof only knows
Python: a test case carries an ID only when its name *starts* with `test_S_…`, and the hollow-test
check parses `tests/**/*.py` with `ast`. Real reports from other runners do not fit:

- nextest names inline Rust tests `tests::test_S_DEMO_01a_adds` (verified with nextest 0.9.148),
  Go subtests are `Test_S_…/case`, JUnit4/Gradle names are `test_S_…()`, Catch2 and Jest use
  free-text names (`test_S_DEMO_01a opens`).
- Rust inline tests live in `src/`, Go tests next to the code, Kotlin in `src/test/`; none of them
  is under `tests/`, and none is Python, so hollow tests pass unnoticed.
- Gradle writes one JUnit file per test class; `--junit` takes exactly one file.

The next pilot is a Rust project and GuardedSleep (Rust, Kotlin, TypeScript) should adopt
specward later. Making the proof language-generic now keeps the pilots from working around the
gate.

## What changes

Capability `spec-trace`:

- MODIFIED `R-TRACE-10`: `--junit PATH` accepts a file or a directory (all `*.xml` files,
  recursively, merged). S-TRACE-10a–10d copied unchanged, ADDED S-TRACE-10e.
- MODIFIED `R-TRACE-11`: the ID token `test_S_AREA_NNx` (or `Test_S_AREA_NNx` for Go) may stand
  anywhere in the test case name, with word boundaries. S-TRACE-11a copied unchanged, ADDED
  S-TRACE-11b.
- MODIFIED `R-TRACE-12`: the hollow-test check scans every git-tracked or untracked-not-ignored
  file with a supported extension that contains a well-formed ID token. Python keeps the `ast`
  check; Rust, C/C++, Go, JS/TS and Kotlin/Java use one brace rule with per-language assertion
  tokens. `--junit` outside a git repository is a usage error. S-TRACE-12a copied unchanged,
  S-TRACE-12b changed (only files with ID tokens are parsed), ADDED S-TRACE-12c, 12d.
- ADDED `R-TRACE-16`: an ID test case whose test name the scan did not find warns "assertion not
  checked" (unsupported language, generated name). Warnings do not change the exit code.

12 scenarios to accept: 10a–10e, 11a, 11b, 12a–12d, 16a (the copied ones are re-accepted because
the requirement hashes change).

## Scope boundaries

Not in this change:

- Language packs (`packs/<lang>/` and `packs/common/` in this repo: AGENTS snippet, justfile
  recipes, CI job, runner config). They are plain files copied by hand and are extracted from the
  pilots' scaffolds as minis. No Copier until a third project or manual pack updates went wrong
  twice (DESIGN §9).
- Real parsers for languages other than Python. The brace rule is a heuristic with documented
  limits (char literals with braces, Rust raw strings, backtick strings, asserts in helper
  functions, `#[should_panic]`, Kotlin expression bodies, an ID in a comment, an ID token with no
  later `{`); packs set the
  conventions that keep tests inside the rule (`assert!(r.is_err())` instead of `#[should_panic]`,
  block bodies in Kotlin).
- `#[ignore]` Rust tests are absent from nextest reports (not "skipped"), so R-TRACE-14 cannot see
  them; documented in the Rust pack only.
- Lowercase IDs (`test_s_demo_01a`): Rust packs set `[lints.rust] non_snake_case = "allow"`
  (verified to silence the warning).
- `summary.py` keeps counting deleted lines under `tests/` only.

Code: `proof.py` (security core: stdlib only) gets the new name matcher, directory reading and the
brace scanner; the git file listing lives in `trace.py` (which already runs git) and is passed to
`proof` to avoid a circular import. DESIGN §6, §7, §9, `docs/cli.md` and AGENTS.md are updated in
the implementation PR.

Budget: about 100 lines in `src/specward/` (842 → about 945, under the ~1,000 soft target).
