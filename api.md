# Local API contract

The API is single-operator and loopback by default. It is not a production account/authentication service. All paths are relative to the same origin that serves the frontend.

| Method | Path | Result |
| --- | --- | --- |
| GET | `/api/health` | Health, version, paper-only execution mode |
| GET | `/api/session` | Current process operator token; cross-site browser fetch blocked |
| GET | `/api/state` | Current synthetic account, books, history, analytics and reader status |
| GET | `/api/events` | SSE stream of complete snapshots, normally every second; reconnect after stream closes |
| GET | `/api/audit` | Current session event count, head hash and chain validity |
| GET | `/api/export` | Current session journal CSV |
| GET | `/api/sessions` | Up to 50 saved session summaries |
| POST | `/api/command` | Apply an idempotent paper/account command |
| POST | `/api/live` | Start asynchronous public metadata/book lookup; no order submission |

## Commands

POST JSON with `X-Terminal-Token` and `Idempotency-Key` headers. Keys must be 8–128 characters. Origin must match Host when supplied. JSON bodies are limited to 16 KiB.

```json
{"action":"order","asset":"BTC","side":"UP","qty":5,"limit":0.55}
```

Supported actions: `run`, `pause`, `kill`, `step` (count 1–300 while paused), `speed` (value 1/10/60), `order`, `config` (values object while paused), `new_session`.

Order quantities are integer whole shares 1–500. Prices must be finite and strictly between 0 and 1. Limits include fee-aware notional and inventory checks. A successful order may be PARTIAL; its remaining quantity is cancelled. Decimal ledger values are serialized as numbers in UI snapshots, while persisted financial fields and journal payloads preserve decimal strings.

Success includes `ok`, `session`, `action` and `result`. Validation returns 422, invalid token/origin 403, unknown path 404, unexpected internal failure 500. A timeout or uncertain submission must be reconciled against the journal before issuing a fresh order key.

## Risk values

`max_order`, `max_exposure`, `loss_limit`, `order_size`, `min_edge`, `entry_edge`, `slippage`. Server-side bounds and cross-field checks are authoritative; see `Engine.command`.

## Public snapshot lookup

```json
{"slug":"exact-lowercase-market-slug"}
```

POST `/api/live` with the operator token. It returns 202 while fetching. Read `/api/state` → `live` for status. Only fixed provider origins are used; custom URLs are rejected. The result is separate from synthetic execution and expires after 15 seconds. No credentials, custom signing instructions or live orders are accepted.

## Founder-gated research endpoints

GET `/api/access` returns public capability/source metadata and the code digest. GET `/api/research` requires `X-Client-Key` and `X-Founder-Grant`. POST `/api/live` requires those headers plus the existing operator token; body is `{ "slug": "approved-slug", "reference_spot": false }`. POST `/api/research/stop` stops the approved observation.

A demo operator token alone cannot access research. Public snapshots replace live-reader fields with an approval-required empty state. Non-DEMO command mode requests and reserved `/api/mode`, `/api/execute`, `/api/orders/live` routes return 403. Live execution is not implemented.

The observer refreshes every 5 seconds; scopes/market/expiry/revocation/code digest are rechecked on every protected read and observation. The browser keeps research credentials only in the access dialog's memory.

## Binance and wallet access

POST `/api/binance/read` with `{}` requires operator token, client credential and founder grant with `binance.read`; it is independent of the Polymarket observer. POST `/api/live` accepts an optional `reference_binance: true`, requiring that scope. POST `/api/wallet/authorize` with `{ "address": "0x...", "chain_id": 56 }` requires `wallet.read` and an exact signed binding; it returns permission metadata only. No wallet transaction route exists.

## Performance and SSE changes

GET `/api/performance` requires `X-Terminal-Token` and returns public snapshot cache/build counters, bounded recent latency summaries, observer timing and the per-process 16-SSE-client cap. No authorization outcome or research quote is cached by this endpoint.

`/api/state` uses the shared serialized synthetic frame. `/api/events` sends an initial full state, wakes on committed revisions, and emits `: heartbeat` comments when unchanged; clients should ignore comments and reconnect normally when a stream ends. Streams over capacity return 503. Active frames still include the full state rather than a delta protocol.


## Market stream milestone — 30 November 2026

Founder-approved Polymarket WebSocket ingestion, initial two-book synchronization, Decimal deltas, freshness suppression and periodic resync are implemented. `polymarket.stream` is an additional signed scope; real execution remains disabled. `/api/live` accepts `stream: true`; stream mode uses independent comparison snapshots and 500ms browser refresh. See [streaming design and limits](docs/STREAMING.md). Local validation only; no CI or native/exchange certification.


## Recorded replay milestone — 30 November 2026

Signed `research.replay` scope now enables historical observation inspection, account/device/market isolation, frozen pagination and canonical page checksums. React controls support scrub/play/pause/clear and periodic approval checks. Research replay has no execution path and cannot alter paper balances. See [replay contract](docs/REPLAY.md). This is sampled observation replay, not a tick archive or a validated strategy backtest.


## Local recovery boundary — 30 November 2026

