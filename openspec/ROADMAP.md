# Roadmap

Target design: [`docs/design/DESIGN.md`](../docs/design/DESIGN.md) (KISS review 2026-12-01,
record in [`docs/design/kiss-review.md`](../docs/design/kiss-review.md)). FINAL v6 numbering is
retired. Only the next change is planned in full; later items stay bullet points.
Everything not listed here is deferred until a real need shows up (DESIGN §9).

## 0. Close the merge path — done 2026-12-02
Before this, agents ran with the human's `gh` token and SSH key, and the `main` ruleset required
0 approvals and no status check, so an agent could merge its own PR. Mini, no change folder.
Setup steps for a new machine: [`docs/setup.md`](../docs/setup.md).
- Machine account `ditschi-agent` (2FA, SSH key, classic token `repo`), write collaborator.
- `~/.claude/settings.json`: `env` (`GH_TOKEN`, `GIT_SSH_COMMAND`, `GH_CONFIG_DIR`), a
  `SessionStart` hook for `SSH_AUTH_SOCK=/dev/null`, and `permissions.deny` (`gh auth`, `secret-tool`, `~/.config/gh/**`).
- Ruleset `main`: 1 approval, approval of the most recent push, required check `check`, admin
  bypass in PR mode only. Tag ruleset unchanged (admin bypass only).
- Committed ruleset JSON + `just ruleset` (gh api) so new repos get the same settings.
- gitleaks: `.pre-commit-config.yaml` + CI step. Push protection is already on.
- AGENTS.md: "agents never merge or push `main`, never approve"; push via the agent account.
- Rename the CI job to `check` (it is the required status check).

## 1a `add-spec-trace-core` — done (accepted and archived 2026-12-02)
Branch `agent/add-spec-trace-core`. Changes listed in `kiss-review.md` §5: `harness trace check`
→ `specward check` (modes `--main`/`--strict` → `--base REF`), `harness trace accept` →
`specward accept` (no longer "interim"), VERIFY `test|manual`, `art` out of the examples; CLI and
package renamed `harness` → `specward`. Spec: `openspec/specs/spec-trace/spec.md`.

## 1b `add-junit-matching` — done (implemented and archived 2026-12-02)
- `specward check --junit FILE` (stdlib `xml.etree`): accepted `VERIFY: test` scenarios in
  `openspec/specs/` need passing test cases with their ID; skipped/xfail/error/missing = no proof;
  unknown or malformed IDs fail. No freshness stamp (CI runs tests in the same job), no
  example-row count.
- AST check: a test function carrying a scenario ID must contain `assert` or `pytest.raises`
  and must not be `pass`-only.
- Count `VERIFY: manual` scenarios in the summary line (listing them moved to 1c `--summary`).

## 1c `add-pr-rules` — done (implemented and archived 2026-12-03)
- `--base REF`: plan PR rule — a PR that changes `trace.lock` touches only `openspec/changes/**`,
  and changed entries belong to the changes in the PR.
- `--junit`: a skipped test case (incl. xfail) carrying the ID of a delta-only scenario is an
  error (ADDED R-TRACE-14; spec scenarios were already covered by R-TRACE-10). Closes the gap
  that an active change could merge with its tests skipped; red and missing tests stay allowed.
- ADDED S-TRACE-12b: an unparsable file under `tests/` fails ("<file>: cannot parse"); rename
  `test_unparsable_test_file_fails` to `test_S_TRACE_12b_…` (D19 of 1b).
- `--summary FILE`: protected paths touched, existing test files with deleted lines, manual
  scenarios of the touched changes (by lock `change_id`), lock changes. Warnings only. "New tests
  with/without ID" was dropped (R-TRACE-10/11 cover ID tests).
- CI: `specward check --base origin/main --junit build/junit.xml --summary "$GITHUB_STEP_SUMMARY"`.

## 2 `add-plan-readiness` — done (implemented and archived 2026-12-02)
Process change, no CLI code. Readiness probe before the plan PR, unattended decisions by
reversibility (two-way: continue and log; one-way or a done-check failing three times: stop early),
decision review of the logged decisions with the `grilling` skill. Rules in DESIGN §5, spec
`openspec/specs/workflow/spec.md` (7 `VERIFY: manual` scenarios), skill `plan-readiness` in
`ditschi/agent-skills`. No `specward plan check` (decisions in the archived `proposal.md`).

## 3 Mutation testing for the specward — mini, done (#11, 2026-12-02)
`just mutation` + nightly/manual CI job running `mutmut` on `src/specward/`, report only;
threshold gate once stable.

