# Project context: specward

## Purpose
`specward` is a small versioned Python CLI that enforces a spec-driven workflow for AI coding
agents: scenario IDs, one verification method per scenario, drift detection against an unsigned
`trace.lock`, JUnit proof matching and a PR summary. Merging to `main` stays human (GitHub ruleset).
Design: `docs/design/DESIGN.md`.

## Tech stack
Not part of any spec; decisions live in DESIGN §2 (DESIGN §5 "Specs name contracts").
- Python ≥ 3.12, uv (`uv_build`), `src/specward/`, `argparse`
- pytest (JUnit via `--junitxml`), hypothesis, ruff
- just, mise; GitHub Actions

## Spec conventions (overlay on the OpenSpec format, DESIGN §6)
- Capability specs live in `openspec/specs/<capability>/spec.md`; active changes in
  `openspec/changes/<change-id>/` with `proposal.md`, `tasks.md` and delta specs under
  `specs/<capability>/spec.md` (`## ADDED|MODIFIED|REMOVED Requirements`).
- Change IDs: kebab-case verbs, `^[a-z0-9][a-z0-9-]*$` (e.g. `add-spec-trace-core`).
- Requirement heading: `### Requirement: R-<AREA>-<NN> <title>`, with an EARS sentence
  ("WHEN/WHILE … the system SHALL …").
- Scenario heading: `#### Scenario: [S-<AREA>-<NN><x>] <title>`; the scenario ID extends its
  requirement ID with one lowercase letter. IDs are never reused.
- Scenario body: `- **GIVEN** / **WHEN** / **THEN**` bullets, optional example table, and exactly
  one `- **VERIFY**: <method>` line, method ∈ `test`, `manual` (change 1a still uses the old
  seven values until it is adapted, see `docs/design/kiss-review.md` §5).
- Open questions are written as `> OPEN: …` and fail `specward check --base`.
- Tests reference scenarios by ID in the test name: `test_S_TRACE_01a_…`.

## Areas
| Area | Capability |
|---|---|
| `TRACE` | `spec-trace` — parser, `trace.lock`, `specward check`, `specward accept` |
