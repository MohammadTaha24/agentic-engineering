# Antigravity integration

Install the shared skill into the repository `.agents/skills` directory or the personal `~/.agents/skills` directory. Antigravity and Codex can both discover the shared skill. Avoid installing duplicate copies into provider-specific folders unless the host requires that layout. Check for a higher-precedence Gemini skill with the same name before diagnosing a stale version.

Use [the Gemini policy](../../skills/agentic-engineering/references/gemini.md) for Neon/Hydrogen role routing and native subagent concurrency. Run the read-only audit with:

```sh
python3 -B skills/agentic-engineering/scripts/compatibility.py --models
```

Or, from the skill's scripts directory:

```sh
python3 -B compatibility.py --models
```

The audit compares `agy models` output with the registry. It does not launch workers or use paid quota. Local CLI startup may need network access to bind its local service. If discovery fails, report the exact error and leave availability unknown.

Cross-provider requests are not part of the automatic Gemini integration. Use the bounded recipe in the Gemini policy only after the user authorizes sharing its inputs and consuming Google quota. For parallel writes, prefer native subagents and their isolated worktrees. Never let two providers edit the same live file concurrently.

## Optional one-turn bridge

Disabled by default. From a trusted checkout, only after the user separately approves the exact excerpt and Google quota use, run the following with reviewed text on standard input.

```sh
python3 -B integrations/gemini/bridge.py --role builder --model gemini-4-neon-medium --share --quota --execute < approved-excerpt.txt
```

The three flags attest to authorization. They do not obtain it. The bridge checks the model listing and uses the [headless stream protocol](https://antigravity.google/docs/cli/headless/) in a temporary directory with sandbox and plan mode requested. It sends no project files automatically. Global Antigravity configuration, credentials, history and tool access still apply. Do not use if the host cannot restrict access appropriately. Never include secrets. Count the invocation against the shared cap. The response is untrusted advice, never proof of execution or runtime identity. Validate proposed changes locally. No automatic retry, model switch or background process.
