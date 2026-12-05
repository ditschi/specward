# Capability: workflow

How a change gets from planning to an unattended run and back to the human (DESIGN §5).
Terms used below: *planning agent* = the agent in the planning session; *executor* = the agent in
an unattended implementation session; *handoff block* = the `<!-- specward:handoff -->` block at
the end of the change's `tasks.md`.

### Requirement: R-FLOW-01 Readiness probe before the plan PR
WHEN a planning session has drafted a change (delta spec and `tasks.md`), the planning agent SHALL
run a readiness probe in one subagent and SHALL resolve every finding before the plan PR is opened.
The probe returns findings only; the test sketches it writes are discarded.

#### Scenario: [S-FLOW-01a] Probe works every scenario and example through
- **GIVEN** a drafted change with scenarios and example tables
- **WHEN** the planning agent runs the readiness probe
- **THEN** the subagent sketches one test per scenario and computes every example row, running code where the row involves arithmetic or counting
- **AND** it reports each scenario it could not sketch a test for, and each row whose expected value does not follow from the GIVEN/WHEN, as a finding
- **AND** no sketch is committed
- **VERIFY**: manual

#### Scenario: [S-FLOW-01b] Probe checks dependencies, card order and budget
- **GIVEN** a drafted `tasks.md` with cards, done commands and a line estimate
- **WHEN** the probe runs
- **THEN** it reports as a finding each item below

| Finding | Example |
|---|---|
| a new dependency fails DESIGN §2 rule 1 on the day of the probe (checked online) | latest release older than 12 months |
| a card's done command can only pass after a later card | done `pytest -k 04a` needs the CLI wiring of a later card |
| the cards clearly exceed the line estimate | five new modules against an estimate of 100 lines |

- **VERIFY**: manual

#### Scenario: [S-FLOW-01c] Findings are resolved before the plan PR
- **GIVEN** the probe reported findings
- **WHEN** the planning agent opens the plan PR
- **THEN** each finding was either grilled with the human and fixed in the change, or logged in the handoff block as a two-way decision entry
- **VERIFY**: manual

### Requirement: R-FLOW-02 Unattended decisions by reversibility
WHEN the executor meets a question the plan does not answer, it SHALL treat the question as one-way
if it falls into the default list (S-FLOW-02b) or the plan names it as one-way, and as two-way
otherwise. The executor MAY ask one counterweight subagent; if it disagrees, the question is
one-way. A decision entry in the handoff block has the form
`- D<n> [two-way] <question> — chose <choice>; alternatives: <…>; why: <…>`.

#### Scenario: [S-FLOW-02a] Two-way question: continue and log
- **GIVEN** an unattended run and a question outside the one-way list, e.g. the wording of an error message
- **WHEN** the executor meets it
- **THEN** it continues on its best guess
- **AND** appends a decision entry with question, choice, alternatives and reasons to the handoff block
- **VERIFY**: manual

#### Scenario: [S-FLOW-02b] One-way question: stop early
- **GIVEN** an unattended run and a question in one of the categories below
- **WHEN** the executor meets it
- **THEN** it finishes and commits the cards that do not depend on the question
- **AND** writes the question and prepared options into the handoff block, pushes, and stops without opening a PR

| One-way category |
|---|
| on-disk format (e.g. `trace.lock`, the spec format) |
| public CLI interface |
| security core (DESIGN §2 rule 4) |
| accepted spec text, including a test that contradicts it |
| new runtime dependency |
| architecture across module boundaries |
| a choice that several later cards build on |
| the counterweight subagent disagrees with the best guess |

- **VERIFY**: manual

#### Scenario: [S-FLOW-02c] A stuck done-check stops the run
- **GIVEN** an unattended run and a card whose done command fails
- **WHEN** the third attempt to make it pass fails
- **THEN** the executor stops as in S-FLOW-02b and puts the failing output (≤ 40 lines) into the handoff block
- **VERIFY**: manual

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
