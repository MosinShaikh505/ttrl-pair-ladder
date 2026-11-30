# Observed-data paper accounts — 1 December 2026

## What is implemented

An independent virtual account can simulate manual BUY and SELL requests against the latest approved market snapshot already recorded by the research observer. It starts with 10,000 virtual cash units. The original BTC/ETH synthetic scenario, its accounts, events and idempotency records remain separate. No exchange order endpoint, account key, wallet signing method, transfer or real-money mode is used by this component.

This is a manual paper execution primitive. It does not yet automatically run the pair-ladder strategy on real data, validate a predictive model, certify venue matching or demonstrate profitable alpha. The integration evidence uses mocked provider responses through the real observer and real local HTTP routes; it is not proof of public-exchange connectivity.

## Owner permission and API

The offline founder issuer adds `--paper`, granting `research.paper` in addition to exact-market `polymarket.read`. Existing owner deployment approval, operator cookie/CSRF token and registered client credential are independently required. Old grants are invalidated by the changed code digest. Paper authorization cannot promote financial execution.

`POST /api/research/paper` accepts:

- `{ "action": "create", "slug": "exact-approved-market" }`: create/reopen the unique virtual account for that account/device/market. There is no reset button that deletes losses/history.
- `{ "action": "state", "slug": "...", "account": "returned-paper-account-id" }`: return reconciled virtual cash, fees, realized result, inventory and latest 30 fills.
- `{ "action": "order", "slug": "...", "account": "...", "order": { "side": "BUY", "outcome": "exact-provider-label", "qty": 5, "limit": 0.6 } }`, with `Idempotency-Key`: simulate a fill. SELL requires existing inventory. Whole-share requested size is 1–500; available depth can result in fractional partial fills at six-decimal quantity precision. No short positions are allowed.

A `mode` value other than PAPER is refused. The UI puts these controls inside the approved data-source panel, visibly separate from the synthetic terminal. It retains an order's idempotency key across an indeterminate initial network response and displays the independent virtual account, basis and journal status. Research expiry/revocation and operator-session loss remove the protected panel.

## Freshness, matching and risk assumptions

The server chooses the latest recorded observation for the same owner account/device/exact slug; the client cannot supply a price, raw snapshot or cherry-pick a historical observation ID. The receive timestamp and both mapped token books must be within 15 seconds (maximum two seconds future skew). Metadata must explicitly indicate active, not closed and accepting orders, include a condition ID and a timezone-aware future end time. Empty, crossed, unsorted, duplicate or mismatched books are refused. An account cannot be rebound to another condition after its first fill.

Fills walk the current asks for BUY or bids for SELL within the requested limit. Consumption is tracked by condition, token, source timestamp, side and price, so inserting the same upstream snapshot into multiple DB observations does not replenish executable virtual depth. Updated source timestamps are treated as new snapshot liquidity; this is an assumption, not queue-priority, actual trade or cancellation reconciliation. The same timestamp guard covers the source's permitted future skew. Quantities too small to produce a positive six-decimal cash notional are refused.

The illustrative fee is `quantity * price * (1-price) * 0.01`, cash-rounded at six decimals per consumed level. It is NOT the venue's certified fee schedule. BUY basis includes fees; SELL realized result deducts allocated basis and sell fees. Requested orders are bounded by 50 virtual notional including fees; new BUY exposure is bounded by 500 cost units. A pre-buy liquidation estimate below initial capital minus 200 blocks new buys while permitting inventory reductions. Liquidation marking uses available unconsumed bids and gives zero value to depth shortfalls. These controls are educational fixed assumptions, not an independent live risk engine or guaranteed maximum loss.

There is no automatic market-end payout, guessed spot-price settlement or redemption. After a market ends, order simulation stops and inventory remains unresolved until an official settlement workflow is implemented. No expected payout is added to cash.

## Persistence and integrity

Separate SQLite tables hold observed-paper accounts, FILL journals and idempotency responses. State, event and response are committed atomically under the existing single-writer engine lock. Approval is checked again before commit; errors roll back without modifying account cash or inventory. Repeated identical keys return the earlier fill; conflicting payloads are refused.

Account reads and writes reconstruct balances, basis, inventory, fee totals and consumption from the complete local journal and compare stored state. Startup and encrypted backup/restore verification also reconcile every observed-paper account. The local hash chain is unsigned; an administrator rewriting both state and all event hashes can forge history. This is not external attestation or exchange balance reconciliation.

Capacity limits: 100 virtual accounts, 10,000 fills/account, 2,000 recent consumption entries/account and 8 MiB of aggregate event payloads. SQLite state, commands, indexes and WAL add overhead beyond that payload quota; the existing 128 MiB backup snapshot limit still applies to the whole database. No automatic destructive pruning is performed.

## Local evidence and remaining gates

278 Python and 16 JavaScript tests pass locally, and the production build passes. See [machine-readable HTTP drill](../evidence/observed-paper-proof.json) and [fresh local results](../evidence/observed-paper-local-tests.txt). The drill uses disposable authority/operator credentials, mocked Gamma/CLOB responses and real local HTTP login/research/paper routes. It verifies BUY, SELL, exactly-once retry, journal reconciliation and unchanged synthetic cash/events. It transmits zero real orders and uses no public exchange account. All temporary credentials are discarded; none are published.

Public-feed burn-in, source-identity attestation, certified venue fees/rounding/queue semantics, automated strategy replay, outcome resolution, native platform builds and production deployment remain open. No new rendered UI screenshot is claimed: the browser-to-environment preview connection was unavailable at the earlier checkpoint. Earlier screenshots document their original revisions only. CI/GitHub Actions were not run.

## Follow-up: explicit automatic paper mode

The manual primitives above now also support a separately approved, stopped-by-default pair-cost strategy worker. This supersedes the earlier statement that no automatic strategy is implemented, but does not close venue certification, fair-value modeling, source burn-in, market rotation or settlement gates. See [AUTO_PAPER_TLS.md](AUTO_PAPER_TLS.md).
