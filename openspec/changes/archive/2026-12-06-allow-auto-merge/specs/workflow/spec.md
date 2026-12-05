# Delta: workflow (allow-auto-merge)

Terms as in `openspec/specs/workflow/spec.md`.

## MODIFIED Requirements

### Requirement: R-FLOW-03 Decision review of logged decisions
WHEN an unattended run is done or has stopped, the agent SHALL walk the human through every
decision entry in the handoff block before the run's PR is approved or set to auto-merge. The
agent SHALL set the run's PR to auto-merge only when every condition of S-FLOW-03b holds; the
repository's ruleset then decides when GitHub merges it.

#### Scenario: [S-FLOW-03a] Each decision is explained, then confirmed or changed
- **GIVEN** a handoff block with decision entries
- **WHEN** the human starts the decision review
- **THEN** the agent grills the human on one entry at a time, explaining question, choice and alternatives
- **AND** appends ` — confirmed` or ` — changed: <what>` to each entry
- **AND** every change becomes a fix on the branch before the PR is approved or set to auto-merge, or, when the fix needs new accepted spec text, a follow-up recorded in `openspec/ROADMAP.md` that the entry names
- **VERIFY**: manual

#### Scenario: [S-FLOW-03b] Auto-merge only when nothing is left for the human
- **GIVEN** the open implementation PR of an unattended run and the conditions below
- **WHEN** the agent would set the PR to auto-merge (`gh pr merge <n> --auto`)
- **THEN** it runs the command only if every condition holds, and otherwise leaves the merge to the human and says which condition failed
- **AND** after setting auto-merge it pushes nothing more to the branch; a push it still needs comes after `gh pr merge <n> --disable-auto`, and auto-merge is set again only if every condition holds for the new head
- **AND** it never approves a PR and never merges one directly

| Condition | Where the agent reads it |
|---|---|
| every decision entry ends with ` — confirmed` or ` — changed: <what>` | handoff block |
| the line `open questions:` reads `none` | handoff block |
| `- existing test files with deleted lines: none` | `specward check --base origin/main --summary FILE`, run after `git fetch` on the pushed head of the PR branch |
| `- manual scenarios to tick: none` | the same summary |

- **VERIFY**: manual
