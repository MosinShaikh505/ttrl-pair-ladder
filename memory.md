# Project continuity

Date: 30 November 2026.

- Owner: Mosin Liyakat Shaikh / T TECHNOLOGY RESEARCH LAB.
- Canonical repository requested by the owner: `MosinShaikh505/ttrl-pair-ladder`.
- Visual target: uploaded `1000272170.mp4`; a desktop binary-market terminal in a phone recording.
- User requested the same frontend style and a real working backend; preserve the panel layout while accurately stating source and implementation limits.
- Current implementation: React + Python standard library + SQLite; synthetic paper execution; separate GET-only market reader.
- Initial verified checkpoint: 43 backend tests, production frontend build and extracted-package HTTP smoke passed.
- Open gates: cloud-browser visual QA blocked, live-book connectivity unverified (403 observed), live signer/orders/redemption not implemented.
- No live account is linked. No wallet secrets are accepted. Never describe the current build as a completed real-money bot or the reference video's exact source.
- Initial repository import adds the full implemented program and root project documentation. No automatic GitHub Actions workflow is included.

Update this file with verified changes and links, not estimated completion percentages or fabricated test results.

## Owner-approved direction and current checkpoint

Owner instructed: do not run CI; build founder-controlled automated infrastructure with desktop/mobile direction. Do not run or enable GitHub Actions without a later explicit instruction.

Implemented next: `backend/access.py`, `backend/research.py`, founder CLI and protected research dialog; 82 local tests and frontend build pass. Research remains locked until owner-controlled trust/grants are set up. No private key generated outside temporary tests. Device binding currently means registered label + bearer credential, not physical device proof. Live execution and native packages remain open.

## Binance and Trust Wallet checkpoint

Owner requested Binance and “Trust”, interpreted as Trust Wallet. Implemented public comparison trades plus approved injected-wallet read-only native ETH/BNB viewing. Current checkpoint: 100 Python + 12 JavaScript adapter tests pass locally; build passes; CI NOT RUN. No actual account/wallet connected. No QR pairing or native binaries delivered.

## Measured performance checkpoint

Owner requested the next upgrade and the fastest system. No world-fastest claim is established. Implemented shared immutable paper snapshots, commit notifications for SSE, heartbeat suppression of unchanged payloads, parallel read batches and bounded deterministic fixture-path caching. Founder authorization/revocation remains uncached. Local checkpoint: 123 Python tests pass; before/after fixture hash, paper equity and journal count match. Response preparation p50 11.3317→0.1560ms in the warmed local workload; mock-source cycle 85.04→24.28ms. CI NOT RUN. Native/browser/live-exchange performance remains unverified.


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

## Audit follow-up

Reproduced cash-only DB tamper and unauthenticated reachable demo control access corrected through full synthetic journal reconstruction and independent operator login. Local file-based license copying remains a disclosed deployment limitation. No real owner credentials, live trading or CI activation. See docs/AUDIT_REMEDIATION.md for current status.

## 1 December 2026: exact WS diagnostic recording

Separate raw scope, opt-in stream frames and deterministic book reconstruction delivered. Local real-socket/synthetic-data drill verifies three frames and two views, unchanged paper account. As-is estimate remains ₹2–5 lakh, explicitly not a profit-multiple valuation. Track future estimates in docs/VALUATION_TRACKER.md. No CI/live execution/public-feed burn-in or new UI screenshots claimed.

## Observed-data paper milestone — 1 December 2026

Added separately granted manual virtual BUY/SELL on approved latest market observations, independent from synthetic engine. Local HTTP drill with mocked providers proves idempotency, accounting and isolation; no public-feed certification or real orders. Original ₹2–5 lakh code-sale range remains a low/medium-confidence estimate, recorded in docs/VALUATION_TRACKER.md.

## 1 December 2026: controlled automatic paper + direct mTLS

Separate research.strategy scope, explicit arming, pair-cost virtual entry/hedge, source/operator/deployment guards and no restart resume delivered. Added strict HTTPS mode plus optional direct mandatory-client-cert TLS; local certificate-verifying HTTPS/background-worker drill uses mocked feed and zero real orders. Production host/cert setup and public-feed burn-in remain open. As-is estimated sale range stays ₹2–5 lakh; no mechanical price increase.

## Signed checkpoint milestone — 1 December 2026

Retained SHA-256; added offline owner Ed25519 signatures for exact encrypted backups, linked receipts, external latest/stream pins and guarded restore using the same verified ciphertext bytes. Disposable-key drill verifies tamper/rollback refusal and paused restore. No real owner key/off-host store/CI/live execution provisioned. As-is source/technical-handover estimate remains ₹2–5 lakh, low/medium confidence.

## Strategy evaluation milestone — 1 December 2026

Added chronological rolling selection among four fixed spot rules and later-window tests, explicit 10% allocation baseline, friction/drawdown and full normalized input/hash. Separate research.evaluate symbol scope protects approved reads. Synthetic/mocked local proof only; no trained model, validated alpha, account change or real execution. As-is estimate remains ₹2–5 lakh.

## Report archive / author wording — 1 December 2026

README author line changed to Prepared by Mosin Liyakat Shaikh. Added bounded approved evaluation history, dataset/runtime deduplication, scoped list/load/reproduce, JSON export/offline checking and startup/backup integrity. Synthetic/mocked evidence only; code-sale estimate remains ₹2–5 lakh with low/medium confidence.

## Observation rotation — 1 December 2026

Added separately approved finite exact-market queue, timestamp/identity guards, source/operator/license safety pause and no restart resume. Old virtual positions/cash retained; rotation creates no capital/accounts and never arms next strategy. Fixed automatic-paper UI status polling to use scoped GET reads. Local HTTP proof is mocked with a simulated end clock. As-is code-sale estimate remains ₹2–5 lakh.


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
