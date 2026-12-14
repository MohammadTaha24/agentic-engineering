# Engineering decisions

## When the design is unsettled

Find an existing comparable path. Trace a concrete input to its observable result. Compare the smallest viable options against the same constraints, including failure behavior, maintenance and reversibility. Recommend one and state what would change the decision. Resolve consequential ambiguity with the developer. For a multi-step change, order slices by dependency and name a check for each. Skip a written plan for obvious fixes.

## When something breaks

Reproduce using the smallest safe fixture. Compare with a working case. Trace the first divergence across boundaries. Choose a hypothesis and a probe that could disprove it. Capture a regression test when practical, fix the cause and replay both cases.

Group failures by failing check, underlying error and affected component. Ignore timestamps and incidental identifiers. Carry counts across handoffs.

- Transient setup failure: check for partial effects, then retry safe operations at most twice with backoff.
- Deterministic failure: require a changed hypothesis or intervention for each correction. After two corrections stop that strategy. Allow one materially different plan, then report persistent failure.
- Mechanical task requiring judgment: stop immediately and return to a capable permitted executor. Never retry the cheap worker on the same ambiguity.
- Busy host: wait for a slot. Permission denial: stop the denied operation. Keep unrelated authorized work moving.

## Match proof to the claim

| Claim | Minimum useful evidence |
| --- | --- |
| Rename is complete | Inspect diff, search old references and build affected consumers |
| Bug is fixed | Reproduction before, same case after, adjacent regression check |
| API behavior changed | Exercise success, invalid input and relevant access boundaries |
| Performance improved | Compare equivalent inputs, environment and repeated measurements |
| UI works | Exercise the user journey, including an error or empty state |
| Migration is safe to propose | Test representative data, invariants and recovery in isolation |

Use applicable formatting, type, static and integration checks. Add one independent verifier only when significant risk remains or the user requires it. Supply the contract and artifacts without suggesting a verdict. A review cannot replace missing runtime evidence. Report skipped checks and why. Never weaken tests to obtain a pass.