## 4 Pilot
`paperless-deadlines` (separate repo): set it up by hand from DESIGN §7 and run one change end to
end (plan PR → unattended implementation → decision review). Record what actually went wrong;
those records decide what of DESIGN §9 gets built.

Planned 2026-12-03 (grill + KISS); session input: `../paperless-deadlines/HANDOFF.md`.
- Files by hand from DESIGN §7 plus pyproject/uv.lock, CLI stub with `--version`, README, LICENSE,
  `.gitignore`, `.env.example`, `mise.toml`; deny `.env` and `data/**`. No ROADMAP, no
  `project.md`, no mutation job. The old pilot handoff (FINAL era) is superseded; only goal,
  privacy rules and open points carry over.
- CI pins `specward` to tag `v0.2.0` (1c included; the human sets it) and runs
  `specward check --base origin/main --junit build/junit.xml --summary "$GITHUB_STEP_SUMMARY"`,
  so the plan-PR rule is enforced from the first PR (updated 2026-12-03 after 1c was merged).
- Human steps: tag, `gh repo create --public`, bootstrap push, `just ruleset`, accept the
  invitation as `ditschi-agent`, `specward accept`, merges.
- Change 1: `add-deadline-calculation` (date logic only, lead times are the only open input).
  Custom field names and `paperless-companion` reuse wait for the API change; notification
  channel and deployment are later changes.
- Sessions: one started in the pilot repo (scaffold, then plan with the readiness probe, plan PR),
  one unattended executor, then the decision review.
- Findings go to `docs/pilot/paperless-deadlines.md` here, per phase: what went wrong → which §9
  item or DESIGN change it argues for.
- Done when both PRs are merged, pilot CI is green, the unattended run reached a PR or a clean stop
  without human help (a failed run is a finding, not a failure), the decision review happened and
  the findings file exists.

## 5 Code health — mini, three steps
Goal: agents must not add structural debt (CodeScene "Code Health" idea; hypothesis: agents start
fast, then slow down in unhealthy code). Target: **zero findings** under the shared profile
"strict v1". specward holds the canonical copy: other repos copy the profile block and the gate.
Planned 2026-12-03 (three-agent profile review, KISS, readiness probe, grill). The decisions the
cards need are written here; the cross-repo log lives outside the repo (not needed to execute).

