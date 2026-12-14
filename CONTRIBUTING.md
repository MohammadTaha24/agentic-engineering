# Contributing

Describe the user request, observed behavior, expected result and the smallest discriminating check. Keep host-specific integrations optional, instructions portable and package dependencies limited to Python 3.9+ standard library. Protect unrelated local edits. Do not include personal settings, prompts, usage logs or private paths.

1. Add a failing example. Exercise recovery and a neighboring behavior.
2. Edit the relevant procedure or tool. For a skill change, inspect every new file under skills/agentic-engineering before regenerating the manifest from the repository root.
3. Run the offline tests and inspect every changed and new file. Verify host behavior separately with permission. Document skipped checks.

```sh
python3 -B -c 'import install,json,pathlib,sys; pathlib.Path("package.json.sha256").write_text(json.dumps(install.hashes(install.manifest(install.SOURCE)),sort_keys=True,indent=2)+"\n")'
python3 -B -m unittest -v
git diff --check
```

For source updates use [the inventory process](docs/capabilities.md). Propose changes with evidence, supported versions, compatibility impact and rollback instructions. Obtain authorization before publishing or running paid trials.
