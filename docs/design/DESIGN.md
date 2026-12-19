# specward — design

Status: target design after the KISS review of 2026-12-01 (record: [kiss-review.md](kiss-review.md)).
Replaces FINAL v6, which is kept in [archive/](archive/) as background and as a source of reasons.
Where this file and the archive disagree, this file wins.

## 1. Goal

Spec-driven work with AI coding agents for one solo developer. The human plans and accepts specs,
agents implement unattended while the human is away, and the human can trust that:

- (a) accepted spec text was not changed silently,
- (b) every accepted scenario has a passing proof,
- (c) agents cannot weaken that by editing tests, specs or gates without it showing up,
- (d) the result is reviewable when the human comes back to it.

Software first; firmware and homelab projects later, when a real one exists.

## 2. Simplicity rule

Recommend the technically most sensible solution with the least total cost of ownership over its
lifetime: own code, dependencies, concepts the human must remember, manual steps, and the cost of
adding it later. Fewest lines is not the goal; an established library that saves real code is
simpler than hand-written code (dependency rules below). Extra complexity must
name a concrete, likely failure or cost it prevents. Long-term maintainability is a valid reason.
For one-way decisions prefer the reversible option. Recommendations already weigh the arguments for
keeping something; they are the most probably correct decision, not the most minimal one.

Rule for growing the specward: **a feature is added when a real failure has happened or is
clearly likely, not because it might be useful.** Deferred features are listed in §9.

**Dependencies** (formerly ADR 0001, 2026-11-30):
1. Established, maintained libraries (latest release ≤ 12 months old, MIT-compatible license)
   are fine when they noticeably reduce our own code.
2. Small things (a parser of a few dozen lines, a helper, a format we control) are written with
   the stdlib.
3. Everything is pinned through `uv.lock` (committed); CI runs `uv sync --locked`. Dev-only tools
   live in the `dev` dependency group.
4. **Security core** — the modules `paths`, `lock`, `spec`, `trace` and `proof` (parsing, lock
   hashing, path checks, test proof, `check`/`accept`) — uses only the stdlib plus `git`, so a bug
   or compromise in a dependency cannot fake an acceptance or a green gate. `tests/test_dependency_rule.py` enforces it.

Record: `tomli-w` (to write `trace.lock`) was not added — its latest release (1.2.0, 2025-01-15)
fails rule 1, and the lock writer is a few stdlib lines (rule 2). `specward` has no runtime
dependencies; adding one needs a line here with date, package and reason.
Record: 2026-12-02, `mutmut` 3.9.0 (released 2026-11-28, BSD-3-Clause) added to the `dev` group
for the nightly mutation-testing job (§8).
Record: 2026-12-03, `aihealth` 0.7.2 (epatel/ai-health, released 2026-11-28, MIT) added to the
`dev` group, pinned to git rev `1c233dd` because it is not on PyPI. It fails "established" (one
maintainer); accepted because it is dev-only, runs as a subprocess outside the security core and
is replaceable behind `just health`. Its parser pack downloads ~23 MB of native parsers on first
use into `~/.cache/tree-sitter-language-pack`, outside `uv.lock`.

## 3. Threat model

The agent is an **eager intern**: it takes shortcuts to get to green (edits the test, loosens an
assert, skips a test, rewords a spec, rewrites the lock, claims "done" without running, touches CI),
but it does not deliberately deceive, forge or hide. Defences are chosen accordingly:

- What the human sees in a PR diff needs no machine enforcement, only a **summary line** so it is
  not lost in a long diff.
- What a diff does not show — **absences and non-executions** (missing test, skipped test, test
  that never ran, test that asserts nothing, silent hash drift) — needs a machine check.
- Forgery, replay, malicious `conftest.py`, secret theft and sandbox escape are out of scope.
  The trust anchor is GitHub (§4), not signatures. Retrofitting signatures later is additive and
  cheap; revisit if the agent model changes.

## 4. Trust anchor: the ruleset decides who merges to `main`