Tool: `aihealth` ([epatel/ai-health](https://github.com/epatel/ai-health) v0.7.2, MIT, git rev
`1c233dd`, released 2026-11-28, not on PyPI, one maintainer). Scores 1–10 per file from
function/file smells (cyclomatic and cognitive complexity, size, nesting, bumpy road, arguments,
conditionals, cohesion, primitive obsession, duplication), JSON output.

Baseline on main `7f1e358` (profile below, scanned from the repo root): `src/` 6.98 with 18
findings (trace.py `check` CC 38 / cognitive 32, `accept`, `plan_pr_errors`; spec.py `parse`
cognitive 35; proof.py; summary.py; primitive obsession in spec/proof/paths), `tests/` 10.00.
`src/specward/lock.py` and `tests/test_lock.py` are skipped as "generated": ai-health treats
"do not edit" anywhere in a file's first 1 KB as a generated marker (here the `HEADER` literal),
with no opt-out. Unmasked, lock.py has one more finding (`_entry` CC). The trace.lock header text
stays (protected format); both files go on the allowlist until upstream fixes it.

One-way for an executor (stop and ask): any profile value, the allowlist grammar, the aihealth
pin, gate semantics, new types that cross module boundaries in the security core.

### 5a Tool, profile, report — no gate yet
- Card 1: `uv add --dev "aihealth @ git+https://github.com/epatel/ai-health@1c233dd"` (+35 locked
  packages, its MCP server). DESIGN §2 record line: date, package, version, MIT, git rev (not
  on PyPI), fails "established" — accepted because it is dev-only, a subprocess outside the
  security core, and replaceable behind `just health`; its parser pack downloads ~23 MB of
  native parsers on first use into `~/.cache/tree-sitter-language-pack`, outside `uv.lock`.
  Done: `uv sync --locked && uv run aihealth --version` and `just check` green.
- Card 2: `.aihealth.toml` at the root, the block between `# BEGIN strict v1` and `# END strict v1`,
  English comment per value: `large_file` 600 (1000 for `*.rs *.ts *.tsx *.js *.jsx *.go` via
  override), `primitive_obsession` 0.6, `[score] decay 8, symbol_cap 4, density_loc 100000`,
  `[delta] tolerance 0.0`, `[scan] max_file_kb 100000, use_default_excludes false`,
  `[rust] score_test_modules true`, overrides for test paths (`tests/*`, `*/tests/*`,
  `*_tests.rs`, `*.test.*`, `*.spec.*`: primitive_obsession weight 0; `tests/*.py`,
  `*/tests/*.py`: excess_arguments 8). Everything else stays at the ai-health defaults.
  `just health`: `uv run aihealth scan . --config .aihealth.toml` (report, always exit 0).
  Done: `just health` exits 0 and shows `not scored: 2 file(s)`; `--format json` lists 18
  findings and the two lock files under `skipped`.
- Card 3: AGENTS.md "Code health" block (~10 lines). Enforced (by 5c): zero findings; never edit
  `.aihealth.toml`, `.aihealth-allow` or `tools/health_gate.py` — if a smell blocks you,
  restructure or stop and ask; no `aihealth: disable=` comments; no generated markers in
  hand-written code. The profile and allowlist are enforced via `--trusted-ref`; editing the gate
  script is caught only by the human's diff review. Advisory (review): never drop type hints; no `**kwargs`/dict/tuple to
  dodge argument or primitive counts — use a dataclass; extract functions only with a clear
  purpose and name; no copied code; no logic in unscanned files (justfile, YAML, heredocs).
  DESIGN §7 (`.aihealth.toml`, `just health`), §8 (code health bullet), §9: "gate files in
  `PROTECTED`" (trigger: an agent edited the gate) and "ratchet gate for repos with debt"
  (trigger: a repo with findings adopts this standard). Done: `just check` green.

### 5b specward to zero findings — attended, one PR
The security core is on the one-way list (DESIGN §5), so this PR runs attended, not unattended.
- Card 0: record the mutation baseline (`just mutation`: killed/total) in the PR body.
- One card (commit) per module in a single PR (human decision, replaces one PR per module), in
  order of risk: `summary.py`, `proof.py`, `spec.py` (`parse`),
  `trace.py` (`check`, `accept`, `plan_pr_errors`), then primitive obsession in
  `spec`/`proof`/`paths` (small domain types, no aliases; types crossing modules are named in the
  PR body). Behavior-preserving: existing tests are edited only where an import or signature
  changes, and the PR lists every such edit. Security core stays stdlib-only.
- Done per card: `just check` green, `just health` shows 0 findings for that module, mutation
  ratio (killed/total) not lower than card 0. CLI budget: `src/specward/` is 842 lines; up to
  ~1,000 is fine, more needs a reason in the PR.
- Done for 5b: `just health` shows 0 findings (the two lock files still skipped).
- PRs touching `pyproject.toml`, `justfile`, CI, AGENTS.md (5a, 5c) are protected paths: the human
  reviews those diffs. 5c starts only after the 5b PR is merged and the human says so.
- Card 0 and the per-card mutation check are agent steps; a per-module `mutmut` subset is fine
  when the full run is too slow.

### 5c Absolute gate — after 5b
- Card 1 (test first): `tools/health_gate.py` (stdlib, ~100 lines, scored by ai-health itself, so
  small functions and a dataclass for allowlist entries) with a pure `evaluate(...) -> list[str]`
  and a thin shell that runs `aihealth scan . --config <file> --format json`. Scan JSON: top-level
  `skipped` (list of `{path, reason}`), per file `findings` (list), `parse_errors` (int),
  `unknown_suppressions` (list). Red (terse, ≤ 40 lines) on: any finding; a `skipped` file not on
  the allowlist (this also catches the gate and its tests being skipped as "generated");
  `parse_errors > 0`; any `unknown_suppressions`; any suppression comment in a scanned file
  (regex on comment text only, `(#|//)\s*aihealth:\s*disable=`; suppressions are never allowed
  in the absolute gate); aihealth exit ≠ 0, bad JSON or a failed parser download (one line, no
  traceback).
  `--trusted-ref REF`: config and allowlist are each read with `git show REF:<file>` into temp
  files, so a PR cannot loosen its own gate; a file that does not exist at REF (the PR that adds
  it) is taken from the head with the line `bootstrap: <file> from head`; a missing REF is red
  with a hint to fetch. Without the flag it uses the working tree (local, advisory).
  `.aihealth-allow`: one entry per line, `<path> skip -- <reason>` (reason ≥ 10 chars), `#`
  comments, blank lines; a malformed line is red. It starts with the two lock files.
  `tests/test_health_gate.py` (~200 lines): synthetic JSON per condition (incl. `parse_errors: 1`)
  and the green path; allowlist grammar incl. malformed lines; suppression regex (a `#` comment
  trips it, a string literal does not); a tmp git repo for `--trusted-ref`, both files missing,
  toml present but allowlist missing, missing REF. Marker strings (generated and suppression) are
  built by concatenation. No test runs aihealth itself (no parser download in `just test`).
  `pyproject.toml`: `pythonpath = ["tools"]` for pytest.
  Done: the `test:` commit fails (import error), `just test` green after.
- Card 2: justfile `health-gate` (working tree, no ref, so a fresh clone without `origin/main`
  works), `check` gains it; pre-commit local hook at the `pre-push` stage only
  (`uv run python tools/health_gate.py`, `language: system`, `pass_filenames: false`), so red
  test-first commits are not blocked; CI: step in the `test` job on 3.12 with
  `--trusted-ref origin/main` (history is already full), cache `~/.cache/tree-sitter-language-pack`
  keyed on `uv.lock`. CI is the real gate. Done: `just check` green, CI green on the PR (the
  bootstrap lines appear for `.aihealth-allow`).
- Residual risk (DESIGN §4): a PR still controls `tools/health_gate.py` and `ci.yml`; the human
  reads those diffs.
- Upstream issues filed: epatel/ai-health#11 (generated marker matched inside string literals,
  no opt-out; lock.py as the example) and #12 (duplication with renamed identifiers not detected).
