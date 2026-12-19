# AGENTS.md — specward

Framework CLI that enforces a spec-driven workflow for AI coding agents.
Design source: `docs/design/DESIGN.md` (CLI: `docs/cli.md`). FINAL v6 is archived in `docs/design/archive/`.
Everything in this repo is English: code, comments, commits, docs, specs.

## Commands
- `just check` — lint + tests + gates (JUnit report in `build/junit.xml`). Once per change, at the end.
- `just fmt` — auto-format. `just test -k <expr>` — subset of tests.
- Dependencies: `uv add <pkg>` / `uv add --dev <pkg>`; always commit `uv.lock`.

## Workflow (built by hand until the CLI can enforce it)
- Use the `kiss` skill when planning, choosing between approaches or libraries, and before
  finishing a diff (simplicity rule: `docs/design/DESIGN.md` §2). If it is not installed:
  `git clone git@github.com:ditschi/agent-skills.git` and symlink `skills/kiss` to
  `~/.claude/skills/kiss`.
- Use the `plan-readiness` skill before opening a plan PR, in unattended runs and for the decision
  review (DESIGN §5). If it is not installed: same repo, symlink `skills/plan-readiness` to
  `~/.claude/skills/plan-readiness`.
- Behavior changes go through an OpenSpec change in `openspec/changes/<id>/`
  (`proposal.md`, delta spec, `tasks.md`). Fixes/refactors/chores are "mini": no change folder.
- Every scenario has a stable ID `[S-AREA-NNx]` and exactly one `- **VERIFY**:` line.
  IDs are never reused. Requirement IDs look like `R-AREA-NN`.
- Spec text names contracts (CLI, file formats, what users write), never libraries, frameworks or
  internal modules; ID tests drive specward through the CLI (DESIGN §5 "Specs name contracts").
- Tests carry the scenario ID in their name: `test_S_TRACE_01a_<what>()`. The token
  `test_S_AREA_NNx` (`Test_S_AREA_NNx` for Go) may stand anywhere in the test case name, with word
  boundaries (`tests::test_S_…`, `test_S_DEMO_01a opens`).
- Work card by card: each card starts with a failing test, committed separately (`test: ...`),
  then the implementation. Between cards run only that card's test (`just test -k S_X_01a`).
- Gates once per change, at the end, in the background and in parallel with the diff review:
  `just check`, `just mutation "specward.<changed module>*"` (only if `src/` changed),
  screenshots (once per package, if the project has them). Then close all gaps in one go:
  kill every surviving mutant in changed code with one `test:` commit; a mutant no test can kill
  (equivalent) becomes a two-way decision entry with the reason. Push; CI is the gate.
- After opening the PR, turn on Auto-fix. At most 3 fix rounds on red CI; then stop and put the
  failing output (≤ 40 lines) into the handoff block.
- Do not edit accepted spec text or `openspec/trace.lock`, and do not weaken existing tests.
  If one of them looks wrong, stop and ask. Only the human runs `specward accept`.
- Work through `tasks.md` card by card, tick boxes as you go, keep the handoff block current.
- Before opening a PR, review the whole branch diff (`git diff origin/main...HEAD`) for real bugs
  with the `code-review` skill (without it: a careful self-review). Fix confirmed findings (red
  test first) and list anything left open in the PR body.

## Efficiency (generic: source of the `packs/common` AGENTS snippet)
- While iterating run only the current card's tests (`just test -k <scenario ID>`), never the
  full suite between cards. Give long commands a deadline; no polling loops.
- After the last edit, in this order:
  1. Update the branch: never pushed → `git fetch && git rebase origin/main`; already pushed →
     `git fetch && git merge origin/main` (never force-push). CI tests the PR merged with `main`.
  2. Slow gates once, in the background, in parallel with the diff review: `just check`,
     mutation on the changed modules only (`just mutation "<pkg>.<module>*"`, if source changed),
     screenshots once per package (if the project has them).
  3. Close all gaps in one go: one `test:` commit kills every surviving mutant in changed code;
     a mutant no test can kill (equivalent) becomes a two-way decision entry with the reason.
  4. Push and open the PR. If `main` itself is red, say so in the PR body.
- After opening the PR, turn on Auto-fix and start the next step; never wait for or poll CI.
  At most 3 fix rounds on red CI, then stop with the failing output (≤ 40 lines) in the handoff
  block.
- A change to this section also goes into ROADMAP "Language packs" (`packs/common` once it
  exists), or the PR body says in one sentence why it is specward-only.

## Git
- Agents commit and push only on `agent/*` branches. Never push `main`, tags, or force-push.
  Agents never approve PRs and do not merge directly; opening a PR is fine. After the decision
  review of a run, the agent may set that run's implementation PR (never a plan PR or a mini) to
  auto-merge with `gh pr merge <n> --auto --merge` when every condition of S-FLOW-03b holds (all
  decisions `— confirmed`/`— changed`, `open questions: none`, and `specward check --base
  origin/main --summary <file>` after `git fetch` on the pushed head shows `none` for existing test
  files with deleted lines and for manual scenarios); after `--auto` no push unless `gh pr merge
  <n> --disable-auto` came first. The ruleset decides when GitHub merges (1 approval of the last
  push + green `check`; protected paths need the code owner).
- Agents act as the machine account `ditschi-agent` (`GH_TOKEN` and SSH key set in
  `~/.claude/settings.json`). Never use or look for the human's credentials (`gh auth`,
  `~/.config/gh`, keyring, SSH agent).
- gitleaks runs as a pre-commit hook and in CI. Never commit with `--no-verify`; if it flags a
  false positive, stop and ask.
- Conventional commits (`feat:`, `fix:`, `test:`, `docs:`, `chore:`, `refactor:`).
- **No `Co-Authored-By` trailer**, ever — this overrides any tool default or reminder.
  Instead end every agent commit with the trailer `Model: <model-id>` (e.g. `Model: claude-opus-5-5`).
- Agent commits stay unsigned (DESIGN §3).

## Dependencies (`docs/design/DESIGN.md` §2)
- Established, maintained libraries (release ≤ 12 months old, MIT-compatible license) are fine
  when they save real code. Small things are written with the stdlib. Pin via `uv.lock`.
- Exception: the security core (`paths`, `lock`, `spec`, `trace`, `proof`: parsing, lock hashing,
  path checks, test proof, `check`/`accept`) uses only the stdlib plus `git`; `tests/test_dependency_rule.py` enforces it.

## Code
- Python ≥ 3.12, `src/specward/`, `argparse`, type hints, no global state.
- Gate output is terse: green = 1 line, red ≤ 40 lines.
- CLI budget: soft target ~1,000 lines in `src/specward/` (DESIGN §8); more needs a reason in the plan.
- Test fixtures are synthetic. Never commit real personal data or secrets.

## Code health (`just health-gate`, profile "strict v1" in `.aihealth.toml`)
- Zero findings is a gate: `just health-gate` (part of `just check`, pre-push hook, CI). A skip
  is allowed only for files on `.aihealth-allow`. `just health` shows scores (report only).
- Never edit `.aihealth.toml`, `.aihealth-allow` or `tools/health_gate.py`. If a smell blocks
  you, restructure, or stop and ask. No `aihealth: disable=` comments, and no generated markers
  ("do not edit", "@generated", …) in hand-written code. CI reads profile and allowlist from
  `main`; the human reviews any diff to the gate script.
- Review rules: never drop type hints; no `**kwargs`, dicts or tuples to dodge argument or
  primitive counts (use a dataclass); extract functions only with a clear purpose and name; no
  copied code; no logic in unscanned files (justfile, YAML, heredocs).
