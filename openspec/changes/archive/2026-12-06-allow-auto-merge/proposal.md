# Change: allow-auto-merge

## Why

Today only the human merges to `main` (DESIGN §4, AGENTS.md "Agents never merge"). After the
decision review the human has nothing left to decide, yet must still click merge. Projects may
also want "no review": the agent's PR merges on a green `check`. Owner decisions of 2026-12-05
(ROADMAP 8): auto-merge is allowed per repo and the GitHub ruleset decides what it does; the
protected paths always need a human via CODEOWNERS; the agent does not enable auto-merge while the
summary lists existing test files with deleted lines or manual scenarios; specward itself keeps
one required approval.

## What changes

Capability `workflow` (process only, no code in `src/specward/`):

- MODIFIED `R-FLOW-03`: the decision review happens before the PR is approved *or set to
  auto-merge*; S-FLOW-03a keeps its ID (wording only), ADDED S-FLOW-03b lists the conditions under
  which the agent may run `gh pr merge <n> --auto` (never approve, never merge directly).
- `.github/CODEOWNERS`: the protected paths are owned by `@ditschi`; `.github/rulesets/main.json`:
  `require_code_owner_review: true`, count stays 1 with last-push approval (specward keeps review).
- Docs: AGENTS.md (Git rules), DESIGN §4 (trust anchor = ruleset + CODEOWNERS), §5, §7,
  `docs/cli.md` (merge line), HANDOFF.

## Scope boundaries

Not in this change: the pack template with the Copier question "review required / auto-merge
without review" (ROADMAP Language packs); `summary.py` `PROTECTED` stays as it is (the health-gate
files there are DESIGN §9 with their own trigger; CODEOWNERS covers them now); locked-test hashes
(DESIGN §9; trigger: the S-FLOW-03b summary rule was ignored). Repo setting `allow_auto_merge` is
already on (checked 2026-12-05).

Budget: 0 lines in `src/specward/`; about 100–120 changed doc, config and spec lines.