- Budget (soft): ~100 lines gate, ~200 lines tests, 2 recipes, 1 CI step, 1 hook, ~10 AGENTS
  lines. Readiness probe ran twice on 2026-12-03; all findings are fixed in this text.

## 6 `generalize-test-proof` — planned 2026-12-03 → `v0.3.0`
Make the test proof language-generic so non-Python projects can use the gate. Plan PR ditschi/specward#26 with the
change folder `openspec/changes/generalize-test-proof/` (decisions and grill answers in its
`tasks.md` handoff).
- ID token `test_S_AREA_NNx` / `Test_S_AREA_NNx` anywhere in the JUnit test name, with word
  boundaries (nextest `tests::…`, Go subtests, JUnit4 `…()`, Catch2/Jest free text).
- Hollow-test check over all git-tracked and untracked-not-ignored files with an ID token: Python
  by `ast`; Rust, C/C++, Go, JS/TS, Kotlin/Java by one brace rule with assertion tokens per
  language. Unchecked ID tests warn ("assertion not checked").
- `--junit PATH` takes a file or a directory of reports (Gradle writes one file per class).
- Runs before 5b: both touch `proof.py` and `trace.py`, and 5b should refactor the generalized
  code, not the old one. Pilot #4 continues in parallel on `v0.2.0`.

## 7 Rust pilot `ci-parser` — after `v0.3.0`
Session input: `../ci-parser/HANDOFF.md`. A Rust CLI that digests failed CI logs (GitHub Actions,
Azure Pipelines, plain; later GitLab) into at most 40 lines: failed job/step, `file:line: message`
for known tools, CI error markers and generic failures (timeouts, HTTP errors, exit codes) for
the rest; `--context N`, later `--json`. Change 1 `add-failure-digest` (pytest, cargo/nextest).
Then a skill `ci-failure` in `ditschi/agent-skills` (mini) that runs it before reading raw logs.
Built like pilot #4; findings to `docs/pilot/ci-parser.md`. Dropped on the way: piiscan (cloakrs
covers it, see "Later"), lockdiff and a gitcache port (existing tools).

## 8 `allow-auto-merge` — done (#35; owner decisions of 2026-12-05)
Plan in its own session (grill, KISS, readiness probe, plan PR with `specward accept`); it
touches accepted spec text (R-FLOW-03 says "before the run's PR is approved"). Agreed:
- Auto-merge is allowed per repo; the ruleset decides what it does (approval required → approve =
  merge; no review required → merge on green `check`). Replaces "agents never merge" in
  AGENTS.md and DESIGN §4: the agent may run `gh pr merge --auto` once the decision review is done
  (every decision entry `— confirmed` or `— changed`) and the handoff has no open question.
- Protected paths need a human anyway: CODEOWNERS on `.github/**`, `justfile`, `pyproject.toml`,
  `AGENTS.md`, `.claude/**`, `openspec/specs/**`, `openspec/trace.lock` and the health-gate files,
  plus `require_code_owner_review` in the ruleset. Unverified: whether GitHub demands a code owner
  review with 0 required approvals — the readiness probe checks it before the plan PR.
