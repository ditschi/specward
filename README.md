# specward

A small, versioned Python CLI that keeps AI coding agents inside a spec-driven workflow.

> A rule only counts once a machine checks it.

Agents work inside a project skeleton guarded by deterministic gates. Specs are written from
concrete examples, every scenario gets a stable ID and exactly one verification method, and the
gate `specward check` is only green when every accepted scenario is unchanged since acceptance and has
a passing test in *this* run. Merging to `main` stays a human action.

**Status:** early bootstrap (v0.1.0). The first feature, the static `specward check` and
`specward accept`, is specified in
[`openspec/specs/spec-trace/spec.md`](openspec/specs/spec-trace/spec.md);
see [`openspec/ROADMAP.md`](openspec/ROADMAP.md) for what follows.

## Design

- [`docs/design/DESIGN.md`](docs/design/DESIGN.md) — target design (after the KISS review).
- [`docs/cli.md`](docs/cli.md) — CLI reference.
- [`docs/setup.md`](docs/setup.md) — machine setup for agent sessions (separate machine account).
- [`docs/design/kiss-review.md`](docs/design/kiss-review.md) — review record and decisions.
- [`docs/design/archive/`](docs/design/archive/) — earlier design FINAL v6 (German), background only.

## Development

Requires [uv](https://docs.astral.sh/uv/) and [just](https://just.systems/)
(`mise install` pins both, plus Python).

```bash
uv sync
just check      # lint + tests, JUnit report in build/junit.xml
uv run specward --version
```

Install the CLI globally from a tag (no PyPI release):

```bash
uv tool install git+https://github.com/ditschi/specward@v0.1.0
```

## License

[MIT](LICENSE)
