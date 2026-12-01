# From research implementation to a real-money system

These gates are incomplete unless explicitly marked implemented below. No fixed completion date is asserted before live connectivity and account constraints are established.

| Gate | Required work | Acceptance evidence | Current state |
| --- | --- | --- | --- |
| 1. Visual baseline | Render the app at the source's 1080×approximately 1360 dashboard content size; compare full view plus zoomed wallet, trade rows and torus. Correct grid proportions, text, colours and timings. Test 393px mobile layout separately. | Screenshots, measured comparison, browser console and primary-action checks; no P0/P1/P2 mismatches. | Desktop runtime/screenshots verified; full reference comparison and mobile QA still open. |
| 2. Live observation | Confirm authorized service and deployment region; discover exact BTC/ETH 5-minute markets by metadata; retain condition/token mapping, outcome order, start/end times and source oracle. Connect book stream with sequence/reconnect/resync. | ≥24 hours of gap/staleness logs, verified token mapping, clock-skew measurements, archived raw feed. | Approved HTTP and WebSocket observers implemented; sustained public-feed connectivity and raw archive remain unverified. |
| 3. Recorded replay | Persist normalized and raw feed with exchange and receive timestamps; replay with identical decision ordering. | Repeatable ledger/event digest for an identical recorded dataset, no lookahead. | Synthetic scenario and sampled scoped observation replay implemented; raw tick replay/strategy equivalence still open. |
| 4. Execution realism | Mirror exact protocol fee rules/rounding and share deductions, tick/min-size, queue priority, latency, order reject/retry semantics, cancellation and fills. Avoid counting repeated snapshot depth as fresh executable liquidity. | Reconcile simulated fills and fees against authorized venue executions or sandbox, explain divergences. | Depth, partial, slippage and cash-equivalent fee model implemented for paper scenario; real matching not certified. |
| 5. Fair value | Select an independent spot source aligned to the actual resolution rule; estimate volatility and probability with walk-forward training and time-separated validation. Include calibration, out-of-sample losses and regime stress tests. | Prediction calibration/Brier score and comparison against naive baselines; adverse-selection assessment. | Synthetic GBM assumption only. No trained model or validated alpha. |
| 6. Signed order lifecycle | Separate service for signer; authenticated session; idempotent intent → signed → sent → acknowledged → partial/filled/cancelled/rejected. Reconcile ambiguous submits by exchange order ID before retrying. | Fault injection, dropped-ack tests, duplicate prevention, restart recovery, reconciled balances and inventory. | No live signer/order-submission route. |
| 7. Real settlement | Distinguish close, oracle proposal, resolution/dispute, redemption and collateral receipt. Never pay from a spot-price guess. | Venue/on-chain resolution and payout reconciliation; delayed/disputed/void cases. | Synthetic round payout only. |
| 8. Operational risk | Independent watchdog, capital caps, drawdown/residual/market concentration, feed-stale halt, daily accounting boundary, alerts and emergency cancel/reconciliation. Define whether a kill freezes hedges or only new first legs. | Connectivity failure / clock drift / service restart drills and signed operating checklist. | Paper order/exposure/loss caps, kill, stale validation, paused startup implemented. |
| 9. Access and persistence | Production identity/roles, HTTPS, secure cookies, CSRF, secret manager, migrations, DB locking strategy, encrypted backups/restore and reliable monitoring. | Access tests and successful restore drill; no public unauthenticated operator endpoints. | Loopback controls plus encrypted local backup/restore and all-session startup checks/drill implemented; production identity, offsite retention, monitoring and platform certification remain open. |
| 10. Controlled release | Complete exchange/account/region prerequisites; owner funds account and authorizes final operations; run observation → shadow → paper-on-live-data → tightly limited live trial. | Owner-reviewed evidence and balance reconciliation, no unresolved critical defects. | Not started. No live account linked. |

## Suggested service boundaries when scaling

The current program deliberately uses one local writer so ledger and state mutations are atomic. Split into feed ingestion, normalized book store, strategy service, independent risk gate, signing/execution adapter, reconciliation/settlement worker, audit journal and frontend gateway only when operational requirements justify the extra failure modes.

Each event should carry: immutable event ID, correlation/intent ID, market/condition/token IDs, venue/receive timestamps, source sequence/version, fee schedule version, model version and provenance. Current synthetic ledger includes market, tick, execution cost/fee/levels and journal linkage; live event metadata is not yet implemented.

## Needed from the owner before deployment

Choose the operating system/hosting environment and intended data source; confirm whether the target is research/paper-only or eventual own-account execution. Live execution later needs the owner's authorized account and supported signing method, supplied through an appropriate secrets mechanism—not pasted into frontend fields or chat logs. These choices do not block reviewing/running the enclosed synthetic implementation.

## Latest audit remediation

Single-operator password sessions and synthetic journal-to-state accounting reconciliation are now implemented and locally regression-tested. These advance gate 9 but do not close production identity/RBAC, offsite operations, host/TLS certification or any live-execution/model/native gate. See [remediation status](AUDIT_REMEDIATION.md).

## Exact-frame diagnostic checkpoint

Gate 3 advances with opt-in accepted WebSocket-frame recording and deterministic historical book reconstruction. Quotas restrict diagnostic run size; HTTP raw recording, source-sequence completeness, strategy-equivalent replay and sustained live-feed certification remain open. See [scope and runtime proof](RAW_RECORDING.md).

## Manual observed-paper checkpoint

An independent virtual account now consumes fresh approved observed books for manual BUY/SELL with depth/idempotency/risk guards and all-history accounting checks. This advances a part of gates 4/9/10; automated pair-ladder shadow execution, venue-certified matching/fees, sustained live data, real settlement and live authorization remain open. See [scope](OBSERVED_PAPER.md).

## Controlled automatic-paper / local TLS checkpoint

Explicit virtual pair-cost entry/hedging on approved observations and direct mutual TLS are now implemented with local tests/proof. These advance parts of gates 4/8/9/10. Sustained public-feed testing, fully realistic venue execution, automatic rotation/resolution, validated models, production host certification and live trial remain open. See [details](AUTO_PAPER_TLS.md).

## Signed backup checkpoint milestone

Optional offline owner signatures and independently pinned guarded restore now advance gate 9. Actual off-host immutable retention, owner key custody/rotation operations and production deployment certification remain open. See [scope](SIGNED_CHECKPOINTS.md).

## Historical rule-evaluation milestone

Spot rule selection now has rolling out-of-sample windows, baseline/friction/drawdown reporting and future-perturbation tests. This does not close gate 5: calibrated probability models, long real datasets, independent confirmation and binary-strategy validation remain open. See [scope](STRATEGY_EVALUATION.md).

## Approved observation rotation

Exact-market read-only queue transition now advances part of gates 2/8/10, with virtual inventory preserved and no automatic strategy promotion. This does not certify real venue rollover, source connectivity, settlement or production capital operations. See [scope](MARKET_ROTATION.md).

## Current evidence clarification · 1 December 2026

The table above contains original gate definitions and historical baseline states. Subsequent milestones implemented bounded raw accepted-WS frame recording/book replay, observed-data virtual matching and explicitly armed paper automation, local mTLS and signed backup checkpoints, plus saved historical fixed-rule evaluations. These are locally tested implementations, not completed external production gates. docs/BUYER_ACCEPTANCE.md is the current buyer handover boundary; sustained real-feed operation, independent assessment, native clients, real orders/settlement and production owner provisioning remain open.
