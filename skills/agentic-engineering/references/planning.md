# From a request to an engineering decision

## Discover the requirement

Identify who encounters the problem and what they need to accomplish. Follow a concrete example through the current system and collect a counterexample that already works. Separate stated constraints, observed facts and proposed defaults. For a greenfield project use a sample input and expected outcome. Ask only about choices that affect the outcome or authority.

## Explore the design

Describe two viable approaches when there is a real tradeoff. Include the smallest compatible change. Compare failure behavior, state ownership, security boundaries, migration cost and reversibility. Explain what evidence would change the recommendation. For an uncertain interaction, first walk through a text example with the user. Time-box an authorized spike and keep its results separate from production changes.

## Plan execution

Order slices by dependency. For each give the input, affected boundary, owner, observable acceptance check, preserved behavior and recovery point. Settle shared interfaces before splitting. Prefer a thin end-to-end change over several layers of unexercised code. Include rollout and rollback when changing stored data or public contracts.

Example: An omitted page size should default to 20. First prove the current behavior for explicit zero. Define absent versus null with the caller, update parsing and exercise both cases through the public endpoint. Keep the previous API contract available for rollback.

Return the plan in chat unless a file is requested or authorized. A design discussion conveys no authority to edit.
