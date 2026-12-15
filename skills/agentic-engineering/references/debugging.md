# Debugging and shared repair limits

Reproduce on a safe fixture. Compare with a working case and locate the first divergence. State one hypothesis and a probe that could disprove it. Fix the cause and replay both cases.

Count across handoffs and descendants. Group by failing check, component and underlying error, ignoring timestamps and incidental IDs. Initial reproduction is separate from repair attempts.

| Signal | Next move and stopping rule |
| --- | --- |
| Deterministic failure | Require a changed hypothesis or intervention. At most two corrections per strategy and three corrections total per task. After two failures allow a final distinct strategy only with new evidence. |
| Environment or transient fault | Inspect partial effects first. Two attempts total for the same problem, including the original. Back off before a safe retry. |
| Search misses | Try up to three distinct queries or sources per question. Then report what was searched and what remains unknown. |
| Mechanical ambiguity | Zero guesses. Return the exact exception for judgment. |
| Permission denial or exhausted quota | Stop the affected operation. Never bypass controls. Preserve progress where possible. |

Stop earlier when no useful probe remains. Report the failing evidence, what changed and the smallest missing input. Do not reset counters by renaming a task.

## Isolate before changing

Trace one failing input across boundaries. Capture the expected and actual value at each transition without recording secrets. Compare with the nearest passing case. For intermittent faults control timing, seed and concurrency, then test one variable at a time. A timeout on an external write is an unknown outcome. Reconcile its destination before another attempt.

Use a stable task ID and strategy key. Increment the correction counter before each attempted fix. Persist the failure class and latest useful probe in the handoff. When a new owner takes over, continue the same counters. Every new owner, including Sonnet taking judgment from a stopped Haiku, starts from the accepted facts, the failing check with its output and the next hypothesis, never from the failed transcript. The model policy still applies. A deterministic failure with no new evidence is a reason to stop even below the ceiling.
