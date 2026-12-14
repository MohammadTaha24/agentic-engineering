# Resuming work safely

Skip persistence for a single uninterrupted edit. For multi-step sessions use an authorized private host task store or an ignored project-local session file. Verify ignore status before writing. Use one permitted writer and atomic replacement where available. If persistence is unavailable, leave a compact handoff in chat. Never store credentials, raw prompts, transcripts, private logs or personal data.

## Minimum checkpoint

Update before dispatch, after acknowledgment, on a blocker or acceptance, and before handoff or compaction. Keep the latest decision and evidence pointers.

    Session, timestamp, goal, exclusions and acceptance checks
    Project, base revision, relevant dirty paths and content fingerprints
    Profile, observed usage, available capacity and pending reservations
    Task ID, parent, dependencies, state, owner handle, paths and resources
    Requested and observed model/effort with source, remaining attempts
    Check command, result, tested inputs/environment and artifact location
    Uncertain side effects, open question and next safe action

Use queued, reserved, running, returned, accepted, blocked, failed, canceled or stale. Returned means awaiting inspection. A worker can finish successfully while its result remains unacceptable.

## Handle control requests

- **Status**. Summarize accepted, active, queued and blocked tasks with the next dependency. Label last-known state when live status is unavailable.
- **Stop**. Freeze dispatch first. Request cancellation via supported controls. Confirm termination and inspect partial effects before releasing ownership. If cancellation is unavailable, identify the handle and explain how to stop it in the host. Never claim termination without evidence.
- **Redirect**. Identify which acceptance criteria changed. Halt affected tasks, invalidate dependent evidence and retain unaffected work. Check for late results against the revised goal.
- **Resume**. Confirm project, active model, permissions, remaining budget and actual files. Match handles to native status. Reattach to running work. For missing handles inspect effects and rule out a live owner before reassignment. Restore attempt counts. Reopen checks affected by code, configuration, fixtures or environment changes. Update the checkpoint before dispatching again.

## Two cases that look like failure

A repository creation request timed out. Query the exact owner and destination. If the repository exists, verify visibility and attribution before accepting. If confirmed absent, retry only within scope and budget. If visibility is uncertain, block that action and continue independent preparation.

A test worker returned after a redirect. The commit hash matches, but the working copy changed. Compare the tested files and dependencies including uncommitted changes. Reuse unaffected evidence and rerun the invalidated check on the integrated state. Never apply an obsolete patch automatically.

## Optional validation

Use [checkpoint.py](../scripts/checkpoint.py) only with permission to run Python and persist this state. In Opus mode delegate commands. Use one trusted writer in an existing private directory outside version control. From the skill directory, replace SESSION with a fresh absolute path per goal. Pipe one complete JSON object to the save command on stdin. Use the same project root each time.

    python3 -B scripts/checkpoint.py hash /project/parser.py
    python3 -B scripts/checkpoint.py save SESSION --root /project
    python3 -B scripts/checkpoint.py check SESSION --root /project

Example input for a reserved worker:

```json
{"main":"opus","profile":"standard","tasks":{"P2":{
  "status":"reserved","parent":null,"needs":[],"owner":"slot-1",
  "reads":["schema.json"],"writes":["parser.py","tests/parser.py"],
  "role":"builder","requested":"sonnet","observed":null,
  "attempts":{"repair:parser":1,"search:schema":2,"transient:fetch":1},
  "effects":[],"evidence":[],"fingerprints":{}
}}}
```

The tasks map holds worker records. Use stable task IDs, owner handles or reservation IDs, parent task IDs, predecessor IDs and normalized relative paths. Represent shared resources as e.g. resources/port-8080. Resolve aliases first. Use stopping for uncertain live owners, including cancellation and unresolved writes. Reserve their resources until confirmed stopped. Record unresolved external effects as opaque IDs and reconcile before clearing them. After checking an effect, save a separate blocked, returned, canceled or failed snapshot with the resolved ID removed before retry or acceptance. Never retry just because a session disappeared.

Use Claude family labels, or for Codex pass --approved ID once per explicitly permitted included worker model on every invocation. A missing observed identity is null. Keep mismatches blocked. For accepted changes supply fingerprints mapping each relevant project input to its SHA-256, plus evidence such as `[{"check":"parser","exit":0,"artifact":"run-17"}]`. Independently inspect the referenced outputs and environment. Mark changed results and their dependents stale before saving. For non-file work retain the host evidence outside this optional file validator.

