# Machine setup

How to set up a machine so Claude Code sessions act as a separate GitHub machine account instead
of your own. Placeholders: `<agent>` is the machine account's login, `<key>` the file name of its
SSH key, `<home>` your home directory. This repo uses `ditschi-agent`. Background: ROADMAP
"0. Close the merge path", DESIGN §3.

## 1. Machine account (once, on GitHub)
- Create `<agent>` with 2FA, a classic token (scope `repo`, plus `workflow` if agents may change
  `.github/workflows/`) and an SSH key.
- Invite it as a write collaborator per repo. GitHub then decides: no collaborator, no push (403).

## 2. Per machine
- SSH key at `~/.ssh/<key>` (mode 600). Create an empty `~/.config/gh-agent/`: `gh` finds no
  login there, so it only ever uses `GH_TOKEN`.
- Skills `kiss` and `plan-readiness`: see AGENTS.md "Workflow".
- Per clone: `mise install`, `uv sync`, `uv run pre-commit install`.

## 3. `~/.claude/settings.json`
Merge these keys into your user settings. Never commit the token.

```json
{
  "env": {
    "GH_TOKEN": "<classic token of <agent>>",
    "GH_CONFIG_DIR": "<home>/.config/gh-agent",
    "GIT_SSH_COMMAND": "ssh -o ControlPath=none -i ~/.ssh/<key> -o IdentitiesOnly=yes",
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
- `GH_TOKEN` + `GH_CONFIG_DIR`: `gh` acts as `<agent>` and cannot fall back to your own login.
- `GIT_SSH_COMMAND` + `SSH_AUTH_SOCK=/dev/null` (also re-exported by the hook): SSH pushes use only
  the agent key, never your SSH agent.
- `GIT_CONFIG_*`: HTTPS pushes use `GH_TOKEN` and nothing else. The empty first helper clears any
  helper from the system or user git config. If `GH_TOKEN` is unset or empty, the push fails;
  `GIT_TERMINAL_PROMPT=0` makes it fail at once instead of asking for a password.
- `permissions.deny`: Claude cannot read or use your `gh` login or keyring.

## 4. Check
In a new Claude session:

```bash
gh api user --jq .login                     # must print <agent>
GH_TOKEN= git push --dry-run                # over HTTPS: must fail
```

A test push to a repo where `<agent>` is not a collaborator must fail with 403.

## Admin commands
Run them only in a real terminal (never via `!` in Claude), with
`env -u GH_TOKEN -u GITHUB_TOKEN`, so `gh` uses your own login.
