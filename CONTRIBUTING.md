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

## Provider updates

Review each provider file against [the registry schema](skills/agentic-engineering/models/registry.schema.json) and its linked official documentation. Update the verification date, supported roles, main execution policy and effort variants. A listed model does not imply subscription eligibility. Keep automatic alternatives empty unless reviewed. Test missing, deprecated, mismatched and newly introduced variants. Run the offline compatibility audit and refresh the package manifest after the final registry edit.

## Publishing stable updates

Bump `skills/agentic-engineering/VERSION` using numeric major.minor.patch, add a `CHANGELOG.md` entry with behavior changes listed separately, and regenerate the manifest before testing. Run `python3 -B release_check.py --build dist` from a clean tree. It checks the manifest, version, changelog, SKILL.md word limit, whitespace and tests, builds the ZIP, installer copy, SHA256SUMS and notes in `dist/`, then prints the tag and release commands without running them. After explicit release authorization, publish the tested commit with a matching immutable `vMAJOR.MINOR.PATCH` Git tag. The updater ignores other tag formats. Never move a published tag. Use a new patch version for corrections. Verify a preview against a disposable older installation after publishing.