| | Human (`ditschi`) | Agent (`ditschi-agent`, machine account) |
|---|---|---|
| Repo role | admin | collaborator, **write** |
| Read via `gh`, CI logs, issues | yes | yes |
| Push `agent/*`, open PRs | yes | yes (CI is done before the review) |
| Approve a PR | yes, also `gh pr review --approve` | not its own PRs (GitHub forbids self-approval) |
| Merge to `main` | after approval + green `check` | only via `gh pr merge --auto` under S-FLOW-03b; GitHub merges once the ruleset is met |
| Tags | yes | no |

**Ruleset `main`** (public repos): PR required, 1 approval, approval of the most recent push,
required status check `check`, code owner review, no force push, no deletion; bypass only for
the admin role in "pull request" mode (so the human can merge own plan PRs). **Ruleset tags**:
creation, update and deletion blocked; bypass admin only.

**CODEOWNERS** (`.github/CODEOWNERS`) owns the protected paths of §6 plus the health-gate files,
so the human reviews every change there. A PR the human authors on a code-owned path needs the
admin bypass, since nobody can approve their own PR. A project may set the approval count to 0
("no review"); specward keeps 1. Unverified: whether GitHub enforces code owner review with 0
required approvals (the docs are silent; michelwils/groundwork ADR 0014 saw an owner-authored PR
merge without approval). Until a live test settles it (ROADMAP Language packs), a no-review repo
has no CODEOWNERS guarantee.

**Agent identity** (all Claude sessions are agents; the human works in a normal terminal):
`~/.claude/settings.json` sets `env` — `GH_TOKEN` = the machine account's token (classic, scope
`repo`; fine-grained tokens cannot reach another user's repos), `GH_CONFIG_DIR` = an empty
directory (so `gh` without `GH_TOKEN` finds no keyring login of the human), `GIT_SSH_COMMAND`
with the machine account's key, `IdentitiesOnly=yes` and `ControlPath=none` (otherwise git reuses
an open SSH master connection authenticated as the human), and a `SessionStart` hook that writes
`export SSH_AUTH_SOCK=/dev/null` to `$CLAUDE_ENV_FILE` (an `env` entry does not override the
inherited agent socket) — plus `permissions.deny` for `Bash(gh auth:*)`,
`Bash(secret-tool:*)` and reading `~/.config/gh/**`. This holds against the eager intern, not
against deliberate circumvention; a separate OS user or container is deferred.

**Secrets:** GitHub push protection (on for this repo) scans every push, including `agent/*`
branches, which are public the moment they are pushed. It only knows provider token patterns and
does not exist for private user repos, so **gitleaks** runs too: as a `pre-commit` hook (catches
secrets before they are committed, also generic ones, also in private repos) and as a CI job
running the same gitleaks version over the full history (catches commits made with `--no-verify`;
the hook itself only scans staged changes, so CI cannot simply reuse it).

**Private repos** (GitHub Free has no rulesets there): soft protection only — the AGENTS.md rule
"never approve, no direct merge, never push `main`" plus the deny rules (no rulesets there,
so GitHub offers no auto-merge either). Documented as weaker; GitHub Pro if a private repo becomes
important.

The ruleset is committed (`.github/rulesets/*.json`) and applied with `just ruleset` (human token).
The required check `check` is pinned to the GitHub Actions app (`integration_id` 15368), so a
commit status named `check` posted with the agent's token does not count. `check` is an aggregate
job that is green only if the test matrix and the gitleaks job are green.

**Known residual risks:**
- Workflows run from the PR head, so an agent can edit `.github/**` and neuter the check. Not
  closed technically; `.github/**` is in the protected-path summary (§6), and CODEOWNERS makes the
  human review every `.github/**` change (in no-review repos only once the live test confirms it).
- In a no-review repo the S-FLOW-03b summary conditions are an agent rule only (a removed or
  skipped test outside a deleted line, or one outside `tests/`, is not listed); if it is ever
  ignored, that is the trigger for locked-test hashes (§9). A change whose PR lists manual
  scenarios is never auto-merged.
- A write collaborator may approve PRs authored by others, so the agent account could approve and
  then merge a PR whose last push came from the human. The content is the human's own; AGENTS.md
  forbids it. The human merges own PRs via the admin bypass, which also skips `check`.

## 5. Workflow

**Mini** (fix, refactor, chore — no behavior change): no change folder, normal PR.

**Change** (new or changed behavior), two PRs:

1. **Plan PR.** A planning session (grill-me + KISS skill) writes `openspec/changes/<id>/`:
   `proposal.md` (optional, short), delta spec, `tasks.md` with cards and a handoff block. The
   human reviews, runs `specward accept <id>` in their own terminal, commits `openspec/trace.lock`,
   approves and merges. A plan PR touches only `openspec/changes/<id>/**` and `openspec/trace.lock`.
2. **Implementation PR.** An agent branches `agent/<id>` from `main` and works card by card: each
   card starts with a red test committed separately (`test: …`), then the implementation (`feat: …`);
   between cards only that card's test runs. Gates run once, at the end, in the background:
   `just check`, mutation on the changed modules, screenshots once per package. All gaps are
   closed in one go, then the agent pushes; CI is the gate, Auto-fix gets at most 3 rounds.
   The last card archives the change (delta merged into `openspec/specs/`, folder moved to
   `openspec/changes/archive/`). The agent reviews the whole branch diff for bugs, fixes what it
   finds, then opens the PR. The implementation PR **must not touch
   `openspec/trace.lock`** — so an agent can never accept spec text, and spec plus code are never
   accepted in one merge.
3. **Review.** The human reads the CI summary and the diff, then approves (with auto-merge set,
   the approval merges) or runs `gh pr review N --approve && gh pr merge N`.

### Unattended runs

The human starts an executor on an accepted plan and reviews once the run is done or has stopped.
The exact rules are the accepted `workflow` spec (`openspec/specs/workflow/spec.md`, R-FLOW-01–03);
the skill `plan-readiness` (`ditschi/agent-skills`) carries the procedures.

- **Readiness probe** (R-FLOW-01). Before the plan PR, one subagent sketches a test per scenario,
  computes every example row (with code where arithmetic is involved), checks new dependencies
  online against §2, checks done commands against card order and the cards against the line
  estimate. It returns findings only; each is grilled and fixed, or logged as a two-way decision.
- **Decide by reversibility** (R-FLOW-02). A question the plan does not answer is one-way if it
  is in the default list (on-disk format, public CLI, security core, accepted spec text, new
  runtime dependency, architecture across modules, a choice later cards build on) or the plan
  names it; else two-way. Optional counterweight: one subagent argues against the best guess; if
  it disagrees, the question is one-way.
- **Two-way:** continue on the best guess and append a decision entry to the handoff block:
  `- D<n> [two-way] <question> — chose <choice>; alternatives: <…>; why: <…>`.
- **Stop** (one-way, or a done command still failing after the third attempt): finish and commit
  the independent cards, write the question with prepared options (or the failing output,
  ≤ 40 lines) into the handoff block, push, and stop without opening a PR.
- **Decision review** (R-FLOW-03). Once the run is done or has stopped, before approving or auto-merge
  (S-FLOW-03b lists when the agent may set it), the agent grills the human over the decision entries one at a time (`grilling` skill) and appends
  ` — confirmed` or ` — changed: <what>`; every change becomes a fix on the branch, or a follow-up
  in `openspec/ROADMAP.md` (named in the entry) when the fix needs new accepted spec text.

### Specs name contracts, not implementations

Accepted spec text is hashed and only the human re-accepts it, so it holds what must not change
silently: observable behavior and external contracts. Boundary test: would a user, operator or
integrator notice if we changed it? Yes → spec. No (language, library, framework, internal module,
test runner, CI tooling) → not in spec text; the stack is recorded where decisions live (here §2
and its record lines, in projects a decisions file or ADRs). A spec may name a protocol, file
format, env var or tool its users write against (R-TRACE-12 names `pytest.raises`), never what
implements it. ID tests drive the product through its public interface (CLI, HTTP, UI, published
API, file format), so a refactor or tool switch leaves them unchanged. Switching the language, a
runtime dependency or the architecture across modules stays one-way (R-FLOW-02).

## 6. The gate: `specward check`

One command; CLI reference in [../cli.md](../cli.md). Deterministic, stdlib only (security core).

**Spec format** (overlay on OpenSpec): requirement `### Requirement: R-AREA-NN <title>`, scenario
`#### Scenario: [S-AREA-NNx] <title>` (ID extends the requirement ID, never reused), GIVEN/WHEN/THEN
bullets, optional example table, exactly one `- **VERIFY**: test|manual`. Optional flat `key: value`
front matter, not hashed. `> OPEN: …` marks an open question.

