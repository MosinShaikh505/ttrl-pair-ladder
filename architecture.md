# Architecture

Status: implemented local research system; live execution and visual acceptance remain open. Owner: Mosin Liyakat Shaikh / T TECHNOLOGY RESEARCH LAB.

## Runtime boundaries

The system uses React for the terminal and Python's standard library for HTTP, event streaming, deterministic simulation and SQLite persistence. There are no Python package dependencies. One engine instance owns one database connection and serializes mutations with an RLock. This is a single-process, single-operator design.

```mermaid
flowchart TD
  UI["React terminal"] --> API["HTTP commands and SSE snapshots"]
  API --> Engine["Single-writer paper engine"]
  Engine --> Risk["Limits and validated book depth"]
  Risk --> Ledger["Decimal portfolio and SQLite journal"]
  Feed["Seeded BTC and ETH scenario"] --> Engine
  Ledger --> API
  API --> Reader["Separate public-data reader"]
  Reader --> Venue["Gamma metadata and CLOB snapshots"]
```

The public-data reader is separate from the paper feed. It has no order submission, wallet key, collateral transfer or redemption capability. A failed book request never becomes a synthetic quote labelled live.

## Components

| Module | Responsibility | Important invariant |
| --- | --- | --- |
| `backend/market.py` | Decimal helpers, paper fee formula, validated book object, seeded scenario and read-only venue adapter | Known source and timestamp; finite prices; sorted non-crossed books |
| `backend/engine.py` | Commands, strategy, risk, depth walk, cash, positions, settlement, analytics and journal | State and journal mutations serialize and commit together |
| `backend/server.py` | Local HTTP API, static bundle, operator token and SSE | Default loopback binding; no remote production identity claims |
| `src/App.jsx` | Terminal panels, controls, dialogs and provenance labels | No independent or preloaded profit values |
| `src/charts.jsx` | Sample-derived plots and torus visualization | Decorative geometry is not a trained model |
| `scripts/verify_journal.py` | Exported journal linkage validation | Local hash linkage only; no external signature |

## Command transaction

1. Validate the idempotency key and look for an earlier response globally across sessions.
2. Retain a rollback copy of the in-memory state.
3. Validate the command and risk parameters before touching liquidity or cash.
4. Apply fills or state changes; append event records with previous-hash linkage.
5. Persist the resulting session and command response in the same SQLite transaction.
6. Commit and return. On an exception, roll back SQLite and restore the in-memory snapshot.

Retrying an accepted key with the same command returns its original response. Reusing the key for a different payload rejects. The frontend does not automatically retry uncertain order submissions; the operator should inspect the journal.

## Clock and execution

One tick equals one synthetic second. The worker advances 1, 10 or 60 ticks per wall-clock iteration while running. Manual step advances time without running the entry strategy. Every 300 ticks, positions in the previous round resolve against the scenario's own closing price. Real oracle settlement is not implemented.

A paper buy walks ask levels up to the smaller of the explicit limit and best ask plus slippage allowance. Per-level available depth is reduced by prior fills within that tick. Unfilled quantity is cancelled. The scenario replenishes books on a later tick; this is a simulation assumption, not exchange queue modeling.

## Valuation

Cash and costs use Decimal and six decimal places. Paired quantity is `min(UP, DOWN)`. Complete sets are marked at their assumed $1 payout. Excess quantity is marked against visible bid-depth proceeds after paper fees; quantity beyond depth is valued at zero. Realized P&L is posted at synthetic settlement, with fees already included in cost.

## Persistence and recovery

See [database.md](database.md). Startup reloads the most recently created session and pauses strategy execution. New sessions preserve old records. The database is excluded from git. SQLite backup/restore and operational monitoring for a deployed multi-user system are not configured.

## Scaling boundary

A production feed recorder, signer, exchange order manager and resolution reconciler must be separate, explicit additions. They must not be inferred from the current reader. See [docs/PRODUCTION_GATES.md](docs/PRODUCTION_GATES.md) for acceptance evidence before those features are labelled complete.

## Founder permission and observation services

`backend/access.py` verifies Ed25519 grants using a founder-controlled public trust file and a registered client credential hash. The server never issues grants. The private signing key exists only in the founder CLI's external encrypted file. Source-code changes invalidate earlier grants.

`backend/research.py` owns one permission-gated observer, independently of synthetic execution. It revalidates approval before network requests and before publishing/recording a result. Accepted observations enter `research_observations`; raw credentials do not. `/api/state` and SSE expose no research quotes. `/api/research` requires fresh authorization. Revocation distribution, hardware-bound device proofs and multi-tenant deployment remain open.

See `docs/FOUNDER_ACCESS.md` and `docs/DATA_SOURCES.md`.

## Binance / Trust Wallet checkpoint

