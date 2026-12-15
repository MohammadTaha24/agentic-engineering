# Agentic Engineering v2.1

A subscription-aware engineering skill for Claude Code, Codex and Google Antigravity that decides when to work directly, when to delegate, and what evidence a change needs.

## How concurrency adapts

A backend project can have several independent streams. Suppose permissions and notifications need a common contract, while reporting uses existing data. The main agent can settle the contract while a helper starts reporting. Once the contract is accepted, permissions and notifications can start together. The first finished endpoint can enter verification while the other is still in progress. When two changes share one transaction, keep that write with one owner.

- **Direct** for one coupled task. **Hybrid** for main plus concurrent helpers. **Parallel** when the main directs separate workers. **Hierarchical** for justified expanded work only.
- [Planning](skills/agentic-engineering/references/planning.md) ranks remaining dependencies and exposes shared resources. [Coordination](skills/agentic-engineering/references/coordination.md) describes the admission test for extra writers, read-only retrieval scouts, slot accounting, context and reassignment.
- The optional [scheduler](skills/agentic-engineering/scripts/scheduler.py) recommends eligible reservations after each event. Native host tools launch agents. The skill cannot override a host restriction or guarantee parallel execution.

## Download without cloning

Get [install.py](https://github.com/MohammadTaha24/agentic-engineering/releases/latest/download/install.py) and [SHA256SUMS](https://github.com/MohammadTaha24/agentic-engineering/releases/latest/download/SHA256SUMS) from the same GitHub release. Review the script and compare `shasum -a 256 install.py` to its published checksum. Use Python 3.9+ and Git. Preview first, then add `--apply` to write files.

```sh
python3 install.py --host codex --personal --download
python3 install.py --host codex --personal --download --apply
```

Choose `--host claude` or `--host gemini` as appropriate. Replace `--personal` with `--project /path/to/project` for a single repository. Add `--version 2.1.0` to either `--download` or `--update` to select a stable tag. Use `--update` for an existing managed installation. The standalone installer itself is updated by downloading the new script. The release ZIP contains the skill, installer, manifest and license for offline local installation.

## Install in one project

Use Python 3.9+ with the standard library. Clone the repository, then preview the installation for your host. Replace the example path with an existing project directory.

```sh
git clone https://github.com/MohammadTaha24/agentic-engineering.git
cd agentic-engineering
python3 install.py --host codex --project /path/to/project
python3 install.py --host claude --project /path/to/project
python3 install.py --host gemini --project /path/to/project
```

Append `--apply` to the command you want. The installer copies [the skill](skills/agentic-engineering/SKILL.md) into the project's `.agents/skills` or `.claude/skills`. The installer verifies the source hashes and refuses to replace modified files. Use a trusted checkout. The bundled hash list detects drift but cannot authenticate the checkout.

For all your projects, replace `--project /path/to/project` with `--personal` to target your home directory. Choose one scope per host to avoid shadowing.

Codex and Antigravity register against one shared copy. See [shared installation and v1 upgrades](docs/install-v2.md). Upgrading the shared files affects both consumers. Removing one registration keeps files while another remains, so both hosts may still discover them.

### Update from GitHub

Keep a trusted copy of this [installer](install.py). With Python 3.9+ and Git, you can update a managed installation from any directory without keeping a clone. V1 users need the v2 installer for this command. Replace `codex` with `claude` or `gemini`, or use `--project /path/to/project` for project installs.

```sh
python3 install.py --host codex --personal --update
python3 install.py --host codex --personal --update --apply
```

The first command checks the latest stable GitHub tag and previews the update, including a `+`/`~`/`-` file summary and the CHANGELOG entries between your version and the target. To only compare versions, run `python3 install.py --host codex --personal --check`. It writes nothing and exits 0 when current, 10 when an update is available and 1 on error. The second checks again and installs it. Restart the host session afterward. To restore the previous managed copy, run `python3 install.py --host codex --personal --rollback --apply`.

Updates run only on request. The installer fetches a temporary Git snapshot, checks the tag, version and file hashes, and installs only the skill. It refuses local edits, prereleases, downgrades and changed same-version packages. The receipt records each release tag's commit, and a later update refuses a tag that moved to a different commit. Add `--allowed-signers PATH` (an SSH `allowed_signers` file) to `--download` or `--update` to require a signed annotated tag. This trusts the upstream repository and tag maintainers. The release manifest detects mismatched files, not a compromised publisher. For an exact version, use the local `--upgrade` command from a reviewed release checkout.

### Manage an installation

Preview each operation first. Append `--apply` to perform it. Replace the host and project as needed.

```sh
python3 install.py --host codex --project /path/to/project --upgrade
python3 install.py --host codex --project /path/to/project --rollback
python3 install.py --host codex --project /path/to/project --uninstall
```

An upgrade requires an unchanged managed installation. For a legacy copy, install the identical release first to register it or preserve it separately. The hidden `.agentic-engineering.json` receipt inside the host directory holds hashes, installer-owned limit keys and one previous skill backup. The final uninstall removes the managed skill and its owned limits, leaving the receipt for rollback. Rollback restores the previous skill and its limits. Keep this receipt and settings backups private, outside version control. Use one installer at a time and review local changes manually if a safety check fails.

Claude users can opt in to matching host limits with `--limits-profile lean`, `--limits-profile standard` or `--limits-profile expanded` on install or update. The profiles request 2, 10 or 25 total helpers and depths 1, 2 or 3 respectively. Tier budgets remain skill policy. A tighter host restriction always wins. Updating the skill alone does not raise existing settings.

For compatibility with earlier Claude Code setups add `--limits` to preview a scope-wide depth limit of 3 and concurrent subagent limit of 7. This option requires Claude Code 2.1.219+ and plain JSON. It preserves unrelated settings and refuses conflicting limits. With `--apply`, existing settings are backed up beside the file. Keep `.claude/settings.json.*.bak` private and out of version control. To undo, compare with the backup and remove only settings added by the installer. Confirm effective limits in a fresh session. These ceilings apply to supported host behavior and do not guarantee a global process cap.

## Try it

In a new project session, invoke `$agentic-engineering` in Codex or `/agentic-engineering` in Claude Code, or request Agentic Engineering by name in Antigravity, followed by a request like this one.

> Use standard mode. Trace the permission, notification and reporting paths. Investigate independent paths concurrently. Show me shared dependencies and acceptance checks before editing.

| Profile | Engineering | Lightweight | Total helpers | Depth below main |
| --- | ---: | ---: | ---: | ---: |
| Lean | 1 | 2 | 2 | 1 |
| Standard | 3 | 7 | 10 | 2 |
| Expanded | 5 | 20 | 25 | 3 |

Standard is the default. Expanded requires explicit opt-in and available headroom. Sonnet, Terra and Neon use engineering slots. Haiku, Luna and Hydrogen use lightweight slots. Standard can run three builders and seven lightweight helpers together when host limits permit. Unused lightweight slots cannot admit a fourth builder. See [scheduling and promotion](skills/agentic-engineering/references/recovery.md) for weights, waiting priority and handoffs.

The $20-class default is a policy assumption. The skill cannot see your bill, guarantee savings, or unlock models. Tell it your profile in the request. It never initiates paid fallback. Opus directs work and evaluates results. Sonnet and known Codex sessions can execute directly. Gemini 4 Neon plans and implements. Hydrogen handles bounded discovery and mechanical work. Unknown sessions stay read-only. Helper limits exclude main.

This is a set of instructions interpreted by the host. It does not enforce permissions, run a background scheduler, create permanent agents or install hooks. Use host permissions for hard restrictions. Status, stop, redirect and resume use the host's available controls and [checkpoint instructions](skills/agentic-engineering/references/recovery.md).

## Optional tools

- [Gemini model discovery and optional bridge](integrations/gemini/README.md) require no API key in the skill. The bridge is off by default. No automatic cross-provider dispatch.
- Run `python3 -B skills/agentic-engineering/scripts/compatibility.py` for offline registry validation. Add `--models` to compare the local Antigravity listing. Unknown models require review.
- [Migrate checkpoints](skills/agentic-engineering/references/recovery.md) to a new private file before using dynamic scheduling.

- [Claude advisory and identity hooks](integrations/claude/README.md) can be enabled separately. Both are off by default.
- [Codex discovery metadata](integrations/codex/README.md) ships with the skill.
- [Checkpoint examples](skills/agentic-engineering/references/recovery.md) cover private state, evidence and recovery. A validator checks declared state. The host owns dispatch and cancellation.
- [Paired trials](benchmarks/README.md) measure local outcomes. No usage is collected automatically.

## Validation

Run `python3 -B -m unittest -v` for offline scheduling, recovery, provider, installer and packaging checks. Use [the scenarios](EVALUATION.md) to evaluate actual routing in your host. No benchmark savings are claimed.

## Design influences

These are original instructions and installer code. No upstream package is required.

- [Maestro](https://github.com/SpoiledMilkLabs/maestro) inspired lightweight scouting and explicit limits on model switching.
- [Claude Model Orchestrator](https://github.com/hberdon/claude-model-orchestrator) informed the separation of planning, implementation and mechanical work.
- [Selective Multi-Model Routing](https://github.com/masskrdjn/claudeskills) informed independent role and effort choices, retry limits and safe installation.
- [Superpowers](https://github.com/obra/superpowers) informed selective design, debugging and verification procedures.

Host references: [Claude subagents](https://code.claude.com/docs/en/sub-agents), [Claude environment variables](https://code.claude.com/docs/en/env-vars), [Codex skills](https://developers.openai.com/codex/skills/).

## Source and contributions

See the [capability inventory](docs/capabilities.md), [third-party notices](THIRD_PARTY_NOTICES.md) and [contribution guide](CONTRIBUTING.md). Original work uses the [MIT license](LICENSE). The pinned source archives stay outside the installed skill.
