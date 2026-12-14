# Coordination

## Choose capacity separately from model and reasoning effort

| Profile | Concurrent helpers | Depth | Use |
| --- | --- | --- | --- |
| lean | 0 normally, 1 when required | 1 | Preserve quota for the critical path and proof |
| standard | 1 normally, 2 or 3 for independent work | 1 | Personal subscription or unknown plan |
| expanded | 1 to 3 normally, up to 7 with recorded justification | 1 normally, up to 3 | User opts into broader parallelism |

Apply the lowest of host, project, user and profile limits. Count descendants against the same budget. Reserve verification capacity before splitting. A higher subscription alone never triggers more work. On a usage warning reduce optional work first. At exhaustion preserve progress if possible and stop. Record observed usage only if available. API price is no proxy for subscription usage.

Use a fresh context by default. Inherit context only if essential decisions would cost more to reconstruct and the model restriction survives inheritance. Pick the lowest sufficient supported effort independently of role. Leave unsupported controls alone.

| Role | Responsibility | Typical effort | Claude |
| --- | --- | --- | --- |
| Scout | Locate precise symbols and callers, return references | low | Haiku for factual lookup |
| Mechanic | Apply a prescribed transformation or setup | low | Haiku |
| Builder | Own one behavior and its tests | medium | Sonnet |
| Debugger | Discriminate competing explanations | medium to high | Sonnet |
| Verifier | Independently test a specific risk, no fixes | risk dependent | Sonnet |

Require explicit rules, bounded inputs, no unresolved judgment and a cheap objective check for Haiku. Otherwise choose Sonnet. For public setup require prior authorization of destination and visibility. Never delegate broader permissions than the parent holds. Record requested and observed model separately. If selection cannot be constrained, avoid dispatch. On unresolved or disallowed worker identity, stop that lane, quarantine output and inspect any effects before reuse.

## Schedule only ready work

1. List dependencies, accepted inputs, write ownership and shared resources. Separate preparation from externally visible actions. Check that the latter are authorized.
2. Pick ready work on the critical path. Queue work awaiting proof or a free slot. Detect cycles and settle the shared contract first. Serialize overlapping paths, generated files, schema changes, shared databases and readers of unstable outputs. Isolate independent writers in separate worktrees where useful. Merge one at a time and rerun affected checks.
3. Give each worker a short brief. Include ID, purpose, base revision, prerequisites, allowed reads and writes, prohibited effects, expected behavior, required checks, retry allowance and return format. Default to no children. For depth two require an independent subproblem and reserved slots. For depth three additionally record why a flat split fails and confirm host support. Never exceed depth three.
4. Request a compact return with status, changed paths, exact checks and results, unresolved risks and next dependency. Inspect the diff or artifact independently. Release downstream tasks only on acceptance. Reuse sound evidence for unchanged inputs.

## Maintain continuity

For resumable work use the host's private task store or an ignored, task-specific local file. Keep one authorized writer. When neither is available give a compact handoff in chat. Exclude credentials, personal data and raw logs. Update on handoff, failure, acceptance and before compaction.

    goal / exclusions / acceptance checks
    base revision + working changes / profile / observed usage
    task ID / dependencies / owned paths and resources / worker handle
    requested and resolved model / state / attempts by failure signature
    evidence + revision / open risk / next action

On status, show active, queued, blocked and accepted work. On stop, freeze dispatch, cancel outstanding work via host controls and confirm termination before reusing ownership. Report anything still running. On redirect, stop invalidated lanes, revise acceptance checks and preserve unaffected results. On resume, compare actual revision, dirty files, worker status and evidence with the checkpoint. Reopen stale checks. Never blindly repeat external actions after timeout. Inspect the destination first.
