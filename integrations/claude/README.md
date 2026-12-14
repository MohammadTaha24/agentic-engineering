# Optional Claude integration

Review [the hook](advice.py) in a trusted checkout. For a POSIX shell replace the placeholder with a trusted absolute path, safely quoted for the shell. Merge only the desired event entries from [the example](hooks.example.json) into your existing Claude settings. Preserve existing arrays. Restart and inspect the active hooks. To disable, remove only those entries before moving this checkout. The installer never registers them.

- UserPromptSubmit reads the prompt in memory and returns a short heuristic hint for selected English phrases. It cannot identify your plan or grant permission.
- PostToolUse compares the requested Claude family with the reported resolved model. Unknown formats remain unknown. It emits only family labels. A reported launch identity cannot prove every later turn used that model.

No logs, transcript reads, network or blocking decisions. The separate installer flag --limits configures depth and concurrency. Use host permissions and model controls for hard restrictions. See [Claude hook events](https://code.claude.com/docs/en/hooks).
