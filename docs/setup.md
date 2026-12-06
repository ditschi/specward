# Machine setup

How to set up a new machine so Claude Code sessions work on specward as the machine account
`ditschi-agent`. Background: ROADMAP "0. Close the merge path", DESIGN §3.

## 1. Agent account (once, on GitHub)
- `ditschi-agent` with 2FA, a classic token (scope `repo`, plus `workflow` if agents may change
  `.github/workflows/`) and an SSH key.
- Invite it as a write collaborator per repo. GitHub then decides: no collaborator, no push (403).

## 2. Per machine
- SSH key at `~/.ssh/ditschi-agent` (mode 600). `~/.config/gh-agent/` stays empty: `gh` finds no
  login there, so it only ever uses `GH_TOKEN`.
- Skills `kiss` and `plan-readiness`: see AGENTS.md "Workflow".
- Per clone: `mise install`, `uv sync`, `uv run pre-commit install`.

## 3. `~/.claude/settings.json`
Merge these keys into the user settings. Never commit the token.

```json
{
  "env": {
    "GH_TOKEN": "<classic token of ditschi-agent>",
    "GH_CONFIG_DIR": "/home/<user>/.config/gh-agent",
    "GIT_SSH_COMMAND": "ssh -o ControlPath=none -i ~/.ssh/ditschi-agent -o IdentitiesOnly=yes",
    "SSH_AUTH_SOCK": "/dev/null",
    "GIT_TERMINAL_PROMPT": "0",
    "GIT_CONFIG_COUNT": "2",
    "GIT_CONFIG_KEY_0": "credential.https://github.com.helper",
    "GIT_CONFIG_VALUE_0": "",
    "GIT_CONFIG_KEY_1": "credential.https://github.com.helper",
    "GIT_CONFIG_VALUE_1": "!f() { test \"$1\" = get || return 0; echo username=x-access-token; echo \"password=$GH_TOKEN\"; }; f"
  },
  "permissions": {
    "deny": ["Bash(gh auth:*)", "Bash(secret-tool:*)", "Read(~/.config/gh/**)"]
  },
  "hooks": {
    "SessionStart": [
      {"hooks": [{"type": "command",
                  "command": "echo 'export SSH_AUTH_SOCK=/dev/null' >> \"$CLAUDE_ENV_FILE\""}]}
    ]
  }
}
```

What each part does:
- `GH_TOKEN` + `GH_CONFIG_DIR`: `gh` acts as the agent and cannot fall back to the human's login.
- `GIT_SSH_COMMAND` + `SSH_AUTH_SOCK=/dev/null` (also re-exported by the hook): SSH pushes use only
  the agent key, never the human's SSH agent.
- `GIT_CONFIG_*`: HTTPS pushes use `GH_TOKEN` and nothing else. The empty first helper clears any
  helper from the system or user git config. If `GH_TOKEN` is unset or empty, the push fails;
  `GIT_TERMINAL_PROMPT=0` makes it fail at once instead of asking for a password.
- `permissions.deny`: Claude cannot read or use the human's `gh` login or keyring.

## 4. Check
In a new Claude session:

```bash
gh api user --jq .login                     # must print ditschi-agent
GH_TOKEN= git push --dry-run                # over HTTPS: must fail
```

A test push to a repo where `ditschi-agent` is not a collaborator must fail with 403.

## Admin commands
Run them only in a real terminal (never via `!` in Claude), with
`env -u GH_TOKEN -u GITHUB_TOKEN`, so `gh` uses the human's own login.
