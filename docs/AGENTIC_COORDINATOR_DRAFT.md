> Historical draft notes. Current local verification and remaining integration limits are documented in docs/AGENTIC_VERIFICATION.md.

# Durable agent decision coordinator — UNTESTED DEVELOPMENT BRANCH

Prepared by Mosin Liyakat Shaikh · 1 December 2026.

Adds backend/agentic_coordinator.py and ten proposed tests on top of the initial 12-test planner draft. No execution environment is available: NONE of these new tests have been run. Previous main's 409 Python / 20 JS results do not certify this branch. Main, existing automatic paper strategy and all live-execution locks remain unchanged.

The coordinator persists PAPER entry proposals or HOLD decisions in its own SQLite journal. It never submits paper or real orders, starts a worker/server, accesses exchange APIs or changes an existing terminal account. An operator-supplied guard and founder policy must approve read/paper/strategy scopes for every candidate before and immediately before committing. Principal identity is derived from the policy, not caller account/device labels. Caller-supplied credentials remain transient and are not stored.

A scope-bound batch key deduplicates identical observations across calls/restart. Changed snapshot/account/policy inputs under the same batch fail. A separate selected-market/snapshot reservation prevents another batch containing that same selected snapshot from proposing it again. Expired proposal replay fails current risk validation. Separate owner/device streams have separate chains. A 10,000-record limit, 64 KiB request bound and 16 KiB stored decision verification bound limit local storage behavior. SQLite transactions serialize commits; checksum chains detect partial/state-only modification, not coherent administrator rewrites or deletion/rollback of whole valid histories. No externally signed anchor or truncation proof is implemented.

Input account values and quotes MUST eventually be loaded by a trusted server coordinator from reconciled accounts/observations; the internal method is not an authentication boundary and cannot be exposed directly to client input. The prototype risk account is a supplied portfolio budget: actual per-market virtual-account aggregation and mapping are NOT implemented. Reservations deduplicate proposals only, not exchange executions or committed capital. No fills can occur from this module.

Remaining integration: locally review/test both drafts, add server-loaded account/snapshot conversion, code-bound founder approval digest, execution-status journal and atomic handoff to ObservedPaper; retain commit-time authorization, idempotency, depth-consumption and accounting checks. Then add hedge/exit lifecycle, risk supervisor, fault/restart/revocation proofs and paper runtime UI. Live signing, order acknowledgement/reconciliation/settlement remain separately unimplemented and owner activation remains required. EXE/APK/iOS remain last.

Tests use a unit stub policy, not real founder signatures; real-grant/operator/deployment runtime evidence is still required. No current runtime screenshot or new passed-test count is claimed. CI was not run. The last verified main estimate remains ₹2–5 lakh, low-to-medium confidence; untested draft code adds no claimed valuation premium.
