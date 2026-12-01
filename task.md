# Delivery tasks

## Implemented

- [x] Systematic sampled video inspection and focused panel review.
- [x] Editable frontend and locally served compiled build.
- [x] Synthetic feed, asynchronous strategy, risk, depth-based paper execution and settlement.
- [x] Decimal ledger, SQLite persistence, duplicate protection, CSV journal and verifier.
- [x] Separate read-only public-data adapter with explicit failures and stale-data expiry.
- [x] Windows/Linux launchers, Docker configuration and developer scripts.
- [x] Architecture, design, PRD, API, database, engineering rules and operating documentation.

## Validation

- [x] Accounting, HTTP and provider test checkpoint: 43 tests passed in the initial delivery.
- [x] Frontend production build passed in the initial delivery.
- [x] Extracted-package local HTTP / static assets / paper fill / journal check passed.
- [ ] Browser-rendered visual match, controls, responsive behavior and console verification.
- [ ] Docker build/run and Windows-native execution.

## Production gates still open

- [ ] Authorized live book stream and sequence-aware reconnect/resync.
- [ ] Real feed recording and deterministic recorded-data replay.
- [ ] Venue-accurate fee deduction/rounding and matching behavior.
- [ ] Independently validated fair-value model.
- [ ] Signed order lifecycle, acknowledgement reconciliation and cancellation.
- [ ] Official resolution/dispute/redemption handling.
- [ ] Multi-user authentication, HTTPS, backups/restore, monitoring and operational certification.

GitHub upload does not close these gates. See `docs/PRODUCTION_GATES.md` and `design-qa.md`.

## Founder access / observation checkpoint

- [x] Default DEMO, research requires registered credential + Ed25519 signed approval.
- [x] Account/device-label/code/market/scope/expiry binding, revocation and epoch invalidation.
- [x] Recheck before publish; block stale or mismatched provider observations.
- [x] Automated 5-second approved book snapshots and optional comparison spot.
- [x] Separate observation storage, no research quotes on public paper SSE.
- [x] Offline encrypted founder-key CLI; no actual keys provisioned here.
- [x] 82 local tests and frontend build pass; CI NOT RUN per owner instruction.
- [ ] Founder passkeys / hardware device attestation / remote policy distribution.
- [ ] WebSocket transport, market rotation, historical raw stream replay.
- [ ] Native desktop/mobile binaries, live execution, signer and settlement reconciliation.

## Binance and Trust Wallet

- [x] Binance public BTC/ETH/BNB USDT trades, scope and freshness checks, independent snapshot action.
- [x] Trust Wallet injected-provider account/native-balance read; exact address/network founder binding.
- [x] Signing, send and network mutation methods absent from adapter allowlist.
- [x] 100 local Python + 12 JavaScript adapter tests; build pass; CI NOT RUN.
- [ ] Real provider connectivity, physical wallet and rendered browser tests.
- [ ] WalletConnect QR, tokens, additional chains, native mobile integration.

## Performance checkpoint

- [x] Baseline measured before runtime edits; reproducible benchmark saved.
- [x] Shared immutable public JSON, database mutation invalidation and protected-data isolation.
- [x] Commit-triggered SSE wakeups, unchanged-state heartbeats and 16-client stream cap.
- [x] Bounded per-batch parallel public reads and immutable synthetic round cache.
- [x] Exact 600-tick fixture digest / paper equity / journal count preserved.
- [x] 123 local Python tests pass; CI NOT RUN.
- [ ] Live exchange latency, browser rendering performance, native-device performance and competitor comparison.
- [ ] Streaming market ingestion, recovery, delta transport and production-scale load tests.


## Market stream milestone — 30 November 2026

Founder-approved Polymarket WebSocket ingestion, initial two-book synchronization, Decimal deltas, freshness suppression and periodic resync are implemented. `polymarket.stream` is an additional signed scope; real execution remains disabled. `/api/live` accepts `stream: true`; stream mode uses independent comparison snapshots and 500ms browser refresh. See [streaming design and limits](docs/STREAMING.md). Local validation only; no CI or native/exchange certification.