`backend/exchanges.py` supplies public USDT-denominated trade snapshots. `backend/wallet.py` authorizes exact wallet bindings without providing a signing or RPC relay route. `src/trustWallet.mjs` implements a six-method read-only provider allowlist; its results remain client-provider-reported and outside portfolio accounting.

## Shared public snapshots and bounded reads

`backend/performance.py` caches serialized synthetic state against engine revision, SQLite total_changes and data_version. On a miss, full snapshot accounting and journal verification still run. Cached bytes are immutable and contain no research quotes. Public capability metadata and protected grant checks are fresh. Engine persistence notifies a condition variable so SSE viewers can wake on commits; unchanged frames become heartbeat comments. Sixteen streams are allowed per process.

`backend/concurrency.py` uses scoped batches of at most 3 threads. Provider jobs overlap, but each batch is joined before a result is published. These are local Python improvements, not an HFT architecture or exchange latency certification. Details and measured comparison are in `docs/PERFORMANCE.md`.


## Market stream milestone — 30 November 2026

Founder-approved Polymarket WebSocket ingestion, initial two-book synchronization, Decimal deltas, freshness suppression and periodic resync are implemented. `polymarket.stream` is an additional signed scope; real execution remains disabled. `/api/live` accepts `stream: true`; stream mode uses independent comparison snapshots and 500ms browser refresh. See [streaming design and limits](docs/STREAMING.md). Local validation only; no CI or native/exchange certification.


## Recorded replay milestone — 30 November 2026

Signed `research.replay` scope now enables historical observation inspection, account/device/market isolation, frozen pagination and canonical page checksums. React controls support scrub/play/pause/clear and periodic approval checks. Research replay has no execution path and cannot alter paper balances. See [replay contract](docs/REPLAY.md). This is sampled observation replay, not a tick archive or a validated strategy backtest.


## Encrypted recovery checkpoint — 30 November 2026

Added local AES-256-GCM/scrypt SQLite backup, authenticated verification, restore to a new path, all-session journal/startup checks and a recovery drill. Restored balances and idempotency persist; strategy opens paused. No web backup endpoint, authority-key backup or offsite scheduling. 164 local Python tests pass; CI not run. See [recovery operations](docs/RECOVERY.md).


## Multi-asset strategy and health checkpoint — 30 November 2026

Added a separate ten-asset synthetic spot lab, four causal fixed strategy rules, OHLCV interpretation, approved Binance symbol discovery/candle reads and an independent local paper-worker watchdog. Existing binary-wallet accounting remains BTC/ETH. Spot scopes bind exact symbols; live execution stays disabled. 188 Python and 16 JS tests/build pass; actual SOL, DOGE and health screenshots captured. See [strategy contract](docs/MULTIASSET_STRATEGIES.md), [screenshots](evidence/MULTIASSET_SCREENSHOTS.md) and [remaining complete-system scope](docs/COMPLETE_SYSTEM_ROADMAP.md). This is not trained AI or complete live global crypto coverage. CI not run.


## Owner runtime authorization and request guards — 30 November 2026

Official startup now requires an owner-pinned, signed deployment license and registered installation key; every request and open SSE checks activation. Revocation halts a running paper engine and clears the UI. Host/origin/rate/framing protections and container hardening added; network firewall/TLS files are review-only templates. Owner root remains unprovisioned. Source forks remain patchable; no absolute anti-copy or hardware-attestation claim. 211 local Python tests, 16 JS tests and build pass; CI not run. See [security operations and limits](docs/OWNER_SECURITY.md) and [actual revocation screenshots](evidence/SECURITY_SCREENSHOTS.md).

## Audit remediation update

`ledger.reconcile` rebuilds synthetic accounting from complete journals at startup/backup and current-session runtime audit. `OperatorAuth` supplies separately provisioned scrypt password verification, bounded expiring HttpOnly sessions and credential-rotation invalidation before API access. Deployment and exact-scope founder research checks remain independent. See [details](docs/AUDIT_REMEDIATION.md).

## Exact recording boundary

`RawArchive` stores accepted text frames for separately approved market WebSocket runs. Metadata and frames use unsigned local checksums. Historical reconstruction calls `StreamBooks` with recorded receive time and checks saved view digests. Account/device/market scope and grant rechecks surround reads. Quota exhaustion halts observation; no paper execution reads archived data. See docs/RAW_RECORDING.md.

## Observed paper account boundary

`ObservedPaper` reads only the latest authorized observation from the research store and writes separate virtual account/event/command tables. It performs no provider calls, signing or real settlement. Decimal snapshot-depth matching, per-timestamp consumption, fixed illustrative fees and journal reconstruction run under the engine lock. Startup/backup verification includes all observed accounts. See docs/OBSERVED_PAPER.md.

## Automated virtual decisions and transport

