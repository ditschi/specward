# specward developer commands. Agents run `just check` before every push.

set shell := ["bash", "-euo", "pipefail", "-c"]

default:
    @just --list

# Format code in place
fmt:
    uv run ruff format .
    uv run ruff check --fix .

# Format check and lint (no changes)
lint:
    uv run ruff format --check .
    uv run ruff check .

# Run the test suite and write a JUnit report to build/junit.xml
test *args:
    mkdir -p build
    uv run pytest --junitxml=build/junit.xml {{args}}

# Full gate: lint + tests + code health gate + `specward check --junit` on this repo's own specs
check: lint test health-gate
    uv run specward check --junit build/junit.xml

# Code health report under the strict v1 profile in .aihealth.toml (report only, never fails)
health:
    uv run aihealth scan . --config .aihealth.toml

# Absolute code health gate on the working tree (CI adds --trusted-ref origin/main)
health-gate:
    uv run python tools/health_gate.py

# Mutation testing of src/specward/ (report only: survivors never fail the run).
# Optional mutant-name globs limit the run, e.g. `just mutation "specward.trace*"`.
mutation *names:
    uv run mutmut run {{names}} | tr '\r' '\n' | tail -n 1
    uv run mutmut export-cicd-stats >/dev/null
    python3 -c "import json; s = json.load(open('mutants/mutmut-cicd-stats.json')); print(f\"mutation score: {s['killed']}/{s['total']} killed, {s['survived']} survived, {s['suspicious']} suspicious\")"
    uv run mutmut results

# Human only (needs an admin token): apply .github/rulesets/*.json and invite the agent account
ruleset repo="ditschi/specward" agent="ditschi-agent":
    for f in .github/rulesets/*.json; do \
      name=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['name'])" "$f"); \
      id=$(gh api "repos/{{repo}}/rulesets" --jq ".[] | select(.name == \"$name\") | .id"); \
      if [[ -n "$id" ]]; then gh api -X PUT "repos/{{repo}}/rulesets/$id" --input "$f" --jq '"updated " + .name'; \
      else gh api -X POST "repos/{{repo}}/rulesets" --input "$f" --jq '"created " + .name'; fi; \
    done
    gh api -X PUT "repos/{{repo}}/collaborators/{{agent}}" -f permission=push --silent
    @echo "invited {{agent}} (write) to {{repo}}"
