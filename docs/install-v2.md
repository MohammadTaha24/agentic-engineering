# Gemini and shared skill installation

Claude Code uses `.claude/skills/agentic-engineering`. Codex and Google Antigravity use the shared `.agents/skills/agentic-engineering` location. The receipt records which hosts consume that shared copy. Installing through either host registers it without creating a duplicate. Uninstall removes only that host's registration and keeps the files while another registered host remains.

Preview, install, update, restore, or remove a personal Gemini skill with:

```sh
python3 install.py --host gemini --personal
python3 install.py --host gemini --personal --apply
python3 install.py --host gemini --personal --upgrade --apply
python3 install.py --host gemini --personal --rollback --apply
python3 install.py --host gemini --personal --uninstall --apply
```

For a fresh install from GitHub's latest stable release, use `--download`. Add `--version X.Y.Z` to pin a stable release. For an existing installation, `--update` checks stable releases and `--version` pins the target. Both operations preview by default and need `--apply` to change files. `--check` is read-only: it lists remote stable tags without fetching, prints `Installed vX, latest vY` and exits 0 (current), 10 (update available) or 1 (error or not installed). An update preview lists changed files (`+` added, `~` changed, `-` removed, first 50) and the CHANGELOG entries after the installed version up to the target. The receipt stores the release `version` and tag `commit` plus a `seen` map of tag commits. An update refuses a tag whose commit differs from a recorded one. Local `--upgrade`, `--rollback` and uninstall drop `release` and keep `seen`. `--allowed-signers PATH` on `--download` or `--update` runs `git verify-tag` with that SSH allowed-signers file and rejects unsigned, lightweight or untrusted tags.

```sh
python3 install.py --host gemini --personal --download
python3 install.py --host gemini --personal --download --version 2.1.0 --apply
python3 install.py --host gemini --personal --update --version 2.1.0 --apply
```

Use `--project PATH` instead of `--personal` for a project installation. The first operation migrates a v1 receipt by adding a consumer list. Existing `.agents` receipts are treated as Codex-owned, while `.claude` receipts are treated as Claude-owned. A Gemini install registers Gemini alongside Codex. Upgrades change the shared files for every registered consumer and print a warning. The previous package is kept for rollback. Uninstall removes the shared files only when no consumers remain. The receipt and previous package backup remain after uninstall so rollback is available.

Existing unmanaged matching copies can be registered by installing the identical package. A differing managed copy must be upgraded explicitly. Modified managed files or settings cause the operation to stop for manual reconciliation. Use one installer operation at a time. The receipt is shared across Codex and Gemini, so do not manually edit its host list.

The installer does not configure Gemini models, enable agents, select an account, or launch Antigravity. Use `agy models` to inspect account-available model identifiers. The skill instructions describe Neon and Hydrogen responsibilities separately and include a read-only `scout` subagent definition to create in `.agents/agents/`.

Claude installations can set subscription limit profiles. `lean` uses concurrency/depth 2/1, `standard` 10/2, and `expanded` 25/3. For example, `--limits-profile standard --apply` updates only installer-owned values and fills a setting only when that setting is absent. Existing unowned values are preserved. The legacy `--limits` switch retains its original 7/3 values. Profile changes can be rolled back with `--rollback`.
