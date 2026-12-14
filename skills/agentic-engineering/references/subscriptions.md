# Budget decisions

Default to standard for a $20-class plan or unknown entitlement. The [capacity table](coordination.md) caps simultaneous helpers across the whole task. Use the lowest applicable limit. A host may have less capacity. An explicit economy request or near-limit warning overrides expanded mode. At exhaustion stop new work and preserve a handoff.

1. Reserve the cost of the final integrated check before considering parallel work. If it cannot fit, reduce scope with the user or record the missing evidence.
2. Expand only on explicit opt-in with headroom. Record each additional independent output and why fewer owners would be inadequate. A larger context window alone gives no reason to expand.
3. On a downgrade freeze new launches. Reconcile live handles and uncertain effects before releasing slots. Finish or safely stop optional work within permissions. Never erase reservations to satisfy a new cap.
4. When measurement is requested, read available subscription meters before and after in the same window. Record provider, plan, window, unit and observed change locally. Treat resets, concurrent unrelated activity, hidden meters or incomparable units as unknown. Never enable extra usage.

Compare verified outcomes per unit of observed usage within the same plan. For zero or unknown usage report the raw counts only. Give correctness priority over throughput.

## Optional relative budget

When useful, set a separate live worker weight ceiling with scheduler `--budget N`. Lightweight work costs one scheduling unit. Engineering work costs three at ordinary effort, four at high, five at extra high or above. These are experimental relative weights. They cannot represent provider usage or predict remaining quota. Omit the flag for tier limits alone. A lower budget prevents new reservations without terminating current work. Never launch paid fallbacks.

At each actual dispatch opportunity persist the scheduler's aging values on eligible waiting tasks. After three missed opportunities, consider older work first while still respecting dependencies and resource locks. Avoid repeated polling to advance age. When the shared cap is tight reserve the next free slot for a waiting critical engineering task before refilling optional scouting.