## Recorded replay milestone — 30 November 2026

Signed `research.replay` scope now enables historical observation inspection, account/device/market isolation, frozen pagination and canonical page checksums. React controls support scrub/play/pause/clear and periodic approval checks. Research replay has no execution path and cannot alter paper balances. See [replay contract](docs/REPLAY.md). This is sampled observation replay, not a tick archive or a validated strategy backtest.


## Actual browser runtime verification — 30 November 2026

The previous browser-connectivity blocker was resolved using the supported preview. Tested the actual paper UI: initial account, twelve-share manual fill, 60x strategy, settlements, pause, persisted risk setting, ETH/DOWN filter, verified journal and kill switch. Captured seven actual application screenshots in [runtime gallery](evidence/RUNTIME_SCREENSHOTS.md). 148 Python tests passed locally; CI not run. This closes the exercised desktop-control checks only, not pixel-perfect/mobile/live-source certification.


## Encrypted recovery checkpoint — 30 November 2026

Added local AES-256-GCM/scrypt SQLite backup, authenticated verification, restore to a new path, all-session journal/startup checks and a recovery drill. Restored balances and idempotency persist; strategy opens paused. No web backup endpoint, authority-key backup or offsite scheduling. 164 local Python tests pass; CI not run. See [recovery operations](docs/RECOVERY.md).


## Multi-asset strategy and health checkpoint — 30 November 2026

Added a separate ten-asset synthetic spot lab, four causal fixed strategy rules, OHLCV interpretation, approved Binance symbol discovery/candle reads and an independent local paper-worker watchdog. Existing binary-wallet accounting remains BTC/ETH. Spot scopes bind exact symbols; live execution stays disabled. 188 Python and 16 JS tests/build pass; actual SOL, DOGE and health screenshots captured. See [strategy contract](docs/MULTIASSET_STRATEGIES.md), [screenshots](evidence/MULTIASSET_SCREENSHOTS.md) and [remaining complete-system scope](docs/COMPLETE_SYSTEM_ROADMAP.md). This is not trained AI or complete live global crypto coverage. CI not run.


## Owner runtime authorization and request guards — 30 November 2026

Official startup now requires an owner-pinned, signed deployment license and registered installation key; every request and open SSE checks activation. Revocation halts a running paper engine and clears the UI. Host/origin/rate/framing protections and container hardening added; network firewall/TLS files are review-only templates. Owner root remains unprovisioned. Source forks remain patchable; no absolute anti-copy or hardware-attestation claim. 211 local Python tests, 16 JS tests and build pass; CI not run. See [security operations and limits](docs/OWNER_SECURITY.md) and [actual revocation screenshots](evidence/SECURITY_SCREENSHOTS.md).

## Audit remediation

- [x] Reconstruct cash/fees/realized/inventory from all synthetic journal events.
- [x] Reject state-only accounting corruption on startup/backup and current runtime audit.
- [x] Add separately provisioned operator password, expiring cookies, logout and rotation invalidation.
- [x] Gate account/research APIs and SSE behind operator sessions.
- [x] Add read-only preflight and document external gates.
- [ ] New browser screenshots: environment loopback connection unavailable.
- [ ] Owner-hosted authority/hardware key custody, live-data burn-in, live execution, trained models and native clients: remain open; see docs/AUDIT_REMEDIATION.md.

## Exact WS diagnostic archive

- [x] Separate founder raw-recording scope and opt-in capture.
- [x] Bounded exact frame storage and interrupted-run status.
- [x] Scoped deterministic historical book reconstruction and UI controls.
- [x] Tamper, quota, revocation and real local WebSocket drill evidence.
- [x] Maintain as-is valuation history without automatic price inflation.
- [ ] Public-feed burn-in, complete raw HTTP/venue archives, sequence gap evidence and strategy-equivalent replay remain open.
- [ ] New UI screenshot: preview connection unavailable.

## Observed-data manual paper accounts

