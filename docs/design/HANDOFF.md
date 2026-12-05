# Handoff after the KISS review

Written 2026-12-01 at the end of the KISS review session (branch `agent/kiss-review`).
Conversation in German, repo in English. Read first: `AGENTS.md`, `docs/design/DESIGN.md`,
`docs/design/kiss-review.md`, `openspec/ROADMAP.md`.

## State

- **Decided** (record in `kiss-review.md` §4): DESIGN.md replaces FINAL v6 (archived); CLI is
  `specward check [--base REF] [--junit FILE] [--summary FILE]` + `specward accept <change-id>`;
  unsigned `trace.lock`; two-step acceptance (plan PR, implementation PR that must not touch the
  lock); VERIFY `test|manual`; no `art:`; red tests per card; AST "has assertion" check; mutmut for
  the specward; push protection + gitleaks; machine account `ditschi-agent` + stricter `main` ruleset.
- **Not done here** (planning only): no code, no spec delta, no GitHub settings changed.
- `agent/kiss-review` is for the human to merge to `main` (no PR opened, as instructed).
- Later sessions update the steps below; this file is the cross-session pointer.
- A separate session builds the `kiss` skill in `/home/family/documents/DIY/sbx/agent-skills`
  (local repo, no GitHub remote yet).

## Next steps, in order

1. ✅ `agent/kiss-review` merged (#2, #4).
2. ✅ **ROADMAP §0 done (2026-12-02)** — #3 merged, rulesets applied with `just ruleset`, agent
   identity live (`ditschi-agent`, write). Step-7 probe as `ditschi-agent`, all blocked:
   `gh pr merge` / REST merge (last-push approval + `check`), self-approval, `--admin`, push to
   `main`, tag push, release with a new tag. A `gh` call without `GH_TOKEN` finds no login
   (`GH_CONFIG_DIR`). Note for the human: run admin commands (`just ruleset`) in a normal
   terminal, never via `!` in Claude, and with `env -u GH_TOKEN -u GITHUB_TOKEN` (a dotfiles
   `GITHUB_TOKEN` fine-grained PAT overrides the keyring login).
3. ✅ **1a `add-spec-trace-core` merged (#7, 2026-12-02)** — reworked per `kiss-review.md` §5,
   accepted by the human, archived to `openspec/specs/spec-trace/spec.md`; 95 tests, 544 lines in
   `src/specward/`. CLI and package renamed `harness` → `specward` (collided with the Harness Inc.
   CLI); repo is `ditschi/specward`. Details: the archived change's `tasks.md` handoff.
4. ✅ **`add-plan-readiness` merged (#9, #10, #14, 2026-12-02)** — process change, no CLI code:
   capability `workflow` (`openspec/specs/workflow/spec.md`), DESIGN §5 "Unattended runs", skill
   `plan-readiness` (ditschi/agent-skills#1). Morning review: D7–D11 confirmed.
5. ✅ Mutation testing (ROADMAP 3) merged (#11): `just mutation`, report-only CI job.
6. ✅ **1b `add-junit-matching` merged (#12, #13, #15, 2026-12-02)** — implemented unattended and
   archived; decision review of D6–D23 done (D19 → 1c).
7. ✅ **`rename-decision-review`** (process change, no CLI code): plan accepted and merged (#16);
   "morning review" → "decision review" in R-FLOW-03 (S-FLOW-03a allows a roadmap follow-up when
   a fix needs accepted spec text), DESIGN, AGENTS.md, ROADMAP; skill ditschi/agent-skills#5;
   implemented and archived on `agent/rename-decision-review` (#17); decision review: D3–D6
   confirmed; agent-skills#5 and #17 merged.
8. ✅ **1c `add-pr-rules`**: plan accepted and merged (#18); plan PR rule (R-TRACE-13), skipped
   delta tests fail (R-TRACE-14), `--summary` (R-TRACE-15, new module `summary.py`), S-TRACE-12b;
   CI runs `--base origin/main --junit … --summary …` with full history on every event;
   implemented and archived on `agent/add-pr-rules` (#20); decision review: D7–D11 confirmed;
   merged (#20); CI runs once per PR push since #21.
9. Pilot planned (#19); after 1c: tag `v0.2.0` and `--summary` from the start (ROADMAP 4).
10. Code health (ROADMAP 5): plan merged (#23, #24); 5a (aihealth dev dep, `.aihealth.toml`,
    `just health`, AGENTS block) merged (#25). 5b (all modules to zero findings) in one PR on
    `agent/code-health-5b`, merged (#30). 5c (absolute gate `tools/health_gate.py`, `just
    health-gate` in `just check`, pre-push hook, CI with `--trusted-ref origin/main`) on
    `agent/code-health-5c`. Upstream fixes for epatel/ai-health#11/#12: epatel/ai-health#13; bump
    the aihealth pin after its release, then drop the lock files from `.aihealth-allow`.
11. **`allow-auto-merge`** (process change, no CLI code): plan merged (#34), implemented and
    archived on `agent/allow-auto-merge`, waiting for the human's merge. After the merge the human
    runs `just ruleset` (adds `require_code_owner_review`) in a normal terminal.

## Open points (not blocking)

- Verified against GitHub docs (2026-12-01) and by the step-7 probe: write access can merge;
  last-push approval needs an approver other than the last pusher; admin bypass in PR mode merges
  without approval (and skips `check`); tag "restrict creations" blocks write collaborators, also
  for releases. Residual risk: the agent account can approve human-authored PRs (DESIGN §4).
- 1a module rename `trace.py` → `check.py`: decided against (see the archived change's `tasks.md` handoff).
