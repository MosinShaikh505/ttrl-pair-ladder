> Historical draft notes. Current local verification and remaining integration limits are documented in docs/AGENTIC_VERIFICATION.md.

# Agentic auto-trader foundation — UNTESTED DEVELOPMENT BRANCH

Prepared by Mosin Liyakat Shaikh · 1 December 2026.

Owner direction: complete autonomous paper and real-money capabilities before EXE/APK/iOS packaging. Actual funds/orders require separate explicit activation. CI must not run.

This branch adds a pure multi-market PAPER entry planner and a proposal risk gate with 12 proposed tests. Workspace execution is unavailable: syntax, tests and integration have NOT been run. No new test-pass count, runtime screenshot or valuation premium is claimed. Main remains the last verified release.

The planner evaluates at most 50 candidate binary markets within an explicit allowed list, rejects stale/future/skewed quotes, inactive markets, entry cutoff, malformed prices, inadequate depth and inadequate cash/exposure/loss budget. It ranks eligible pair-cost entries deterministically and returns an input-bound decision ID and reason. Fixed illustrative fee: 1% of p*(1-p), not a venue-certified schedule. Shares per proposal hard capped at 5; order 50, exposure 500 and loss 200. Frozen policy cannot exceed these local hard caps.

The gate recalculates eligibility using current supplied snapshot/account/policy and rejects modified proposals. It is a second validation pass sharing policy functions, not a separately deployed independent risk service. The supplied account fields and allowlist are not authentication: a future coordinator must obtain these from reconciled server state and verified founder grants, never trust client-supplied values.

Not integrated: worker, endpoint/UI, durable decision journal, budget reservation across proposals, repeated-observation suppression, portfolio allocation, multi-account isolation at execution, entry/hedge/exit lifecycle, stop-loss/take-profit, live signer/order/cancel, exchange reconciliation and settlement. Decision IDs are content hashes, not durable idempotency by themselves. Balanced two-leg cost is only an entry heuristic: asynchronous fill risk remains. This is not an LLM/trained model, prediction system or complete autonomous trader.

Integration sequence:
1. Review and run these tests plus existing full suite.
2. Add owner-scoped paper coordinator using server-loaded snapshots/accounts and durable observation/decision keys; reject manual conflicts.
3. Retain existing ObservedPaper commit-time authorization, quality, depth, consumed-liquidity, idempotency and accounting checks. Agent proposals cannot bypass them.
4. Add explicitly bounded hedge/exit behavior, drawdown supervisor and fault/restart/revocation runtime drills.
5. Only then add isolated testnet execution adapters, ambiguous-order reconciliation and separately activated capped live execution.
6. Native clients last.

No signing keys/credentials are added. No existing policy file, strategy digest, license or main worker is changed. Before release: include all executable policy in the code-bound authority digest, regenerate source manifest, run clean-source acceptance, archive actual proof and renew approvals where required.

As-is estimate for last verified main remains ₹2–5 lakh, low-to-medium confidence. An untested development branch adds no claimed sale premium.