`PaperStrategy` is a process-local, stopped-by-default single-job coordinator. It uses independently authorized ObservedPaper commits, deterministic order identities and operator/license/observer guards; it never sends venue orders. `transport.server_context` configures optional direct TLS with mandatory client certificates. Lazy per-handler TLS handshakes preserve the bounded accept loop. See docs/AUTO_PAPER_TLS.md.

## Offline checkpoint trust boundary

`audit_checkpoint` signs exact encrypted backup hashes/counts and linked receipt metadata with a distinct Ed25519 domain. Public verification uses an independent owner root plus optional externally trusted latest-digest/stream-sequence pins. Guarded restore verifies and decrypts the same bounded ciphertext buffer. The application exposes no signing endpoint. See docs/SIGNED_CHECKPOINTS.md.

## Historical evaluation boundary

strategy_evaluation evaluates fixed spot rules using rolling 60-bar training and 20-bar test windows, freezing each choice before testing. Reports include dataset/protocol provenance and bounded computation. It reads approved data without writing accounts or altering the automatic pair strategy. See docs/STRATEGY_EVALUATION.md.

## Evaluation report persistence

EvaluationStore persists server-computed approved reports in a bounded account/device/symbol-scoped archive, deduplicates dataset/runtime identity and verifies canonical hashes. Historical loading is separate from recomputation, which requires the original source/Python fingerprint. Recovery checks include report integrity. See docs/EVALUATION_ARCHIVE.md.

## Observation queue boundary

MarketRotation owns a process-local finite exact-slug observation queue under independent research.rotate + read scopes. It preserves virtual accounts, pauses paper strategy on transitions and never auto-arms trading. Generation checks suppress late metadata responses after cancellation; provider/authority failures pause rather than fall through to other markets. See docs/MARKET_ROTATION.md.


## Founder approval workspace · 1 December 2026
Verified current-client permission/expiry panel and unsigned subset-scope renewal JSON export delivered. Export does not authorize access; founder signing/revocation stays offline via existing CLI. No private key or bearer credential is exported. See docs/FOUNDER_APPROVAL_WORKSPACE.md and ZIP_HANDOVER.md. Native installers, hosted owner service and new rendered screenshots remain pending.


## Quote-quality gate · 1 December 2026
/api/research includes data_quality with per-outcome age, pair skew, limits and reason codes. Shared deterministic assessor blocks snapshot paper matching for stale/future/invalid timestamps, mismatched identity, crossed quotes and >3s pair skew. Automatic strategy pauses retaining inventory. No new feed, network request or real execution. Code-bound approvals/licenses require renewal. See docs/DATA_QUALITY.md.


## Reproducible buyer acceptance · 1 December 2026
Local verifier checks source hashes and unexpected runtime files, runs fixed local tests/build/mTLS/quality/recovery drills, and writes bounded-status reports plus hashed logs outside source. Includes independent manifest-pin option; unsigned consistency is not authorship certification. Seven integrity tests and combined requirements.txt added. See docs/BUYER_ACCEPTANCE.md for delivery boundaries and remaining external gates.


## Isolated recovery rehearsal · 1 December 2026
Offline signed-backup rehearsal requires trusted latest receipt hash and owner root, restores only into temporary storage, verifies signed proof and paused engine startup, checks accounting/journal/session preservation, and removes restored files. No production DB path, network/server/worker or auto-resume. Buyer verifier includes disposable-key rehearsal. See docs/RECOVERY_REHEARSAL.md.


## Backup readiness release · 1 December 2026
Previously untested branch implementation now has local targeted tests and actual CLI proof. Offline command authenticates exact encrypted backup/checkpoint with independent latest pin and reports stale/missing/mismatched rehearsal/clock conditions; no writes/decryption/scheduling. Rehearsals include completion timestamp. Buyer verifier includes readiness drill; latest evidence/readiness-acceptance/report.json. See docs/BACKUP_READINESS.md.


## Clean-source acceptance · 1 December 2026
Pinned manifest-only temporary source staging, private-artifact rejection, separately fingerprinted copied frontend dependencies, filtered subprocess environment and full staged buyer acceptance added. Ten negative/functional tests. Host Python/runtime dependencies reused; no OS sandbox, independent audit or public-feed burn-in claimed. See docs/CLEAN_SOURCE_ACCEPTANCE.md; latest evidence/clean-source-acceptance/clean-source-report.json.


## Spot Testnet HMAC validation adapter · 1 December 2026
Standalone operator CLI supports protected external HMAC credential files, signed account reads and order/test validation only. Fixed testnet origin, forbidden matching-engine routes, redirect refusal, redacted failures, bounded requests/responses, no retries and latched access/rate stop. 25 new tests plus mock wire/signature drill; no key creation or actual authenticated Binance call. Policy module included in founder digest. No web/agent activation. See docs/BINANCE_TESTNET_ADAPTER.md.