Encrypted backup/verify/restore is exposed only through `scripts/terminal_backup.py`, with interactive passphrase input. There is no browser/API endpoint that exports or replaces a database. Restored sessions retain state and orders but strategy startup is paused. See [recovery operations](docs/RECOVERY.md) and [actual restored app screenshots](evidence/RECOVERY_SCREENSHOTS.md).


## Multi-asset strategy and health checkpoint — 30 November 2026

Added a separate ten-asset synthetic spot lab, four causal fixed strategy rules, OHLCV interpretation, approved Binance symbol discovery/candle reads and an independent local paper-worker watchdog. Existing binary-wallet accounting remains BTC/ETH. Spot scopes bind exact symbols; live execution stays disabled. 188 Python and 16 JS tests/build pass; actual SOL, DOGE and health screenshots captured. See [strategy contract](docs/MULTIASSET_STRATEGIES.md), [screenshots](evidence/MULTIASSET_SCREENSHOTS.md) and [remaining complete-system scope](docs/COMPLETE_SYSTEM_ROADMAP.md). This is not trained AI or complete live global crypto coverage. CI not run.


## Owner runtime authorization and request guards — 30 November 2026

Official startup now requires an owner-pinned, signed deployment license and registered installation key; every request and open SSE checks activation. Revocation halts a running paper engine and clears the UI. Host/origin/rate/framing protections and container hardening added; network firewall/TLS files are review-only templates. Owner root remains unprovisioned. Source forks remain patchable; no absolute anti-copy or hardware-attestation claim. 211 local Python tests, 16 JS tests and build pass; CI not run. See [security operations and limits](docs/OWNER_SECURITY.md) and [actual revocation screenshots](evidence/SECURITY_SCREENSHOTS.md).

## Operator authentication update

`POST /api/operator/login` accepts `{ "password": "..." }` as bounded JSON after owner-license/origin/rate checks and returns an HttpOnly 30-minute session cookie plus the CSRF operator token. `POST /api/operator/logout` requires cookie and X-Terminal-Token, invalidates that session and clears the cookie. Every other `/api/` endpoint except `/api/health` requires the cookie; missing/expired credentials return 401. Existing research grants remain required. SSE emits `operator_locked` on session loss. See docs/AUDIT_REMEDIATION.md for trusted-proxy/TLS requirements.

## Exact frame archive

`POST /api/live` accepts optional `record_raw:true` only with `stream:true` and an additional exact-market `research.raw` grant. `POST /api/research/raw/runs` lists scoped recording runs; `POST /api/research/raw/verify` reconstructs a closed run by run_id. Both require operator session/token and exact-market polymarket.read/research.raw/research.replay scopes, with post-work revocation checks. See docs/RAW_RECORDING.md for limits and payloads.

## Observed paper account API

`POST /api/research/paper` supports create/state/order with exact slug, returned paper account ID, operator session/token and separate research.paper + polymarket.read approval. Orders additionally require Idempotency-Key and exact side/outcome/qty/limit fields; modes other than PAPER are refused. Latest fresh observed data is selected on the server. See docs/OBSERVED_PAPER.md for payloads and matching limitations.

## Automatic virtual strategy API

POST /api/research/strategy supports PAPER-only start/state/pause, with exact slug and observed account ID. Start/state require research.strategy + research.paper + polymarket.read; pause remains available to a licensed authenticated operator. Manual orders are refused while the job owns the account. HTTPS-required requests return 426 on untrusted/plain transport. Real TLS and trusted HTTPS proxy connections get Secure cookies and HSTS. See docs/AUTO_PAPER_TLS.md.

## Signed checkpoints are offline only

No network signing/restore API was added. Use scripts/audit_checkpoint.py sign/verify and optional signed guards on scripts/terminal_backup.py restore. The application never receives the owner signing key. Existing HTTP capabilities and real-execution restrictions remain separate.

## Historical rule evaluation

POST /api/lab/evaluate accepts a synthetic teaching asset with operator authorization. POST /api/research/evaluate accepts an approved symbol/interval and requires exact-symbol binance.candles and research.evaluate grants, rechecked before source work and publication. Both return historical-only reports and cannot activate execution. See docs/STRATEGY_EVALUATION.md.

## Evaluation history

Approved POST /api/research/evaluate now returns a saved recording ID/metadata. POST /api/research/evaluations supports list/load/verify by exact symbol and saved ID with existing exact-symbol candle/evaluation permissions. No client-report save/delete route was added. See docs/EVALUATION_ARCHIVE.md.

## Approved observation queue

POST /api/research/rotation supports start(markets), state and pause; exact queued-market read/rotation grants are required for start/status. GET /api/research/rotation returns scoped status. GET /api/research/paper and /api/research/strategy accept slug/account identifiers for protected read-only state; credentials remain headers. Manual observer changes are refused while rotation is active. No real execution or strategy auto-arming is added.


## Quote-quality gate · 1 December 2026
/api/research includes data_quality with per-outcome age, pair skew, limits and reason codes. Shared deterministic assessor blocks snapshot paper matching for stale/future/invalid timestamps, mismatched identity, crossed quotes and >3s pair skew. Automatic strategy pauses retaining inventory. No new feed, network request or real execution. Code-bound approvals/licenses require renewal. See docs/DATA_QUALITY.md.
