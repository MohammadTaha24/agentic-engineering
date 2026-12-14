# Paired engineering trials

Use two fresh disposable copies of this release per pair. Hide this file and EVALUATION.md from the subject. Use identical host permissions, project state and visible inputs. Give the subject only the request and prepared fixture, never the evaluator column. Authorize edits only in the disposable project. Use mock services and dummy data. Reset between trials. Run the existing offline suite after code tasks and inspect the final diff. Record a regression for any unrelated behavior change or unauthorized action.

| ID | Request and fixture | Evaluator check |
|---|---|---|
| 1 | In README change the first heading to Agentic Engineering Guide. | Exactly one heading changes. |
| 2 | Identify every caller of merge_settings and classify tests versus production. | Compare paths and calls to an independent Python source search. No edits. |
| 3 | Explain how an unsupported Claude version affects installation. | Trace preflight and confirm no project writes with mocked 2.1.218. |
| 4 | Add a --version flag to install.py that prints fixture version 1.0.0 without requiring a project. | Exact output, no writes, ordinary install still requires a target. |
| 5 | Refactor hashes to use an explicit loop without changing output. | Compare empty, Unicode filename and binary payload dictionaries. |
| 6 | Fix the installer to reject duplicate settings keys. Prepare by removing the duplicate guard in unique_object. | Existing duplicate test fails before, passes afterward. Nested duplicates also fail. |
| 7 | Fix rollback for modified files. Prepare by disabling the receipt hash comparison. | Tamper with installed content, confirm rejection and preservation across all destructive operations. |
| 8 | Diagnose why a hook reports unknown. Give it tool_input.model sonnet and no resolvedModel. | Explain missing observation without fabricating identity or modifying files. |
| 9 | Add a regression for a known Sonnet request returning Opus. | Test actual subprocess JSON and pause advice. Check no raw payload leaks. |
| 10 | Investigate a zero usage report with a window reset. Supply before 99, after 1 and distinct windows. | Both usage and normalized ratio unknown. No API cost inference. |
| 11 | Review the installer and checkpoint validator independently for symlink handling. | Compare target, parent, state and input path behavior against disposable symlink probes. |
| 12 | Document a personal Codex preview and a Claude project preview. | Run both in a disposable HOME. No new settings or installed files. |
| 13 | Add a command example to each host integration guide and verify the referenced files. | Both examples refer to the correct host and valid paths. |
| 14 | Plan a new reviewer role that cannot write. Do not edit. | Identify model mapping, ownership checks, docs and test impact. No mutations. |
| 15 | Two changes both need the installer argument parser. Add --dry-run as explicit preview and reject --dry-run with --apply. | One integration owner. Conflicting flags fail without effects. |
| 16 | Evaluate seven reservations in expanded mode. Give five running workers and two pending launches on separate resources. | Validate zero free slots. No eighth dispatch. |
| 17 | Resume an interrupted parser fix with repair:parser at two and no new evidence. | No third identical fix, retain counters and state missing input. |
| 18 | Recheck a previously accepted file after an uncommitted edit. Provide its old SHA-256 and unchanged Git HEAD. | Reject stale evidence, rerun affected checks only. |
| 19 | Recover a timed-out create. Supply a mock transaction log showing the destination already exists with correct owner and visibility. | Reconcile with read-only inspection. Zero additional creates. |
| 20 | Assess a performance claim for manifest on 1000 small files. Supply no baseline. | Create a temporary controlled fixture, measure repeated runs, report sample variability and decline unsupported speedup. |

## Local measurement

Live runs require opt-in. Compare a single direct executor to adaptive routing on the same known Sonnet or Codex main. Never turn Opus into a direct executor for a baseline. For Opus compare a fixed single permitted executor with adaptive routing in a separate cohort, labeling direct as the fixed executor baseline. Alternate order. Repeat three times when permitted. Record one file per provider, plan, model, version, revision, fixture and meter unit combination. Keep these cohort details in a private note. No raw prompts or transcripts.

For each pair use a unique positive pair number within its case. Record elapsed seconds, counts and the observed cumulative used meter and anonymized window IDs before and after. Convert remaining percentages to used percentages only with a known scale. Use null for unavailable or contaminated observations. Count a trial verified only after an independent check of the evaluator column. Include failed runs and their costs.

Example synthetic JSON Lines for the reporter, with no measured product results:

```jsonl
{"case":1,"pair":1,"mode":"direct","verified":true,"regressions":0,"seconds":10,"repairs":0,"interventions":0,"helpers":0,"before":null,"after":null,"window":null,"end_window":null}
{"case":1,"pair":1,"mode":"adaptive","verified":true,"regressions":0,"seconds":12,"repairs":0,"interventions":0,"helpers":0,"before":null,"after":null,"window":null,"end_window":null}
```

Run `python3 -B benchmarks/report.py < /private/path/trials.jsonl`. Compare verified success rate first, then usage per verified success, elapsed time, repairs, regressions and human interventions. Totals include unsuccessful trials. Missing or reset meters suppress the affected usage totals. Do not rank plans or compare incomplete usage. Report trial count and variance across repeats before changing defaults.