- [x] Separate virtual accounts and research.paper founder scope.
- [x] Latest-book freshness, active/end-time checks, condition binding and consumed-depth fills.
- [x] BUY/SELL limits, illustrative fees, no shorting/automatic payouts.
- [x] Atomic event/state/idempotency writes and all-account startup/backup reconciliation.
- [x] UI controls and local HTTP integration evidence with mocked providers.
- [ ] Sustained public-feed operation, automated pair-ladder shadow trading and certified venue settlement remain open.

## Controlled automatic virtual strategy / HTTPS

- [x] Independent strategy scope, explicit arming, safe pause and no auto-resume.
- [x] Pair-cost virtual entry/hedge, observed-depth guards and duplicate-observation refusal.
- [x] Operator/license/source guards before fill commit; manual/automatic route separation.
- [x] Strict HTTPS proxy policy and direct mandatory-client-cert TLS.
- [x] Local certificate-verifying mTLS/background-worker evidence.
- [ ] Actual production domain/certificates/firewall, source burn-in, venue matching/settlement and native certification remain open.

## Owner-signed backup checkpoints

- [x] Separate offline Ed25519 signature domain; retained SHA-256 digests.
- [x] Exact encrypted artifact checks, linked receipts and independent latest/stream-sequence pins.
- [x] Signed guarded restore verifies/decrypts the same ciphertext buffer.
- [x] Tamper/rollback/consistent-local-rewrite tests and disposable-key drill.
- [ ] Production owner-key custody, off-host immutable receipt store and operational rotation/retention remain open.

## Historical strategy evaluation

- [x] Frozen fixed-rule selection on earlier windows and later out-of-sample test folds.
- [x] Equal-allocation baseline, fees/slippage, drawdown and unused-tail accounting.
- [x] Normalized input/hash, future-perturbation tests and bounded evaluation.
- [x] Synthetic and separately scoped approved-symbol API/UI controls.
- [x] Repeatable local HTTP proof with mocked provider and unchanged accounts.
- [ ] Long real datasets, untouched confirmation, independent review and trained/calibrated models remain open.

## Saved evaluation records and README author wording

- [x] Prepared by Mosin Liyakat Shaikh wording and current capability description.
- [x] Scoped approved report persistence and dataset/runtime deduplication.
- [x] Saved-history load, exact reproduction and bounded JSON export/offline verification.
- [x] Startup/backup report integrity, quota and identity/revocation tests.
- [ ] Independent owner report signatures/cloud retention and real-market validation remain separate gates.

## Approved observation queue

- [x] Finite exact-approved market selection and future/expired metadata handling.
- [x] Market-end pause with retained virtual account/inventory and no payout/capital reset.
- [x] Cancellation, identity/authority guards and no restart resume.
- [x] Queue UI, read-only state GET polling and local simulated-boundary HTTP proof.
- [ ] Real venue rollover burn-in, official settlement and cross-market capital policy remain open.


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


## Agent draft and Binance test status · 1 December 2026
Original 36 agent tests now pass locally; code-binding test and local paper-entry/recovery drill added. Agent policy modules are included in founder strategy digest. No endpoint/worker/hedge-exit activation. Four actual public Spot Testnet reads passed; no API key created or private trading tests run. See docs/AGENTIC_VERIFICATION.md and docs/BINANCE_TEST_STATUS.md. CI not run.


## Spot Testnet HMAC validation adapter · 1 December 2026
Standalone operator CLI supports protected external HMAC credential files, signed account reads and order/test validation only. Fixed testnet origin, forbidden matching-engine routes, redirect refusal, redacted failures, bounded requests/responses, no retries and latched access/rate stop. 25 new tests plus mock wire/signature drill; no key creation or actual authenticated Binance call. Policy module included in founder digest. No web/agent activation. See docs/BINANCE_TESTNET_ADAPTER.md.


## Requested screenshot/video verification · 1 December 2026
Full clean-source local tests rerun and actual HTTP terminal controls verified. Rendered screenshots/180-second video remain blocked: cloud browser connection refused and URL policy denied recovery; no bypass or substitute media produced. See docs/TEST_AND_MEDIA_STATUS.md and evidence/media-capture-status.json. Real-money orders and CI not run.
