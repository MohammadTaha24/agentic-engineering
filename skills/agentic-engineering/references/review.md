# Review and feedback

For an outgoing review, recover the requested contract, base revision and local additions. Follow changed values into callers and persisted state. Look for a concrete trigger for each candidate finding. Check failure paths, permissions, concurrency, compatibility and tests. Use a safe reproduction when possible. Report severity, location, triggering input, consequence and the smallest correction. If no defect is established, say what remains untested.

For incoming feedback, restate the claim as a failing example. Check the affected version and rule out a conflicting requirement. Accept supported findings, explain rejected ones with evidence and surface unresolved behavior choices. Make only authorized corrections, one cause at a time. Re-run affected checks and report what changed.

For independent review, supply the contract, base and current artifacts, a specific uncertainty and a read-only brief. Avoid priming the verdict. Resolve competing opinions with a discriminating check. Do not start a chain of reviewers. Where a reader and an executable check could both answer, prefer the check.
