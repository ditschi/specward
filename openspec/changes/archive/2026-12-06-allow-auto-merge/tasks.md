# Tasks: allow-auto-merge

Work orders for the executor session (may run unattended). Work top to bottom; one commit per card,
conventional commits ending with the trailer `Model: <model id>`, never `Co-Authored-By`, never
`--no-verify`. Push only to `agent/allow-auto-merge`. Do not edit `specs/workflow/spec.md` of this
change, accepted spec text or `openspec/trace.lock`.

Unattended rules: DESIGN §5 "Unattended runs" (two-way → best guess + decision entry; one-way or a
done command failing three times → finish independent cards, push, stop without a PR).
One-way for this plan, besides the default list: any change to the CODEOWNERS path list or to a
ruleset parameter other than `require_code_owner_review`.

Sources to read first: `AGENTS.md`, `docs/design/DESIGN.md` §4, §5, §7, `proposal.md`,
`specs/workflow/spec.md` (this change), `openspec/specs/workflow/spec.md`,
`.github/rulesets/main.json`, `src/specward/summary.py` (`PROTECTED`, summary line texts).

Both scenarios are `VERIFY: manual`: no red tests. The human ticks S-FLOW-03a and S-FLOW-03b in
the implementation PR by reading the text that implements them (the PR body names file and
section). Because the PR touches manual scenarios, S-FLOW-03b itself forbids auto-merge for it:
the human merges.

Wording rule for every card: the agent never approves and never merges directly; it may run
`gh pr merge <n> --auto --merge` only when every condition of S-FLOW-03b holds; the ruleset
decides what happens then (review required → the approval merges; no review → green `check`
merges). Code owner review on the protected paths needs the human in either case.

## 0. Setup

- [x] **0.1 Branch.** `agent/allow-auto-merge` from `origin/main` (after this plan PR is merged and
  `trace.lock` carries the accepted R-FLOW-03, S-FLOW-03a, S-FLOW-03b).
  Done: `just check` green.

## 1. GitHub config

- [x] **1.1 CODEOWNERS and ruleset.** New `.github/CODEOWNERS`: one comment line naming DESIGN §4,
  then one line per path, owner `@ditschi`, anchored with a leading `/`, directories with a
  trailing `/`: `/.github/`, `/justfile`, `/pyproject.toml`, `/.pre-commit-config.yaml`,
  `/AGENTS.md`, `/.claude/`, `/openspec/specs/`, `/openspec/trace.lock`, `/.aihealth.toml`,
  `/.aihealth-allow`, `/tools/health_gate.py` (the owner's list plus `.pre-commit-config.yaml`
  from `summary.py` `PROTECTED`, Q3).
  `.github/rulesets/main.json`: `"require_code_owner_review": true`; nothing else changes. The
  live ruleset changes only when the human runs `just ruleset` after the merge.
  Done: `python3 -m json.tool .github/rulesets/main.json >/dev/null`; push the branch, then
  `gh api "repos/ditschi/specward/codeowners/errors?ref=agent/allow-auto-merge" --jq '.errors |
  length'` prints `0` (a 404 or permission error is a failure, not `0`); `just check` green.

## 2. Docs

- [x] **2.1 AGENTS.md.** "Git" section: replace "Agents never merge or approve PRs; … green
  `check`)." with: agents never approve and never merge directly; after the decision review of a
  run, the agent may run `gh pr merge <n> --auto --merge` when every condition of S-FLOW-03b holds
  (all decision entries `— confirmed`/`— changed`,
  `open questions: none`, and `specward check --base origin/main --summary <file>` after
  `git fetch` on the pushed head shows `none` for existing test files with deleted lines and for
  manual scenarios); after `--auto`, no further push unless `gh pr merge <n> --disable-auto` came
  first; the ruleset decides when GitHub merges (here: 1 approval of the last push + green `check`;
  protected paths need the code owner). Keep it at ≤ 6 lines.
  Done: `grep -n "never merge" AGENTS.md` prints nothing; `just check` green.
