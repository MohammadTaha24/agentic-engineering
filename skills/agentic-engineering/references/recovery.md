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
