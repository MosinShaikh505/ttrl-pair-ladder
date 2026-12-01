> Historical draft notes. Current local verification and remaining integration limits are documented in docs/AGENTIC_VERIFICATION.md.

# Agent PAPER entry handoff — UNTESTED DEVELOPMENT BRANCH

Prepared by Mosin Liyakat Shaikh · 1 December 2026.

This step adds an explicit single-step paper-entry bridge and eight proposed tests on top of the planner/coordinator drafts (30 proposed tests in total). Workspace remains unavailable: no new tests, syntax checks or runtime drills have run. Do not use previous main's 409/20 passing tests as evidence for this branch. No main route, worker, UI, live signer or actual order gateway is activated. CI was not run.

The bridge loads an owner-scoped virtual account and its latest approved observation from ObservedPaper under the single-writer lock. It constructs normalized quote/depth input from server records, subtracts previously consumed top-level liquidity, derives cash/cost exposure and realized-PnL budget, and binds coordinator streams to the specific virtual account. It rejects an active legacy strategy and unbalanced/unexpected inventory before a fresh entry. Explicit guard callback must enforce operator session/license/stop state; the bridge has no independently persisted kill/daily-risk supervisor.

A durable proposal precedes the fill attempt. The existing ObservedPaper order method uses a deterministic virtual-account/decision idempotency key. Failed pre-commit attempts may retry the same still-eligible intent; a committed fill with lost local response can be read back without a second fill while the same current observation is available. Source/account/approval/risk are rechecked before a new virtual fill. Partial fills retain actual inventory and require manual review. Coordinator journal and paper account are separate SQLite databases: no cross-database atomic commit is claimed. The idempotent paper-command journal is the recovery authority for committed fills.

The recovery path requires the same current, fresh snapshot because it starts from ObservedPaper.book. Recovery across changed/expired observations is NOT implemented and must remain blocked pending an explicit unresolved-intent review API. A new observation after an unbalanced entry cannot start another entry. This prevents claiming a complete autonomous trade lifecycle: hedge/exit/unwind/stop-loss logic, order-status journal and full restart recovery remain missing.

Planner daily_pnl is populated from realized virtual-account PnL for this prototype. It is NOT a daily accounting boundary or portfolio drawdown measurement. Existing ObservedPaper independently rechecks liquidation-based loss, exposure, cash, depth and idempotency at matching. The proposal gate shares planner logic and is not a separate risk service. Multi-market scanning/ranking exists only in the pure planner; this bridge processes one explicit server-bound market/account at a time.

Coordinator scope binding changed within this unreleased draft. Discard/migrate any prior experimental journal before testing: there is no production migration for earlier draft scopes. Existing unbound unit tests continue to use a None binding; bridge uses a verified 32-character virtual account ID. No credentials are persisted by the new journal.

Proposed tests use real AuthorityFixture grants plus local virtual-account fixtures. They cover first entry/replay, journal reopen, pre-fill failure, lost response after committed fill, guard rejection, unbalanced inventory, stale observation and legacy worker conflict. These are test definitions, NOT passing runtime evidence.

Before any release: run all 30 agent tests and existing suites; fix defects; bind executable policy into strategy_digest; add owner-approved server API/session/observer ownership guard and explicit arming; add fully reconciled hedge/exit state machine and crash/fault drills; regenerate source checksums and clean-source acceptance. Actual funds remain prohibited without separate owner activation. Native EXE/APK/iOS packaging remains last.

As-is estimate of last verified main remains ₹2–5 lakh, low-to-medium confidence. This untested bridge adds no claimed sale premium or independent-certification claim.