- [x] **2.2 DESIGN and cli.md.** `docs/design/DESIGN.md`:
  - §4 heading → "Trust anchor: the ruleset decides who merges to `main`". Table row "Merge to
    `main`": human "after approval + green `check`"; agent "only via `gh pr merge --auto` under
    S-FLOW-03b; GitHub merges once the ruleset is met". Ruleset paragraph: add code owner review
    and `.github/CODEOWNERS` (the protected paths of §6 plus the health-gate files); a project may
    set the approval count to 0 ("no review"), specward keeps 1. Unverified (Q1): whether GitHub
    enforces code owner review with 0 required approvals (docs silent; a third-party test,
    michelwils/groundwork ADR 0014, merged an owner-authored PR without approval); until a live
    test settles it, a no-review repo has no CODEOWNERS guarantee. A PR the human authors on a
    code-owned path needs the admin bypass, since nobody can approve their own PR.
  - §4 residual risks: the "workflows run from the PR head" bullet now says CODEOWNERS makes the
    human review every `.github/**` change, also in no-review repos; add one bullet: in a no-review
    repo the S-FLOW-03b summary conditions are an agent rule only (a removed or skipped test
    outside a deleted line, or one outside `tests/`, is not listed); if it is ever ignored, that is
    the trigger for locked-test hashes (§9). A change whose PR lists manual scenarios is never
    auto-merged.
  - §4 "Private repos": "never merge or push to `main`" → "never approve, never merge directly,
    never push `main`" (no rulesets there, so GitHub offers no auto-merge either).
  - §5 step 3 "**Review.**": the human reads CI summary and diff, then approves (with auto-merge
    set, the approval merges) or runs `gh pr review N --approve && gh pr merge N`. Decision review
    bullet: "before approving" → "before approving or auto-merge", and name S-FLOW-03b in one
    clause.
  - §7 AGENTS.md line: `"never merge/push main"` → `"never approve, auto-merge only under
    S-FLOW-03b, never push main"`; add a `.github/CODEOWNERS` line.
  `docs/cli.md` "Not commands": "merge → GitHub after approval" → "merge → GitHub once the
  ruleset is met (the human's merge, or auto-merge set by the agent under S-FLOW-03b)".
  Done: `grep -n "only the human merges\|merge → GitHub after approval\|never merge" docs/design/DESIGN.md
  docs/cli.md` prints nothing; `just check` green.
- [x] **2.3 ROADMAP and HANDOFF.** `openspec/ROADMAP.md` §8: mark done (one line, PR number once
  known) and keep the decisions; Language packs bullet on the ruleset/CODEOWNERS template: add that
  the "auto-merge without review" answer needs (a) a live test that code owner review holds with
  0 approvals for a PR by the agent account, before the template offers it (Q1), (b) a way for
  implementation PRs to pass `/openspec/specs/`, which every archive touches (Q3), and (c) the
  project's dependency and tool lock files code-owned (`uv.lock`, `Cargo.lock`, `mise.*`, …; D3). `docs/design/HANDOFF.md` "Next steps": add a step
  for this change (implemented, archived, waiting for merge; human runs `just ruleset` after the
  merge).
  Done: `just check` green.

## 3. Archive, review, PR

- [x] **3.1 Archive.** In `openspec/specs/workflow/spec.md`, replace R-FLOW-03 (heading,
  requirement text, S-FLOW-03a) with the MODIFIED version from this change's delta, including
  S-FLOW-03b, hash-equal; `git mv` the folder to
  `openspec/changes/archive/<date>-allow-auto-merge/`.
  Done: `uv run specward check` ends with `0 in active changes (0 accepted)` and reports every spec
  scenario accepted; `git diff origin/main -- openspec/trace.lock` is empty.
- [x] **3.2 Review and PR.** Review `git diff origin/main...HEAD` (code-review skill or careful
  self-review), fix confirmed findings, `git fetch && git rebase origin/main`, `just check`, open
  the implementation PR. The body names file and section for S-FLOW-03a and S-FLOW-03b, lists the
  decision entries for the decision review, and lists the human steps: tick both scenarios,
  approve and merge (no auto-merge: manual scenarios), then `just ruleset` in the human's terminal.

## Handoff

<!-- specward:handoff -->
status: implemented (2026-12-06), merged as #35 before the decision review ended; decision review
  2026-12-06: D4, D6, D9 confirmed, D5, D7, D8 changed (fixes in a follow-up mini PR); next: `just ruleset`
last card: 3.2
tests: none in this change (`VERIFY: manual`)
lines: 0 in `src/specward/`; 76 added, 21 removed doc/config/spec lines outside the change folder
gates: `just check` green after card 3.2 (self-review: no findings)

readiness probe (subagent, 2026-12-05), findings fixed in the plan:
- Code owner review with 0 approvals: docs silent (rulesets, about code owners, auto-merge pages);
  michelwils/groundwork ADR 0014 saw an owner-authored PR merge without approval → UNCLEAR, Q1.
- `openspec/specs/` is hash-protected only for scenarios and their requirement text (intro prose,
  terms, front matter are not) → keep it in CODEOWNERS, Q3.
- S-FLOW-03b: "no open question" had no checkable form → `open questions:` reads `none`.
- S-FLOW-03b: a push after `--auto` (e.g. a CI auto-fix) would merge unchecked content in a
  no-review repo → no push after `--auto` without `--disable-auto` first.
- S-FLOW-03b: local summary can lag CI → run after `git fetch` on the pushed head.
- Card 1.1 done command needs the pushed branch (404 on `main`) → push first, 404 = failure.
- Card 2.2 missed the "Private repos" bullet ("never merge"), human-authored PRs on code-owned
  paths (admin bypass) and "all-manual changes never auto-merge" → added.
- Line estimate ~30–40 too low → ~100–120.
- Human steps: `specward accept` before 0.1; `just ruleset`, ticking, approving after the merge.

decisions (planning session, reversible):
- D1 [two-way] S-FLOW-03a keeps its ID — chose MODIFIED with the same ID plus ADDED S-FLOW-03b
  inside R-FLOW-03; alternatives: REMOVED 03a + new IDs, or a new requirement R-FLOW-04; why:
  MODIFIED keeps IDs (precedent rename-decision-review D1, add-pr-rules S-TRACE-12b); the auto-merge
  rule is part of "what happens after the decision review". — confirmed
- D2 [two-way] Merge method for auto-merge — chose `--merge`; alternatives: `--squash`; why: keeps
  the separate red-test commits of each card on `main` (AGENTS.md "Work card by card"). — confirmed
- D3 [two-way] Dependency lock files (`uv.lock`) are not code-owned here — chose to note them for
  the pack template; alternatives: own `/uv.lock` now; why: specward keeps one required approval,
  so the gap only exists in no-review projects, which get their files from the pack. — confirmed
- D4 [two-way] CODEOWNERS header comment — chose one line naming DESIGN §4 and the purpose; alternatives: no comment, longer prose; why: the plan asked for one comment line naming §4. — confirmed
- D5 [two-way] AGENTS.md wording to fit ≤ 6 lines — chose to drop the CODEOWNERS and ruleset file names and say "the code owner"; alternatives: 8 lines with file names; why: the card caps the paragraph at 6 lines and DESIGN §4 names the files. — changed: AGENTS.md names the run's implementation PR (never a plan PR or a mini), as decided in Q2
- D6 [two-way] DESIGN §4 Private repos wording — chose "never approve, no direct merge, never push `main`"; alternatives: "never merge directly" as in the card text; why: the card's done grep for "never merge" must print nothing. — confirmed
- D7 [two-way] DESIGN §4 CODEOWNERS/Q1 text placement — chose to put it inside the existing Ruleset paragraph, and the §7 CODEOWNERS line right after the AGENTS.md line; alternatives: a separate paragraph or a later position; why: fewest new blocks, the card asked to extend the paragraph. — changed: CODEOWNERS in its own DESIGN §4 paragraph, "Q1" replaced by a pointer to ROADMAP, residual-risk bullet no longer claims CODEOWNERS holds in no-review repos
- D8 [two-way] ROADMAP §8 heading and HANDOFF step wording — chose heading "done" with the PR number left as a placeholder in words, and HANDOFF step 11 appended after step 10; alternatives: fill in a PR number; why: the PR number is unknown before the PR exists and a later edit would add a push. — changed: heading names #35; ROADMAP pack note says where Q1/Q3/D3 live
- D9 [two-way] Archive date — chose 2026-12-06 (today, the run date); alternatives: the plan date 2026-12-05; why: archive folders carry the archive day, as in earlier archives. — confirmed

answered by the human in the planning grill (2026-12-05):
- Q1 [one-way] Code owner review with 0 approvals is unverified — go ahead as planned; DESIGN §4
  marks "no review + CODEOWNERS" unverified; a live test is a precondition before the pack
  template offers "auto-merge without review" — yes.
- Q2 S-FLOW-03b covers only implementation PRs of a run (handoff block + decision review); plan
  PRs and minis keep the human's merge — yes.
- Q3 CODEOWNERS = the owner's list including `/openspec/specs/`, plus `/.pre-commit-config.yaml`;
  the archive conflict for no-review repos goes into the ROADMAP pack entry — yes.

open questions: none
Next human steps: commit `openspec/trace.lock` (accepted 2026-12-06), approve and merge.
D1–D3 confirmed 2026-12-06.