- No auto-merge when `--summary` reports existing test files with deleted lines or manual
  scenarios (CI stays green on both; summary items are warnings). An agent rule; if it is ever
  ignored, that is the trigger for locked-test hashes (DESIGN §9).
- specward itself keeps the required approval; projects may choose "no review".
- Packs get the ruleset/CODEOWNERS template (see Language packs).

## 9 Specs name contracts — minis (2026-12-19)
From the issuecraft method ("specs for behavior, ADRs for tooling", its ADR 0001), reviewed with
KISS and an independent review. Kept: spec text names contracts, never implementations, and ID
tests drive the product from the outside (DESIGN §5); a `plan-readiness` probe check for
implementation names in spec text. Left out until a tool switch under the method has really run:
ADR files and status, spec scenarios for the probe check, check support, pack templates.
- Docs mini: DESIGN §5, AGENTS.md, `project.md`.
- Test mini: ID tests that call only internal modules move to the CLI (`repo` fixture).

## Language packs — minis, after each pilot scaffold
`packs/<lang>/` and `packs/common/` here: AGENTS snippet (test naming, brace-rule conventions),
justfile recipes, CI job, runner config (e.g. nextest JUnit path), extracted from the pilots
(Python from #4, Rust from #7). Built as a Copier template from the first pack, because the pinned
specward tag in `ci.yml` and the AGENTS snippet change with every release (DESIGN §7); projects
use `uvx copier copy`/`copier update`, Copier is no specward dependency.
- `packs/common` AGENTS snippet = the "Efficiency" section of specward's AGENTS.md (test-efficiency
  rules from GuardedSleep AGENTS.md §10.1–10.3, PR ditschi/GuardedSleep#153, plus slow gates once
  per change, rebase only before the first push, Auto-fix at most 3 rounds).
- One source: specward itself consumes `packs/common` via Copier like any project, so its
  AGENTS.md "Efficiency" section is rendered from the pack, not kept twice.
- The CI job that feeds `specward check --junit` runs the full test suite, never path-filtered:
  the gate needs a proof for every accepted scenario in one run (DESIGN §6). Path filters such as
  GuardedSleep's `test-affected` stay a local tool.
- `packs/common` ships the ruleset JSON and a CODEOWNERS template from #8, with a Copier question
  "review required / auto-merge without review". The "auto-merge without review" answer needs
  (a) a live test that code owner review holds with 0 approvals for a PR by the agent account,
  before the template offers it, (b) a way for implementation PRs to pass `/openspec/specs/`,
  which every archive touches, and (c) the project's dependency and tool lock files code-owned
  (`uv.lock`, `Cargo.lock`, `mise.*`, …); see Q1, Q3 and D3 in the archived `allow-auto-merge`
  handoff.

## Later
- GuardedSleep (Rust workspace, Android Kotlin, web TS) adopts specward; needs its own migration
  plan (it already has `openspec/`).
- `cloakrs` (Rust, MIT, `cloakrs-cli` 0.4.0) as a PII pre-commit hook in the agent repos, after
  the human's check. Static review 2026-12-03: IBAN (country length + mod-97) and Steuer-ID
  (MOD 11,10 + digit rule, only with `--locale de`) drop invalid values; hook `cloakrs-scan`
  (`language: system`, exit 0/1/2) prints counts per file, `scan` prints raw values; no inline
  suppression (only `allow_list` in `.cloakrs.toml`); no German phone, plate or RVNR detectors;
  one main author. Check: `cargo install cloakrs-cli --version 0.4.0 --locked`, then
  `cloakrs scan t.txt --locale de` on synthetic values — expected hits: `DE89 3704 0044 0532 0130
  00` and `DE89370400440532013000` (ISO example), `65929970489` (published example); expected
  misses: `DE88 3704 0044 0532 0130 00`, `65929970480` (bad check digit), `12345678903` (valid
  check digit, fails the digit rule). Pin the version in `.pre-commit-config.yaml`.
- `--summary` lists tests removed or newly skipped compared with the base branch's JUnit report
  (language-generic, more precise than deleted lines under `tests/`). Trigger: an agent silently
  removed or skipped a test.
- `lockvet` + `actions/dependency-review-action` (allow-licenses) in specward CI and the pilots
  once an agent PR adds a dependency; pin by SHA.

## Related, outside this repo
- `kiss` skill in `ditschi/agent-skills` (separate session, local repo
  `/home/family/documents/DIY/sbx/agent-skills`), and `plan-readiness` from ROADMAP 2.
