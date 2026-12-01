> Historical draft notes. Current local verification and remaining integration limits are documented in docs/AGENTIC_VERIFICATION.md.

# Historical agent-paper recovery review — UNTESTED

Prepared by Mosin Liyakat Shaikh · 1 December 2026.

Static review found two draft recovery gaps: the original bridge required current fresh observations even to read an old committed fill, and it trusted an idempotency-response cache without matching the returned fill to reconciled event history. This branch adds decision-ID recovery and cached-response/journal comparison. It does not change verified main.

AgentPaperBridge.recover requires current founder read/paper/strategy approval, operator guard, exact market, actual owner-bound virtual account and exact decision ID. DecisionCoordinator.find_decision reads only that owner/device/account stream, verifies its local chain and rejects ambiguous matches. No new fill is attempted: the recovery method never calls paper.order, starts a worker or uses current quote freshness.

A committed response must match the deterministic intent's account, outcome, side, source observation, requested/filled quantity and price limit, then match exactly one existing reconciled event payload. A changed response cache is rejected even if account state and event journal remain valid. Missing paper-command record returns UNFILLED_INTENT and requires manual review; it does not automatically resubmit. Fresh-step execution keeps all prior risk/freshness/authorization checks. Historical flags prevent describing an old fill as a new trade. Current holdings may differ from historical entry; the result is not an instruction to hedge or exit.

This review adds six proposed tests (36 total agent test definitions): stale-quote read-only recovery, changed cache, unfilled intent, unknown decision, revoked approval and wrong virtual account. No execution environment is available: tests, syntax and runtime remain UNRUN. No new passing counts, screenshots or 3-minute video exist. Existing main's 409 Python / 20 JS results remain historical to main, not validation of this draft.

Limitations: no OS sandbox or independently signed journal; coherent DB rewrites/rollback are outside this local checksum proof. Source observations, account schema and limits remain prototype scope. No new HTTP route, authenticated UI, arming supervisor, automatic hedge/exit, real-money signer or venue reconciliation is implemented. The current change resolves the earlier fresh-observation restriction only for explicit read-only recovery; it does not complete the autonomous lifecycle.

Next release gate is actual execution of all agent tests and full existing suites, real-grant/operator/deployment fault drills and clean-source acceptance. Policy code must be bound into authority digests before any main integration. Then capture real rendered paper-trading screenshots and continuous 3-minute demo, and deliver source/evidence ZIP together. Do not substitute generated media. CI remains prohibited and actual real-money activation still requires explicit owner permission.

As-is estimate for verified main stays ₹2–5 lakh, low-to-medium confidence; no premium is claimed for these untested draft changes.
