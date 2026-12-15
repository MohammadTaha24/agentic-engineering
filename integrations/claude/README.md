# Optional Claude integration

Review [the hook](advice.py) in a trusted checkout. For a POSIX shell replace the placeholder with a trusted absolute path, safely quoted for the shell. Merge only the desired event entries from [the example](hooks.example.json) into your existing Claude settings. Preserve existing arrays. Restart and inspect the active hooks. To disable, remove only those entries before moving this checkout. The installer never registers them.

- UserPromptSubmit reads the prompt in memory and returns a short heuristic hint for selected English phrases. It cannot identify your plan or grant permission.
- PostToolUse compares the requested Claude family with the reported resolved model. Unknown formats remain unknown. It emits only family labels. A reported launch identity cannot prove every later turn used that model.
- SessionStart ([update_check.py](update_check.py)) runs `install.py --check` at most once per 24h and prints one line when a newer stable release exists. Arguments: the installer path, then `--personal` or `--project PATH`. It runs the installer as a `python3 -I` subprocess with a 15 s timeout, caches the result in `~/.cache/agentic-engineering/update-check.json` (or `XDG_CACHE_HOME`), stays silent when current or offline, and never updates. Run `--update` yourself.

Only the SessionStart hook uses the network (Git tag listing). No logs, transcript reads or blocking decisions. The separate installer flag --limits configures depth and concurrency. Use host permissions and model controls for hard restrictions. See [Claude hook events](https://code.claude.com/docs/en/hooks).
