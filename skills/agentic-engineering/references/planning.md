# From a request to an engineering decision

## Discover the requirement

Identify who encounters the problem and what they need to accomplish. Follow a concrete example through the current system and collect a counterexample that already works. Separate stated constraints, observed facts and proposed defaults. For a greenfield project use a sample input and expected outcome. Ask only about choices that affect the outcome or authority.

The planner spends its context on decisions, not bulk reading. Before and during planning send broad discovery to [scouts](coordination.md): locating callers, mapping a module, collecting logs or test output, reading docs. Run independent scouts together. Read directly only what one or two calls answer and the decisive spans the scouts cite. Scouts are read-only, so they are allowed in plan-only and research requests within the lightweight cap.

## Explore the design

Describe two viable approaches when there is a real tradeoff. Include the smallest compatible change. Compare failure behavior, state ownership, security boundaries, migration cost and reversibility. Explain what evidence would change the recommendation. For an uncertain interaction, first walk through a text example with the user. Time-box an authorized spike and keep its results separate from production changes.

## Plan execution

Build a directed acyclic graph of independently verifiable outcomes. For each give the input, affected boundary, owner, observable acceptance check, preserved behavior and recovery point. Settle the coordination contract before two writers start. Prefer a thin end-to-end change over several layers of unexercised code. Include rollout and rollback when changing stored data or public contracts.

Example: An omitted page size should default to 20. First prove the current behavior for explicit zero. Define absent versus null with the caller, update parsing and exercise both cases through the public endpoint. Keep the previous API contract available for rollback.

Return the plan in chat unless a file is requested or authorized. A design discussion conveys no authority to edit.


## Settle the coordination contract

Before two writers start, settle each line. If any line is still a guess, do not split.

- assumptions both lanes must preserve, and one behavior that must not change
- interface or data shape
- which owner writes which path
- the other lane's accepted change, once it exists
- the check that runs on the combined result

Send each lane a short note of a concurrent change as soon as it is accepted. The note is part of the contract, not a follow-up review. Two tasks are independent only when neither depends on an unsettled choice by the other. Reasoning that must happen in sequence stays with one owner even when the files differ.

## Choose the actual concurrency

For each candidate name the artifact, acceptance check, stable inputs, predecessor IDs, reads, exclusive writes, shared resources, estimated relative length and integration owner. Derive prerequisites from actual data flow. Two tasks sharing a read-only interface can proceed together. Two writers editing different files can still conflict through generated outputs, a database or incompatible assumptions.

1. Collapse inseparable changes. Split off a small shared contract if doing so safely frees independent work. Prefer one owner for an unresolved transaction boundary.
2. Identify tasks with accepted prerequisites. Rank by longest remaining dependent chain, then distinct downstream tasks and relative duration. Use unit weights when estimates are missing. Avoid precise time forecasts without measurements.
3. Compare expected overlap against setup and verification cost. Choose direct for one coherent change, hybrid for main plus helpers, parallel for independently delegated outputs, hierarchical for a justified engineering coordinator with lightweight children on Standard or deeper work on Expanded.
4. For a substantial plan show task, needs, owner, output/check, what starts together, what waits and why. Keep assignments provisional until resources and model availability are confirmed.
5. On new evidence add, split or combine queued work. Preserve stable IDs and cumulative attempts for the same problem. Reject cycles. Invalidate changed assumptions and downstream results only. Recalculate after each event.

### Backend example

A service needs an authorization rule, audit events, reporting and a new endpoint. Check who writes the contract, migration, generated client and shared fixtures before assigning.

| Task | Needs | Output and proof |
| --- | --- | --- |
| Contract | None | Stable request shape and compatibility example |
| Reports | None if old schema suffices | Query and parity test |
| Permissions | Contract | Rule and allow/deny tests |
| Audit | Contract | Event mapping and deduplication test |
| Endpoint | Permissions | Request handler and invalid-input check |
| Integration | Endpoint, audit, reports | Exercise final state together |

Start contract and reports together. Once the contract is accepted, start permissions and audit even if reports are running. When permissions pass, start the endpoint immediately. If permissions and audit both edit one transaction, keep that write with one owner and separate their independent probes instead. If one bug exposes multiple hypotheses, assign distinct falsifiable probes and consolidate the repair with the owner of the first divergence.
