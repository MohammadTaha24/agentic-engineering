# Dispatch and acceptance

## Set a shared budget

| Profile | Concurrent helpers | Maximum depth below main |
| --- | --- | --- |
| lean | 0 by default, 1 when required | 1 |
| standard | Prefer 2–3 for independent outputs, maximum 3 | 1 |
| expanded | Prefer 3–5 when justified, maximum 7 | 3 |

Respect the tightest host, project, user and profile cap. A bigger subscription alone changes nothing. Drop optional scouting and reviews first under quota pressure. At exhaustion checkpoint and stop. Track observed usage when exposed. Never translate API pricing into subscription quota.

## Choose a role, then effort

Use the main skill's model policy and [Gemini mappings](gemini.md) on Antigravity. Claude aliases below are mandatory for these roles on Claude. On Codex apply the same responsibilities using available approved controls. Choose effort separately, with higher effort only for consequential uncertainty. Leave unsupported settings unset.

| Role | Allowed outcome | Claude | Typical effort |
| --- | --- | --- | --- |
| Scout | Locate exact symbols, callers or log matches, return paths and counts without edits | haiku | low |
| Mechanic | Apply one specified transformation or run a fixed approved check, return exceptions without repairs | haiku | low |
| Builder | Implement one behavior, including its tests and scoped fixes | sonnet | medium |
| Debugger | Trace ambiguous behavior or compare sources, propose a discriminating probe, fix only if assigned | sonnet | medium to high |
| Verifier | Challenge one risk independently, report reproductions and evidence without source edits | sonnet | risk dependent |

Use Haiku only with bounded inputs, an exact rule, no unresolved judgment and a cheap objective check. A rename touching serialized data fails this test unless the compatibility rule is explicit. On ambiguity stop mechanical work, preserve partial effects and send the decision back to the main session. Assign judgment to Sonnet within the remaining budget.

## Admit work before launching

1. Identify each task's predecessors, reads, writes, shared resources and acceptance check. Resolve dependency cycles by agreeing on the smallest common contract. Keep blocked tasks queued until prerequisites are accepted.
2. Serialize conflicting access, including a reader of unfinished changes. Include lockfiles, generated clients, databases and ports. For isolated worktrees designate a single integration owner. Never discard dirty worktrees. Separate preparation from external actions.
3. Count each active descendant, including waiting parents, plus unclaimed launch reservations. Reserve before launch and convert the reservation to an active slot on confirmation. Count a pending launch once. For example, five active and two pending leaves no room under seven. An uncertain launch holds its slot until reconciled.
4. Default to leaves. Only explicitly authorized coordinators (Sonnet on Claude) may subdivide reserved slots. Require a distinct independent subproblem at depth two and evidence a flat split fails at depth three. If shared accounting or model selection is unreliable, flatten. Never wait on a child without a reserved slot.
5. Use fresh context and a compact brief. Avoid forks that inherit model or permissions. Prefer a follow-up for the same owner when the base, policy and context still match. Run in the background only if useful independent work remains. Use completion notifications where available.

## Dispatch on events

Select as many useful compatible tasks as current capacity permits. Include the main's reads and writes in conflict checks. Reserve the entire selection through one writer before launching. Run independent calls together. A worker can own only one active assignment. An unconfirmed launch still consumes its slot. On a confirmed failure to start, release it and consider the next task.

When a worker returns, inspect just its changed inputs, artifacts and decisive evidence. Hold its writes until accepted or reconciled. Immediately release accepted dependencies. For a failed task preserve its partial effects and block its dependents. Continue independent tasks. Re-evaluate new constraints before each refill. Avoid waiting for a whole group. While others work, resolve upcoming decisions, integrate accepted changes, run independent checks or progress the main assignment. Never repeat a worker's active investigation.

Keep one private index of facts, source locations, rejected hypotheses and accepted decisions. Give small contexts one exact rule and relevant symbols, medium contexts one boundary and its tests, large contexts only the necessary cross-module contracts. Request evidence pointers and exceptions instead of transcripts. Before compaction checkpoint remaining attempts, decisions and handles.

See [optional scheduling and migration](recovery.md) for offline recommendations. Neither a recommendation nor a launch request proves concurrent execution.

## Send a bounded brief

    ID / parent / role / requested model and effort
    Goal and explicit non-goals
    Base revision, local changes, accepted inputs and source locations
    Allowed reads, exclusive writes, shared resources and prohibited effects
    Expected behavior, counterexample, permitted commands and required checks
    Remaining attempts, reserved slots, no children unless explicitly allocated
    Stop conditions and required evidence

Example for a parser change, assuming the named paths exist and the test command is approved.

    P2 / root / builder / sonnet / medium
    At the accepted P1 schema, treat an absent limit as 20. Preserve explicit 0.
    Read schema.json. Write only parser.py and tests/test_parser.py.
    No schema changes, dependency installs or Git writes. No children.
    Reproduce before editing. Run python -m unittest tests.test_parser.
    Two corrections left. Return conflicting schema evidence immediately.

## Accept a result

Require status, paths, relevant diff, exact checks with exit status and decisive output, input revision, unresolved risks and child summary. Separate requested model and effort from host-observed values and their source. Mark unavailable observations unknown. Never repeat successful work solely for telemetry. If model selection was uncontrolled or violated policy, pause the lane and inspect effects before reuse.

Inspect the artifact against the original contract. Request missing proof from the owner when possible. Reject stale or incomplete evidence. Integrate accepted changes one at a time, then exercise affected boundaries together. Release dependencies only after acceptance. Use [recovery](recovery.md) for interrupted or long-running work.
