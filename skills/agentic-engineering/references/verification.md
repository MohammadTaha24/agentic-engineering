# Match proof to the claim

| Claim | Minimum useful evidence |
| --- | --- |
| Rename is complete | Inspect diff, search old references and build affected consumers |
| Bug is fixed | Reproduction before, same case after, adjacent regression check |
| API behavior changed | Exercise success, invalid input and relevant access boundaries |
| Performance improved | Compare equivalent inputs, environment and repeated measurements |
| UI works | Exercise the user journey, including an error or empty state |
| Migration is safe to propose | Test representative data, invariants and recovery in isolation |

Use applicable formatting, type, static and integration checks. Add one independent verifier only when significant risk remains or the user requires it. Independence means a different evidence channel from the one that produced the change: a reproduction, a counterexample the change must reject, a runtime or browser check, or the combined result. A second model reading the same diff is another sample, not new evidence. Supply the contract and artifacts without suggesting a verdict. A review cannot replace missing runtime evidence. Report skipped checks and why. Never weaken tests to obtain a pass. Once the acceptance check passes on the integrated state, stop editing. Further changes need a named remaining risk and its own check.

Reuse a check only for unchanged relevant inputs and environment. Inspect the final diff including new files. If a check failed before the change, document the baseline and isolate any new failures. When evidence conflicts, narrow the claim and investigate the discrepancy. Never claim release based on a local test.

For each assertion identify the exact input, expected outcome, observed output and relevant environment. A passing exit code with zero selected tests, skipped assertions, a stale artifact or the wrong revision is insufficient. Compare fixture counts and verify the check would fail on a counterexample. Reject success summaries that omit a failing subcommand. Keep the affected task returned or blocked until an owner supplies proof. For interrupted external work reconcile the destination before repeating it.
