# Agentic Engineering

A portable skill for Claude Code and Codex that decides when to work directly, when to delegate, and what evidence a change needs.

Suppose a request asks for a retry bug fix and a repository setup. The main agent can investigate the bug while a helper creates the approved repository. If the create request times out, the helper checks whether it succeeded before trying again. The bug fix needs its own regression test. A successful setup says nothing about the fix.

## Install in one project

Use Python 3.9+ with the standard library. Clone the repository, then preview the installation for your host. Replace the example path with an existing project directory.

```sh
git clone https://github.com/MohammadTaha24/agentic-engineering.git
cd agentic-engineering
python3 install.py --host codex --project /path/to/project
python3 install.py --host claude --project /path/to/project
```

Append `--apply` to the command you want. The installer copies [the skill](skills/agentic-engineering/SKILL.md) into the project's `.agents/skills` or `.claude/skills`. It refuses to overwrite a different copy. For upgrades, compare and move aside the old directory first. To uninstall, remove only the installed `agentic-engineering` directory.

Optional Claude Code setting: add `--limits` to preview a project-wide depth limit of 3 and concurrent subagent limit of 7. This option requires Claude Code 2.1.219+ and plain JSON. It preserves unrelated settings and refuses conflicting limits. With `--apply`, existing settings are backed up beside the file. Keep `.claude/settings.json.*.bak` private and out of version control. To undo, compare with the backup and remove only settings added by the installer. Confirm effective limits in a fresh session. These ceilings apply to supported host behavior and do not guarantee a global process cap.

## Try it

In a new project session, invoke `$agentic-engineering` in Codex or `/agentic-engineering` in Claude Code, followed by a request like this one.

> Use standard mode. Find why an empty filter returns no rows. Reproduce it, fix it and check that an explicit filter still works. Delegate routine lookup if useful.

| Subscription context | Profile | Default behavior |
| --- | --- | --- |
| Free or low remaining usage | lean | Direct work where permitted, one helper if required |
| Claude Pro, ChatGPT Plus or unknown plan | standard | Direct work or one helper, up to three independent tasks |
| More headroom and explicit opt-in | expanded | Same starting point, up to seven justified helpers |

The $20-class default is a policy assumption. The skill cannot see your bill, guarantee savings, or unlock models. Tell it your profile in the request. It never initiates paid fallback. Opus directs work and evaluates results. Sonnet and known Codex sessions can execute directly. Unknown sessions stay read-only.

This is a set of instructions interpreted by the host. It does not enforce permissions, run a background scheduler, create permanent agents or install hooks. Use host permissions for hard restrictions. Status, stop, redirect and resume use the host's available controls and [checkpoint instructions](skills/agentic-engineering/references/coordination.md).

## Validation

Run `python3 -B -m unittest -v` for installer and packaging checks. Use [the scenarios](EVALUATION.md) to evaluate actual routing in your host. No benchmark savings are claimed.

## Design influences

These are original instructions and installer code. No upstream package is required.

- [Maestro](https://github.com/SpoiledMilkLabs/maestro) inspired lightweight scouting and explicit limits on model switching.
- [Claude Model Orchestrator](https://github.com/hberdon/claude-model-orchestrator) informed the separation of planning, implementation and mechanical work.
- [Selective Multi-Model Routing](https://github.com/masskrdjn/claudeskills) informed independent role and effort choices, retry limits and safe installation.
- [Superpowers](https://github.com/obra/superpowers) informed selective design, debugging and verification procedures.

Host references: [Claude subagents](https://code.claude.com/docs/en/sub-agents), [Claude environment variables](https://code.claude.com/docs/en/env-vars), [Codex skills](https://developers.openai.com/codex/skills/).