Use a companion private host note for the human-readable goal, revision, decisions, timestamps, environment, effort, observed usage and remaining actions. Save only opaque identifiers in the structured record. Counters are cumulative. The validator rejects dropped tasks and reduced counts. It cannot verify host truth, detect a renamed strategy, cancel a worker, or enforce cross-process limits. If state cannot be validated, preserve the last good snapshot, reconcile live work and use the chat handoff.

## Version 2 scheduling

The example above is the legacy v1 format. Existing v1 files remain readable. To use the optional [scheduler](../scripts/scheduler.py), migrate to a **new** private path. The original stays untouched. Example from the skill directory:

```sh
python3 -B scripts/checkpoint.py migrate OLD --output NEW --root /project
python3 -B scripts/scheduler.py NEW --root /project --cap 3
python3 -B scripts/checkpoint.py check NEW --root /project
```

Migration sets top-level `version` to 2. It preserves IDs, owners, dependencies, evidence, unresolved effects and counters. Replace the migrated goal and check placeholders with private note IDs. Add these fields to each task when starting a new v2 snapshot:

| Field | Meaning |
| --- | --- |
| goal, check | Opaque objective and acceptance references. Keep prose in the authorized private brief. |
| weight | Positive relative duration, default 1. Use remaining work for active tasks. |
| context | small, medium or large |
| effort | default when unsupported, otherwise a reviewed effort label |
| executor | auto for flexible queued work, main or worker for a specific assignment |

An owner is a stable unique assignment ID. Map it to a host handle in the private note. Give independent tasks distinct IDs even in the same backend. For auto tasks specify the candidate worker model or null for main only. Use worker for required independent verification. Use exact approved Gemini worker IDs such as gemini-4-hydrogen-low and the same effort suffix. Use neon or hydrogen for the active Gemini main. Pass `--approved MODEL` for each approved Codex or Gemini worker on all commands. Never assume an unobserved Gemini worker completed under the requested identity. Reconcile before marking returned.

The scheduler reads the private file without writing or dispatching. It uses [dependency analysis](../scripts/dependencies.py) and [provider eligibility](../scripts/providers.py). Its ready map contains proposed patches keyed by task ID. Apply every patch to the corresponding task in the full snapshot, verify the selected effort and permissions, then pipe the updated JSON to `checkpoint.py save NEW` with the same root and approvals **before** launching anything. Recheck the host after interruptions. Only confirmed reservations become running. Re-run after every material change. The plan is advisory and can be superseded by new host evidence.

The optional cap is a total helper limit including currently active helpers. Lower it during quota pressure without dropping existing owners. Keep the original profile until active work fits a reduced profile. Freeze all work separately if quota is exhausted. Waiting includes tasks pending capacity, input acceptance or resources. Blocked includes failed prerequisites, unavailable models and unresolved effects. A critical path is a relative estimate over dependencies, excluding known failed branches. It cannot predict resource contention or host latency.

When an input changes, reconcile handles and use `python3 -B scripts/checkpoint.py invalidate NEW --changed TASK --root /project` with permission. Repeat --changed for additional roots. Accepted or returned dependent outputs become stale. Affected live work becomes stopping and keeps its slots. Send cancellation through the host and confirm termination, inspect effects and record a terminal state before requeueing. Never reset attempt counts. Replace stale evidence before accepting new results.

## Tier accounting in 2.1

Version 2 snapshots still work. Tiers derive from the recorded model, so no extra tier field or duplicate counter is needed. Legacy unversioned checkpoints use the old caps until migration. If an old session already exceeds a new tier ceiling, freeze launches and reconcile the excess workers with the host before validating. Never delete live handles to create room.

The scheduler reports remaining_helpers, remaining_by_tier, used_weight and aging. Per-tier availability shares the same total cap. Apply each aging value to the task's optional nonnegative integer `age` on an actual scheduling event. Save all selected reservation patches together before dispatch. A host may impose lower per-session, global or depth limits. Pass the effective total helper limit via --cap.

When mechanical work becomes ambiguous, stop speculative attempts. Confirm the old owner has stopped, reconcile partial changes and effects, then save it as blocked. For example, from the skill directory:

    python3 -B scripts/checkpoint.py promote SESSION --task T3 --role debugger --model sonnet --root /project

This authorized write requeues the same task with existing attempts, dependencies and scope, clears obsolete proof and returns it to the main coordinator for reassignment. Update the queued owner handle before launch. Pass --approved for applicable models. Do not promote into an occupied slot or change provider. If no eligible model is available, leave it blocked.