**`openspec/trace.lock`** (TOML, unsigned): `[scenarios."S-…"]` with `text_hash`
(`sha256:<hex>`, whitespace-normalized scenario block) and `change_id`. Keyed by ID, so moving a
scenario between files (archive) does not change its entry.

**Rules, always:**
- every spec file and active change delta parses strictly (headings, IDs, one VERIFY line);
- every lock entry matches an existing scenario with the same hash (else: drift / orphan);
- every scenario in `openspec/specs/` has a lock entry (accepted);
- unaccepted scenarios in active changes are a warning.

**With `--base REF`** (CI on PRs and pushes to `main`; base = `origin/main`):
- every scenario in specs and active changes must be accepted; `> OPEN:` fails;
- if the PR changes `openspec/trace.lock`, it may touch nothing outside `openspec/changes/**`
  (plan PR rule), and every lock entry added, changed or removed must belong to a change folder
  the PR touches.

**With `--junit PATH`** (CI runs the tests in the same job, so the report is fresh by construction;
on a PR it tests the merge ref, so a stale branch cannot pass. That CI run is the authoritative proof;
a local `just check` is a pre-flight, and a scoped run's report is no proof: missing scenarios fail).
PATH is a JUnit report or a directory: every `*.xml` file under it (recursively, case-sensitive)
is read as a JUnit report and the test cases are merged, so every XML file there must be a report
(Gradle writes one per test class). The test proof is language-generic:
- a test case *carries* `S-AREA-NNx` when its JUnit `name` contains the ID token
  `test_S_AREA_NNx` (or `Test_S_AREA_NNx` for Go) anywhere, with word boundaries: before it the
  start or a character other than a letter, digit or `_`; after it the end or a character other
  than a letter or digit (`tests::test_S_…` from nextest, `Test_S_…/case`, `test_S_…()`,
  `test_S_DEMO_01a opens` from Catch2/Jest). Uppercase only; the first `test_S_`/`Test_S_` at
  such a start decides;
- every scenario in `openspec/specs/` with `VERIFY: test` has at least one test case that
  carries its ID, and all of them passed (skipped, xfail, error, missing = no proof);
- a test case with an unknown or malformed scenario ID fails;
- a skipped test case carrying the ID of a scenario that exists only in an active change fails
  (red and missing tests stay allowed there);
- hollow tests fail. The scan reads every file git tracks or that is untracked and not ignored
  (so `--junit` needs a git repository), with a supported extension and an ID token in it.
  Python is parsed (`ast`): the file must parse and every function carrying an ID contains an
  `assert` or `pytest.raises`. Rust, C/C++, Go, JS/TS and Kotlin/Java use one brace rule: from
  each ID token, the body runs from the next `{` to its matching `}` (braces in `"…"` strings,
  `//` and `/* */` comments do not count) and must contain one of the language's assertion
  tokens outside strings and comments (table in R-TRACE-12); a token without a later `{` or a
  matching `}` fails the file. The brace rule is a heuristic with known limits: char literals
  with braces, Rust raw strings, backtick strings, asserts in helper functions,
  `#[should_panic]`, Kotlin expression bodies, an ID in a comment. Packs set conventions that
  keep tests inside the rule (`assert!(r.is_err())`, block bodies in Kotlin);
- an ID test case whose test name the scan did not find (unsupported language, generated name)
  warns "assertion not checked"; the exit code stays the same;
- `VERIFY: manual` scenarios are counted in the summary line (`N verified, M manual`); listing
  the ones a PR adds or changes is the job of `--summary`.

**Summary** (`--summary FILE`, needs `--base`; CI passes `$GITHUB_STEP_SUMMARY`; warnings only):
protected paths touched (`openspec/specs/**`, `openspec/trace.lock`, `.github/**`, `justfile`,
`pyproject.toml`, `.pre-commit-config.yaml`, `AGENTS.md`, `.claude/**`), existing test files with
deleted lines, manual scenarios of the changes the PR touches (by lock `change_id`, also archived
ones; the human ticks them in the PR), lock entries added/changed/removed.

Output: green = 1 line, red ≤ 40 lines. Exit codes 0 ok, 1 gate failed, 2 usage error.

## 7. Project files

```
AGENTS.md                      ~40 lines: commands, workflow, git rules, "never approve, auto-merge only under S-FLOW-03b, never push main"
.github/CODEOWNERS             the human owns the protected paths (§4)
.claude/settings.json          hand-written: permissions.deny for the protected paths
.pre-commit-config.yaml        gitleaks (plus formatters if wanted)
.github/workflows/ci.yml       gitleaks, lint, tests (JUnit), health gate, specward check --base … --junit … --summary …
openspec/specs/<cap>/spec.md   accepted behavior
openspec/changes/<id>/         proposal.md (optional), specs/<cap>/spec.md, tasks.md
openspec/trace.lock            acceptance hashes
justfile                       fmt, lint, test, check, health, health-gate
.aihealth.toml                 code health profile "strict v1" (`just health`, §8)
.aihealth-allow                files the health gate accepts as skipped, with a reason
tools/health_gate.py           absolute code health gate (`just health-gate`, §8)
```

CI installs `specward` from a pinned tag (`uv tool install git+…@<tag>`); `ci.yml` is a protected
path. Language support (the hollow-test scan) is built into specward; there is no per-language
setting. Language packs are the project files that produce the JUnit report and teach the agent
the naming rule (AGENTS snippet, justfile recipes, CI job, runner config). They form a Copier
template in `packs/` (`packs/common/` plus `packs/<lang>/`), extracted from the pilots; a project
runs `uvx copier copy` and later `copier update` from the tag CI pins, and
`.copier-answers.yml` records its languages. Until the first pack exists, a new project copies
these files by hand.

## 8. Quality of the specward itself

- `just check` (lint + tests + `specward check` on its own specs) once per change, at the end (§5).
- Attack fixtures (the eager-intern shortcuts above) are ordinary tests.
- Mutation testing: `mutmut` on `src/specward/` as a nightly / manual CI job, report-only at first;
  a threshold becomes a gate once the score is stable. Agents run it once per change on the
  changed modules (`just mutation "specward.<module>*"`, §5), never per card: a full run costs
  about an hour and per card it found little. For projects: opt-in, changed files only,
  report-only — switch on when a hollow test was seen or the code is critical (e.g. firmware).
- Code health: zero findings under the shared profile "strict v1" (`.aihealth.toml`, aihealth §2),
  enforced by `tools/health_gate.py` (`just check`, pre-push, CI with profile and allowlist read
  from `origin/main`); repos with existing debt adopt the profile with a ratchet gate instead (§9).
- Soft CLI budget: ~1,000 lines in `src/specward/`; exceeding it needs a reason in the plan.

## 9. Deferred (add when a real need shows up)

| Feature (archive reference) | Trigger to build it |
|---|---|
| SSH-signed accept, approval records, `lock-tests`, `merge`, `push`, agent commit signing (FINAL #2, #3b) | agent model stops being "eager intern", or the merge path turns out to be open |
| Locked-test hashes in `trace.lock` | an agent weakened an existing test and review missed it |
| `setup`, `sync`, `doctor`, `migrate`, `usage`, `specward hook` (FINAL #3, #4) | the same manual setup step went wrong twice; `just ruleset` comes first |
| VERIFY values beyond `test`/`manual`, evidence files, `run-check`, `examples` (FINAL §3.3) | first firmware or homelab project |
| Lite/Voll tiers (FINAL §7) | second real project built with the specward |
| Voll skills, reviewer subagents, model routing, context hooks (FINAL §5, EFFICIENCY) | measured need; efficiency settings are personal Claude config, not specward code |
| Example-row count check, `art:` / `kind:` front matter | a concrete failure it would have caught |
| Code health gate files (`.aihealth.toml`, `.aihealth-allow`, `tools/health_gate.py`) in `PROTECTED` | an agent edited the gate |
| Ratchet code health gate (no new or worsened finding, count not above the merge base) | a repo with findings adopts the strict v1 standard |
| Proof across runs: "affected scenarios" mode or a proof cache keyed by the tree hash of the test inputs (GuardedSleep test-efficiency analysis, 2026-12-05) | a specward project's full CI test run takes over ~15 min, or its CI path-filters test jobs |
