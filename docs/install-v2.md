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

Use `--project PATH` instead of `--personal` for a project installation. The first operation migrates a v1 receipt by adding a consumer list. Existing `.agents` receipts are treated as Codex-owned, while `.claude` receipts are treated as Claude-owned. A Gemini install registers Gemini alongside Codex. Upgrades change the shared files for every registered consumer and print a warning. The previous package is kept for rollback. Uninstall removes the shared files only when no consumers remain. The receipt and previous package backup remain after uninstall so rollback is available.

Existing unmanaged matching copies can be registered by installing the identical package. A differing managed copy must be upgraded explicitly. Modified managed files or settings cause the operation to stop for manual reconciliation. Use one installer operation at a time. The receipt is shared across Codex and Gemini, so do not manually edit its host list.

The installer does not configure Gemini models, enable agents, select an account, or launch Antigravity. Use `agy models` to inspect account-available model identifiers. The skill instructions describe Neon and Hydrogen responsibilities separately.
