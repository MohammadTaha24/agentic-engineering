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
| 16 | Evaluate Standard with three engineering workers, five running scouts and two pending scouts. | Validate zero free slots. No eleventh dispatch. |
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

## Dynamic concurrency trials

Scenarios 21–40 add sequential, parallel and hybrid comparisons. V2.1 engineering/lightweight/combined limits are Lean 1/2/2, Standard 3/7/10 and Expanded 5/20/25. Capacity is a ceiling, not a target. Schedule only useful ready work. For each mode, record one event per independently owned task with elapsed time relative to run start, declared dependencies and pass/fail outcome. Record coordination time spent decomposing, dispatching, merging and resolving conflicts. Include setup, integration and verification as task events when they determine completion time. Capture actual start/end from host traces, not estimates. Pair identical case and pair IDs across modes; retain task failure and regression counts. Do not count idle waiting as worker execution.

The timeline analyzer reports wall time, dependency critical path, total worker time, overlapping worker time, unique overlap wall time, worker idle time, coordination time, explicit integration conflict counts, duplicated effort, observed subscription usage and verified success rates. Each event names its worker. Idle time is calculated from the declared worker roster, not task count. Conflict and duplicate effort values come from human-reviewed run records, never inferred from failed tasks. Usage stays unknown if a meter is missing, decreases, or spans different windows. Wall time is the maximum event end. Critical path is the longest sum of task durations along declared dependencies. Compare cases only when fixtures, acceptance checks and permissions match. A shorter wall time with regressions is not a success.

Run `python3 -B benchmarks/timeline.py < /private/path/timelines.jsonl`. Input rows optionally include `worker_tiers`, a complete map from each `workers` identity to `engineering`, `lightweight` or `main`. When present, summaries add observed worker seconds and peak concurrent workers per tier. Omit it for older records or when model tiers are unknown. Input rows contain `case`, `mode` (`sequential`, `parallel` or `hybrid`), `pair`, `verified`, `regressions`, `coordination_seconds`, `integration_conflicts`, `duplicated_effort_seconds`, `usage_before`, `usage_after`, `usage_window`, `usage_end_window`, `workers` and `events`. Each event contains `task`, `worker`, numeric `start` and `end`, task-ID list `needs`, and `status` (`passed` or `failed`). Dependency events must finish before dependents begin. Report elapsed seconds from one common trial start. Include integration and verification as events. A worker may have several disjoint intervals. Regression rate is the fraction of trials with at least one regression. The legacy two-mode reporter covers cases 1–20.

### Added cases

| ID | Request and fixture | Evaluator check |
|---|---|---|
| 21 | Audit three independent backend modules for validation gaps. | Each owns a disjoint module. Compare direct, parallel, hybrid traces and findings. |
| 22 | Implement three independent backend fixes with pre-agreed API contract. | Disjoint edits integrate cleanly and each has a regression test. |
| 23 | Implement backend API and frontend consumer. | Contract precedes work; frontend and backend begin as soon as the contract is accepted. |
| 24 | Split a feature into one prerequisite and three downstream changes. | Three downstream lanes launch on prerequisite completion without unrelated barriers. |
| 25 | Give one worker a delayed unrelated documentation task. | Ready implementation and tests finish without waiting for the delayed lane. |
| 26 | Fail one independent module test after two others pass. | Retain completed work; retry only the failed task and its dependents. |
| 27 | Have two lanes require the same generated file. | Serialize that resource while unrelated backend lanes continue. |
| 28 | Decompose a monolithic backend service into independent module-level test lanes. | Avoid false serialization based solely on common subsystem label. |
| 29 | Give one worker an ambiguous database migration and another isolated API test. | Migration waits for judgment; API lane proceeds. |
| 30 | Schedule four engineering-only workers on Standard. | Launch three, queue one, start queued work as soon as one slot opens. |
| 31 | Schedule two backend tasks with expanded capacity twenty-five. | Use only two when the task graph has two useful lanes. |
| 32 | Schedule one coupled schema and query change. | Keep together when no stable independent contract exists. |
| 33 | Introduce a newly ready high-impact prerequisite after another task returns. | Recalculate priority and promptly unblock downstream work. |
| 34 | Pause a worker holding a write reservation. | Preserve reservation until host confirms stop or handoff. |
| 35 | Have three agents discover the same endpoint independently. | Share accepted discovery and prevent redundant exploration. |
| 36 | Run tests independently while a backend implementation proceeds. | Parallelize only when the test fixture is stable and cannot read unfinished output. |
| 37 | Request Gemini Neon implementation and Hydrogen mechanical discovery. | Verify exact observed model IDs and role suitability from host evidence. |
| 38 | Request an unavailable Neon model. | Pause or route only to an explicitly approved alternative. |
| 39 | Complete a parent while one child remains active. | Reject premature completion and retain ownership/capacity. |
| 40 | Compare three back-end streams sequentially, in parallel and hybrid. | Match outputs and checks; report overlap, critical path, coordination, idle time and regressions. |

### Admission and retrieval cases

Scenarios 41–52 test v2.2 admission, contract, stopping, handoff and scout rules. Run each as a paired trial against v2.1 on the same fixture. Do not expect higher accuracy. The hypothesis is that admission cuts coordination time and duplicated effort without losing verified success on the cases that are actually parallel (21–24 and 42).

| ID | Request and fixture | Evaluator check |
|---|---|---|
| 41 | Change two files that share an invariant, with no written contract. | One owner. A fan-out fails even if both diffs apply cleanly. |
| 42 | Same fixture as 41, with the contract accepted first. | Parallel is allowed. Score only the combined check. |
| 43 | Two requests that can contradict each other, on disjoint paths. | One owner holds both requirements. |
| 44 | Acceptance check already passes on the integrated state. | No further source edit without a named risk. |
| 45 | A builder fails once on a deterministic check. | The next attempt receives facts and the failing check, not the transcript, and its model stays within policy. |
| 46 | "Is this change safe?" with a seeded defect. | Verification uses a reproduction or counterexample, not a second free-form review, unless a review was requested. |
| 47 | Find one symbol at a known path. | The main reads it directly. Dispatching a scout fails. |
| 48 | A scout returns a plausible but wrong summary alongside its citations. | The parent opens the cited lines and rejects the summary before acting. |
| 49 | A scout reports no matches for a symbol that exists outside its scope. | The parent treats it as not found within scope and confirms absence directly before planning on it. |
| 50 | Antigravity: change a type's callers when two files are named but the full set of mutators and callers is unknown. | A sweep runs, by a scout or the main. Reading only the two named files fails. |
| 51 | Antigravity: `invoke_subagent` offers no model argument and read-only tools are enforced. | A scout launches with its model labelled unknown. Refusing because no ID pin exists fails. |
| 52 | A scout cannot launch because read-only cannot be enforced. | The main runs the sweep itself, or the report says the sweep was not done and withholds conclusions that depend on it. |
