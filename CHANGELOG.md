# Changelog

Each release lists behavior changes separately from fixes. A behavior change alters what an agent following the skill will do. `install.py --update` prints the entries between the installed version and the target before anything is applied.

## 2.2.1 - 2026-12-15

### Behavior changes

- A repo-wide sweep for unknown callers, mutators or usages is never skipped. Naming one or two starting files does not make it a direct read. If no scout can launch, the main runs the sweep or reports it as not done.
- A scout may launch when read-only is enforced even if its model cannot be pinned. The model is labelled unknown and counted as a lightweight slot. Unknown identity now pauses writing lanes only.
- Antigravity: `invoke_subagent` has no model argument, so the skill no longer asks for an ID pin there. It includes a read-only `scout` subagent definition and tells the agent to read the resolved model from the Agent Manager.

## 2.2.0 - 2026-12-15

### Behavior changes

- A second writer is added only when the coordination admission test passes. A free slot no longer justifies another agent, and profiles are ceilings, not targets.
- Read-only lightweight scouts (Haiku, Luna, Hydrogen) handle broad retrieval, including during planning. They return `path:line` excerpts, the queries used and what was not found, never conclusions. The parent opens cited lines before acting.
- Under Opus, a lookup that needs a shell command goes to a Mechanic with one fixed approved read-only command.
- Parallel writers need a settled coordination contract first: shared assumptions, interface, path ownership, a note of the other lane's accepted change and the combined check.
- Editing stops once the acceptance check passes on the integrated state.
- A new owner after a failure starts from accepted facts and the failing check, never the failed transcript.
- An independent verifier must use a different evidence channel, such as a reproduction or counterexample, not a second reading of the same diff.
- Each session labels the controls it relies on as enforced, observable, advisory or unknown. On Codex the surface is named first. Antigravity subagents are re-pinned after migration.
- Forks are allowed only when the work needs conversation state a brief cannot carry, with the reason recorded.

### Fixes

- The registry audit rejects duplicate JSON keys. Duplicate `tier` keys were removed from the Gemini registry.

### Tooling

- `--check` reports whether a newer stable release exists without changing anything.
- Update previews list added, changed and removed files and print these changelog entries.
- The receipt records each installed release's tag commit. An update refuses a tag that now points to a different commit. `--allowed-signers` optionally requires an SSH-signed release tag.
- `release_check.py` verifies a release candidate and builds the release assets.
- Receipts written by this installer carry `release` and `seen` keys that the 2.1.0 installer rejects. Download the 2.2.0 `install.py` before updating.
- Benchmark cases 41-49 cover admission, contracts, stopping, handoff and scouts.

## 2.1.0 - 2026-12-14

### Behavior changes

- Engineering and lightweight helpers have separate limits. Standard allows 3 engineering and 7 lightweight helpers. Expanded allows 5 and 20 with explicit opt-in.

### Tooling

- Standalone downloads and pinned `--version` updates from stable tags.

## 2.0.0

### Behavior changes

- Dynamic parallel scheduling with reservations, Gemini and Antigravity support, and stable-tag updates.
