# Approved observation market rotation — 1 December 2026

## Delivered boundary

An explicitly armed, process-local queue can observe 1–10 distinct exact market slugs from the founder's approved list. It waits for future start metadata, skips expired/closed candidates, observes an eligible market and advances when its reviewed end time is reached. The queue is finite: exhaustion stops the queue and clears its current observer. No guess at a next slug or unapproved market discovery is performed.

Rotation changes **observation only**. It pauses the paper strategy before changing markets, retains every existing virtual account/cash/inventory/journal, creates no account/capital itself and never arms the next strategy. A new virtual account or automated strategy requires its normal separate permissions and explicit operator action. Market end does not fabricate a payout, redeem shares, erase residual risk or transfer funds into the next market.

A market's validated condition/end identity is retained for the connection. Changed identity/end, stale current books, an unexpected observer, missing metadata, provider blocks, expired/revoked approvals or loss of the operator/deployment guard cause a safety pause. A normal closing-book error may advance only after the known market end, while a stopped observer from an access/rate denial pauses the queue. A provider-access failure is not worked around by trying the next market. A connecting observer gets up to 20 seconds to become ready. Only one bounded metadata request is performed per tick, with at least five seconds between retries of a future-not-yet-open candidate. Existing provider timeouts apply.

## Explicit approval and controls

The founder issuer adds --rotate for research.rotate; polymarket.read is independently required for **every** queued exact slug. The existing owner deployment approval, operator session and registered client identity also apply. Example issuance adds multiple --market exact-slug options plus --rotate, using the existing offline owner-key process. Source changes require fresh deployment/research approvals.

POST /api/research/rotation supports:

- `{ "action": "start", "markets": ["approved-market-a", "approved-market-b"] }`: arm the finite queue after the current paper strategy is paused. Any existing observer must belong to the same account/device and is stopped before this explicit queue takes control.
- `{ "action": "state" }`: return only the matching principal's approved queue/status and last 30 in-memory reasons. Credentials/callbacks are never returned.
- `{ "action": "pause" }`: a licensed authenticated operator can stop queue transitions and pause paper strategy. The existing read-only observer may remain until STOP OBSERVATION is used; pausing does not silently transfer or settle anything.

Modes other than RESEARCH_READ_ONLY are refused. GET /api/research/rotation provides authenticated scoped status. Manual /api/live changes are refused while the queue owns observation. STOP OBSERVATION, logout, license failure and shutdown pause rotation/paper strategy; restart does not auto-resume a queue. No schedule or credential is persisted for automatic rearming.

The approved research panel now shows an exact-market checkbox queue, ARM OBSERVATION QUEUE, pause and status controls. Selection order is queue order (maximum 10). The observed-paper panel follows the currently observed slug and resets its visible account controls on a market change; older accounts remain available as historical data and are never erased.

## Status polling correction

Read-only GET endpoints were added for observed-paper and strategy state, with account/slug IDs as query fields and credentials in headers. The automatic-paper UI now polls these GET routes rather than repeatedly consuming POST command tokens. Duplicate query fields are rejected. Permission/session/deployment checks remain on each read; no authorization result is cached. Rotation status polling also uses GET. This does not change order-command rate limits or enable cross-origin reads.

## Verification and limitations

365 Python tests, 16 JavaScript tests and the production build pass locally. Tests cover approved selection, market-end transition with actual unresolved virtual shares retained, future openings, expired skips, scope failure, malformed/duplicate queues, cancellation during metadata I/O, guard loss, blocked providers, pause-before-arm, restart and credential non-disclosure. See [local output](../evidence/rotation-local-tests.txt).

The [local HTTP drill](../evidence/rotation-drill-proof.json) uses disposable authorities, mocked provider data and a simulated rollover clock. It fills one old-market virtual position, advances to the next approved observation, checks the entire old virtual account is unchanged, confirms no new account or automatic strategy was created, and exhausts the queue. The synthetic engine remains unchanged. This is not sustained public-feed connectivity, real-time venue rollover certification or official settlement evidence.

The process-local queue/event list is not a durable signed control ledger. Independent source attestation, actual production deployment, long-running venue tests, automatic outcome reconciliation and account-wide capital allocation remain open. The current queue uses default read-only HTTP observations, not automatic carrying-forward of raw/stream/comparison scopes. New rendered UI screenshots were not captured; earlier screenshots remain historical. No CI or real orders were run.

## Suggested next work

1. Founder approval dashboard: readable scope/expiry/revocation controls, keeping the signing root off the application host.
2. Data-quality dashboard: explicit fresh/stale/gap/clock-skew states and sustained-feed evidence, without calling those states prediction confidence.
3. Decision explanations: persist the rule inputs and risk reasons for each virtual entry, hedge, hold and pause, linked to source observation and journal event.

These are proposals, not completed capabilities in this checkpoint. The immediate operational priority remains an owner-provisioned environment for legitimate sustained read-only feed tests; successful local mocked tests do not substitute for that evidence.
