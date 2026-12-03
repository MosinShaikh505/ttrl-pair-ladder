# TTRL // Pair Ladder Research Terminal

Prepared by Mosin Liyakat Shaikh · T TECHNOLOGY RESEARCH LAB · 30 November 2026.

**Software Developer Contributor:** Nikita Santram Singh. See [contributors](CONTRIBUTORS.md).

Latest local verification: **471 Python tests + 20 JavaScript tests and production build pass**. CI not run. Earlier counts and screenshots below document their original checkpoints; see [latest report-archive scope](docs/EVALUATION_ARCHIVE.md).

An owner-activation-gated, single-operator **research and paper-trading terminal** based on the supplied 40-second reference video. Includes a React frontend, Python/SQLite backend, deterministic synthetic scenarios, separately approved public-data observation, virtual snapshot execution and historical fixed-rule evaluation.

**This is not a completed live-money trading system, an independently validated predictive model, the original video's source code, or a pixel-perfect certified replica.** The earlier synthetic React/Python paper model was exercised in a browser: order fill, automated strategy, settlement, risk save, journal verification and kill switch. See [actual runtime screenshots](evidence/RUNTIME_SCREENSHOTS.md). Those screenshots document an earlier checkpoint; current panels have build/API evidence but no new rendered screenshots. Sustained public-feed operation, production deployment and native clients remain separate verification gates.

## Running model — actual browser screenshots

![Running paper model](evidence/runtime-screenshots/03-strategy-running.jpg)

[Seven runtime screenshots and test steps](evidence/RUNTIME_SCREENSHOTS.md). These show the actual application running with synthetic paper data; no profits were preloaded. Local regression: 148 Python tests passed; CI not run.

## Owner activation is now required

The official server fails closed without an owner-pinned public root, signed deployment license and registered installation key. This repository does not ship an actual owner key or activated license. Build first and follow [owner activation/security operations](docs/OWNER_SECURITY.md); the old start-only instructions do not bypass this gate. Copying code/license without the registered installation key fails in the official verifier. Modified source forks remain possible; this is not unpatchable DRM. [Actual test-license revocation screenshots](evidence/SECURITY_SCREENSHOTS.md).

## Measured runtime performance update

Repeated unchanged public-frame preparation measured **11.3317 ms → 0.1560 ms p50** (72.65× in this local warmed workload). The complete source-read cycle with mocked 10ms requests measured **85.04 ms → 24.28 ms** (3.50×). These are historical operation-specific local measurements, not live exchange latency or a world-fastest claim. The new per-request owner-license checks add work outside that earlier serialization benchmark. Uncached snapshot generation remains about 7.45ms p50 in the same run.

The server now shares immutable paper snapshot serialization, invalidates on committed/database changes, wakes SSE viewers on committed updates and uses heartbeat comments for unchanged states. Source reads use bounded parallel batches. Founder authorization is never cached. A bounded immutable synthetic-path cache preserves the exact 600-tick preoptimization output digest.

**123 Python tests passed locally. CI was not run.** The frontend is unchanged in this checkpoint; its earlier build/adapter results remain historical. See [measured performance and limits](docs/PERFORMANCE.md) and `evidence/performance-*.json`.

Live research supports approved 5-second HTTP snapshots and separately approved WebSocket ingestion. Public exchange connectivity, native binaries, real-money execution and browser/native performance certification remain open.

## Binance + Trust Wallet update

Binance public BTCUSDT/ETHUSDT/BNBUSDT comparison trades are now available under a new `binance.read` grant scope, including an independent snapshot action. Trust Wallet's injected EVM provider can read a founder-approved public account and native ETH/BNB balance under `wallet.read` with exact address/network bindings. No signing, transaction, token approval or private-key input is implemented.

See [Binance / Trust Wallet scope and setup](docs/BINANCE_TRUST_WALLET.md). All wallet values are provider-reported snapshots, not verified ownership or server-reconciled assets. WalletConnect QR/native mobile integration remains pending. No actual wallet/account has been connected here.

Current local verification: **100 Python tests + 12 wallet-adapter JavaScript tests passed**, and the production frontend build passed. Evidence is in `evidence/phase3-*`. **CI was not run.** Browser visual and physical-wallet tests remain unverified.

## Founder access and automated observation update

DEMO remains the default. The read-only research service now requires an **Ed25519 founder-signed grant plus a registered client credential**. Approval binds account/device label, code digest, market slugs, scopes and expiry. Missing approval, expiry, revocation or code mismatch denies access. Live execution cannot be unlocked in this release.

Approved research can automatically poll both Polymarket outcome books every 5 seconds and optionally Coinbase BTC/USD + ETH/USD comparison prices, recording validated observations separately from paper accounting. This is HTTP snapshot polling, not WebSocket streaming. Official settlement follows the selected market's rules; the comparison spot feed is never treated as the resolution oracle.

No founder private key, client credential or real grant has been provisioned here. For owner-controlled setup and the concrete security boundaries, see [Founder access](docs/FOUNDER_ACCESS.md) and [Data sources](docs/DATA_SOURCES.md). Native apps, passkeys/hardware device attestation and live execution remain later milestones.

**No CI or GitHub Actions run was requested or started for this update.** Local verification: 82 Python tests passed, and the frontend production build passed. Evidence: `evidence/phase2-local-tests.txt` and `evidence/phase2-frontend-build.txt`. Browser visual QA remains blocked.

The synthetic demo still runs with the Python standard library. Founder grant tooling and the expanded local tests require `python3 -m pip install -r requirements-authority.txt`. The container now installs that dependency during image build; the revised Docker image has not been built here.

## Project documentation

[Product requirements](prd.md) · [Architecture](architecture.md) · [Design](design.md) · [API](api.md) · [Database](database.md) · [Engineering rules](rules.md) · [Tasks](task.md) · [Project memory](memory.md) · [Operation/deployment](deployment.md)

## Run the included build (no Node installation needed)

Requires Python 3.10+; verification used Python 3.12. No third-party Python packages are needed.

- Windows: install Python 3, then double-click `START_WINDOWS.bat` (uses the Windows Python launcher).
- macOS/Linux: `./start.sh`, or `python3 -m backend.server` from this folder.
- Open `http://127.0.0.1:8787` in your browser. The server binds only to loopback by default.
- First session: $10,000 paper cash, zero fills, zero profits, paused strategy.
- Select **START PAPER**, then 10× or 60× replay to watch complete 5-minute synthetic rounds.
- **PAUSE** freezes the simulated clock. **+30s** advances it without automated buys; existing positions still settle at a round boundary.
- **PAPER ORDER** submits a marketable limit buy. Unfilled quantity is cancelled; there are no resting maker orders.
- **KILL** blocks every new buy. It does not liquidate inventory. After kill, +30s can advance to synthetic settlement; create a new session to rearm.
- **JOURNAL** exports authoritative events to CSV; creates a fresh session without deleting old ones.
- `data/terminal.sqlite3` is created on first run. Stop the process before backing it up, or use SQLite's online backup API. Startup always pauses automation.

`dist/client/` is included, so the source package can run entirely offline after Python is installed. Public-data lookup requires Internet access. No runtime fonts, images, or CDNs are required.

## Edit / rebuild

For development, use Node.js 22+, npm, and Python 3.

```sh
npm ci
npm run dev -- --host 127.0.0.1 --port 4173 --strictPort
npm run build
npm test
```

Development runs Vite and the Python API together. Vite proxies `/api` to the same machine's loopback port 8787. Run one dev/server instance at a time. Python can be selected with the `PYTHON` environment variable.

The template's static Worker files remain available, but **the full application must be served by `backend.server`**. A static Sites/Cloudflare Worker upload alone does not run the Python engine or SQLite. Public hosting, accounts and authenticated reverse proxy are not configured.

## Implemented behavior

- Decimal cash/fee/cost accounting; six decimal places internally.
- Deterministic synthetic BTC/ETH 300-second binary-market rounds; fee-aware first-leg entries and asynchronous second-leg pairing.
- Visible book depth, partial fills, limit and slippage checks, and per-tick liquidity consumption.
- Maximum buy notional, inventory cost cap, session loss stop, kill switch, reject stale/crossed books.
- Idempotency keys shared across sessions; duplicate keys with different payloads reject.
- Atomic SQLite transaction for mutation, journal entry, state, and command response; in-memory rollback on failure.
- Complete-set / residual inventory, round settlement, realized and unrealized net P&L.
- Event-linked SHA-256 journal, CSV export, offline journal verifier, session retention and paused restart.
- React panel layout, interactive order/risk/source/journal dialogs, asset/outcome filters, replay speed, animation freeze and reduced-motion default.
- Charts computed from backend samples, rolling Pearson correlation and correlation-matrix eigenvalue shares. Insufficient samples remain blank.
- Normal-approximation settlement mean interval after n≥5 synthetic settlements; no calibrated Bayesian or neural prediction claim.
- GET-only live metadata/book connector with stale-data expiry and explicit errors. It is isolated from paper accounting.

## What the simulation assumes

One tick is one simulated second. The generated spot uses a seeded random-walk model; its analytical fair probability is known because this is a synthetic scenario. Real-market probability estimation is NOT validated. Books are generated and replenished on each tick; queue priority, exchange latency, competition and exchange-side state transitions are not modeled.

Fees follow the documented formula `shares × rate × price × (1 − price)` with cash-equivalent deduction. Scenario rates are BTC 0.05 and ETH 0.01, matching the documentation read on 30 November 2026. Exact real share deductions, rounding, rebates and protocol-specific settlement are not replicated. Paper fees must not be used as an exchange integration certification.

Paired positions are marked at $1 contractual payout per complete set. Residuals are valued against visible bid depth after paper fees, with zero value assigned to quantity beyond that depth. Realized P&L is posted at round settlement; fees are already included in cost and are not deducted twice.

Fill history in state retains 500 records, visible trade list 60, trace 80, sample window 600; the journal retains all events. Fill averages/median are over the recent retained fills; fill count and max drawdown are cumulative for the session. Correlation uses up to 120 observed changes, PCA reports explained variance only (not loadings). Win rate is per settled asset-market, not order-fill win rate. Equity drawdown is not a risk-adjusted performance metric.

The animation is generated geometry. Paper fill markers and inventory labels come from the ledger; the geometry itself is decorative, not evidence of trained AI.

## Public-data reader

In DATA SOURCE, verify the founder grant and registered client credential, then select an approved exact Polymarket market slug. The app requests Gamma metadata and then both CLOB outcome books. It never accepts a custom URL, secret, private key or order-signing instruction. The approved observer refreshes every 5 seconds; snapshots expire after 15 seconds.

Observed in this environment: Gamma metadata endpoint returned 200; the CLOB `/time` probe returned HTTP 403. Therefore end-to-end real-book connectivity is **not certified** here. The connector's schema, crossed/stale-book and failure behavior were tested using fixtures. No alternate network path was used to evade the denial.

## Verification

The original 43-test and package results below describe the first checkpoint. The current 82-test approval/observer checkpoint is recorded in the update section above.

`evidence/backend-tests.txt`: 43 Python tests passed at the saved checkpoint. Covers accounting, idempotency, rollback, limit fills, stale/crossed books, exposure/kill, restart, session retention, 6-round reconciliation, HTTP token/origin checks, static traversal and provider failure handling.

`evidence/six-round-reconciliation.json`: 1,800 synthetic ticks / 12 settled asset-markets / 106 fills. This is synthetic integration evidence, not a historical market backtest or expected return. `evidence/synthetic-journal.json` contains the corresponding authoritative journal.

`npm run build` was verified. Browser screenshot comparison and browser interaction/console checks are **blocked**, not passed. Docker configuration is supplied but has not been built/run here. Windows launcher has not been executed on Windows.

Verify an exported journal:

```sh
python3 scripts/verify_journal.py your-journal.csv
```

A local hash chain detects isolated edits; an operator who rewrites the database and all hashes can forge it. External signing and independent anchoring are not implemented.

## Production work still required

See `docs/PRODUCTION_GATES.md`: rendered visual QA against the reference, authorized live feed/recording/replay, exchange-accurate fills/fees, independent fair-value validation, signed order state machine with acknowledgements and reconciliation, outcome-resolution/redemption, authentication/TLS/backups/monitoring and operational certification. No real-money order route exists in this build.

## Files

- `src/`: frontend components, data-driven Canvas charts, theme/layout.
- `backend/market.py`: synthetic books and public-data adapter.
- `backend/engine.py`: ledger, risk, execution, replay and analytics.
- `backend/server.py`: local HTTP/SSE API and static serving.
- `tests/`: Python accounting, HTTP and adapter checks.
- `docs/VIDEO_INSPECTION.md`: detailed source observations, inferences and unknowns.
- `docs/PRODUCTION_GATES.md`: concrete implementation and acceptance gates.
- `design-qa.md`: visual QA status and unverified surfaces.

Dependency licenses remain those of their respective upstream packages. No original third-party bot code, credentials, historical profits or ownership assertions were imported.


### Market WebSocket milestone

Separately signed `polymarket.stream` approval enables public order-book streaming with full-snapshot synchronization, validated deltas and periodic resync. Browser research refresh is 500ms; this is not a certified exchange latency. Optional install: `python3 -m pip install -r requirements-streaming.txt`. See [STREAMING.md](docs/STREAMING.md) for operation, evidence and limits. Default DEMO and live-execution lock remain in force.


### Recorded research replay

Historical inspection now supports separately approved replay, scoped source filtering, frozen pagination and deterministic page checksums. See [REPLAY.md](docs/REPLAY.md) and [work-process evidence](evidence/phase6-work-process.md). No real-money execution, CI run or native installer is included.


## Encrypted backup and recovery

Local SQLite online snapshots can now be encrypted, verified and restored to a new database path. Startup verifies every retained session journal and resumes paused. A two-session recovery drill preserved balances, fills and idempotency. [Operation and limitations](docs/RECOVERY.md) · [restored app screenshots](evidence/RECOVERY_SCREENSHOTS.md). 164 local Python tests pass; CI not run.


## Multi-asset candles, strategy lab and local watchdog

STRATEGY LAB now teaches ten synthetic spot assets with EMA trend, simple RSI reversion, breakout and buy/hold rules; HEALTH displays a heartbeat watchdog and research freshness. Approved users can discover validated Binance spot listings and request exact-symbol closed-candle analysis. These are causal research simulations, not a trained future predictor or automatic real-money investment. [Actual UI screenshots](evidence/MULTIASSET_SCREENSHOTS.md) · [Data/strategy contract](docs/MULTIASSET_STRATEGIES.md) · [Remaining approved scope](docs/COMPLETE_SYSTEM_ROADMAP.md). 188 Python + 16 JS tests and build pass locally; CI not run.

## Audit remediation checkpoint

Journal-to-state accounting reconciliation and a separate operator password login are implemented. See [remediation details and remaining gates](docs/AUDIT_REMEDIATION.md). Owner activation plus `TTRL_OPERATOR_FILE` are required; this remains DEMO/read-only research. Run `python3 scripts/check_readiness.py` for read-only local preflight. Earlier screenshots/benchmarks document their original checkpoints.

## Exact market-frame recordings

Opt-in founder-approved WebSocket frame recording and deterministic historical book reconstruction are implemented, with strict quotas and unchanged paper accounting. See [scope/limits](docs/RAW_RECORDING.md), [local proof](evidence/raw-recording-proof.json), and the [as-is valuation tracker](docs/VALUATION_TRACKER.md). Public-exchange burn-in, gap-free delivery and live trading remain unverified/unimplemented.

## Observed-data paper execution

Separate founder-approved virtual accounts can now simulate manual BUY/SELL against fresh approved research snapshots, with idempotency, consumed depth, fixed risk caps and full journal/state reconciliation. This does not enable real orders or automatic strategy execution. See [scope and assumptions](docs/OBSERVED_PAPER.md), [local HTTP proof](evidence/observed-paper-proof.json), and [valuation history](docs/VALUATION_TRACKER.md).

## Controlled automatic paper and HTTPS

A separately granted, explicitly armed pair-cost paper worker now opens/hedges virtual legs on approved observed snapshots. It stops on failed authority/freshness checks and never auto-resumes. Direct HTTPS with mandatory owner-client certificates and stricter trusted-proxy HTTPS enforcement are also implemented and locally tested. See [scope and TLS instructions](docs/AUTO_PAPER_TLS.md), [local HTTPS/strategy proof](evidence/automatic-paper-mtls-proof.json) and [valuation tracker](docs/VALUATION_TRACKER.md).

## Owner-signed backup checkpoints

Offline Ed25519 signatures now authenticate exact encrypted backup artifacts alongside SHA-256 digests. Public verification, linked receipts, separately trusted rollback pins and guarded restore are implemented. Signing keys stay off the application server; no actual owner key or off-host store is provisioned. See [signed-checkpoint workflow](docs/SIGNED_CHECKPOINTS.md) and [local proof](evidence/checkpoint-drill-proof.json).

## Historical strategy validation

The lab now includes fixed-protocol rolling rule selection on earlier candles and out-of-sample evaluation on later candles, with equal-allocation baseline, friction, drawdown, full normalized input and dataset hash. Approved exact-symbol evaluation needs a separate founder scope. This is not ML training or profitability certification. See [scope](docs/STRATEGY_EVALUATION.md) and [local HTTP proof](evidence/evaluation-drill-proof.json).

## Saved evaluation reports

Approved-symbol validation reports now persist with their input datasets, hashes and runtime identity. The UI supports scoped report history, reloading, exact local reproduction and JSON export. Startup/backup checks include stored-report integrity. See [scope and export verification](docs/EVALUATION_ARCHIVE.md). These are historical research records, not independent alpha certification.

## Approved observation rotation

A finite founder-approved exact-market queue now advances read-only observation at market boundaries, pausing strategy and retaining old virtual inventory without payouts/capital resets. It never automatically arms the next strategy. Read-only status polling now uses GET rather than command POST tokens. See [scope, local proof and next ideas](docs/MARKET_ROTATION.md).

### Founder approval workspace and source ZIP

Verified current-client scopes, resource bindings and expiry countdown now have an unsigned renewal-request export. Signing/revocation remain offline founder CLI operations; there is no web private key or automatic approval. See [workspace workflow](docs/FOUNDER_APPROVAL_WORKSPACE.md) and [ZIP handover](ZIP_HANDOVER.md). Local export tests cover scope boundaries, expiry and credential exclusion. New rendered screenshots remain pending due to preview access restrictions.

### Quote-quality safety upgrade

Research Access now shows per-book age, pair timestamp skew and explicit BLOCKED reasons. Snapshot paper matching rejects more than 3 seconds of pair skew even when both quotes are individually fresh; automatic strategies safety-pause without resetting unresolved inventory. The same gate checks token mapping, finite timestamps and uncrossed top quotes. See [data-quality policy and runtime proof](docs/DATA_QUALITY.md). Existing research grants and deployment licenses need renewal because runtime code changed. HTTP continuous feed-gap certification is not claimed.

### Reproducible buyer acceptance

A single local verifier now checks source integrity, test suites, production build, mTLS paper runtime, quote-quality safety and signed backup recovery. It emits logs and a machine-readable report outside the source tree, with no CI or public-provider access. See [buyer acceptance boundaries](docs/BUYER_ACCEPTANCE.md). requirements.txt now combines both backend dependency files. Local functional PASS is not independent audit, production certification or proven commercial demand.

### Isolated signed recovery rehearsal

Operators can now rehearse an exact owner-signed encrypted backup in temporary storage, require a separately trusted latest checkpoint hash, verify the signed accounting proof, exercise paused startup and prove state/journal preservation. The production database is never an input; restored files are discarded. See [recovery rehearsal](docs/RECOVERY_REHEARSAL.md). Latest acceptance evidence is evidence/recovery-acceptance/report.json; earlier reports remain historical.

### Backup freshness and readiness

The previously untested readiness draft is now locally verified: exact owner checkpoint pin, configurable checkpoint/rehearsal age policy, mismatch/clock checks and read-only status CLI. New rehearsals record completion time. Buyer acceptance now includes an actual CLI drill. See [backup readiness](docs/BACKUP_READINESS.md); latest full evidence is evidence/readiness-acceptance/report.json. Unsigned local rehearsal reports do not establish independent audit or off-host durability.

### Clean-source acceptance upgrade

A pinned temporary source copy now reproduces the full test/build/runtime acceptance, with separately fingerprinted copied frontend dependencies and sanitized child environment. This excludes untracked files and cached/activated application state. Host Python packages are explicitly reused; this is not fresh-OS or independent-audit evidence. See [clean-source workflow and high-confidence buyer gates](docs/CLEAN_SOURCE_ACCEPTANCE.md). Latest proof: evidence/clean-source-acceptance/clean-source-report.json.

### Agentic development modules: current verification

Planner, durable decision coordination and explicit paper-entry/recovery modules now have local test and runtime evidence; their source participates in founder code binding. They are not connected to a public agent endpoint or automatic hedge/exit worker. See [agent verification](docs/AGENTIC_VERIFICATION.md) and [Binance test status](docs/BINANCE_TEST_STATUS.md). Four live public Spot Testnet checks passed; no private Binance credentials or account/order tests have been completed. Latest clean-source evidence: evidence/agentic-testnet-acceptance/clean-source-report.json.

### Spot Testnet HMAC validation adapter

A standalone private-file credential setup and validation-only HMAC adapter are now locally mock-tested. Supported operations: account reads and POST /api/v3/order/test; matching-engine order/cancel and production-host routes are blocked. No API key was created and no authenticated Binance network test has run. See [adapter scope and secure setup](docs/BINANCE_TESTNET_ADAPTER.md). Latest clean-source evidence: evidence/binance-adapter-acceptance/clean-source-report.json.

### Latest test/media request

Full local checks and actual HTTP paper-control interactions were rerun. New rendered screenshots and the requested continuous 3-minute screen recording remain blocked by browser preview connectivity/URL policy; no media completion is claimed. See [exact completed/pending status](docs/TEST_AND_MEDIA_STATUS.md), evidence/media-capture-status.json and evidence/test-media-acceptance/clean-source-report.json.

## Windows / Android / iOS packaging checkpoint

The source handover now includes `TTRL_Pair_Ladder.exe` (Windows x64 **Python backend launcher**) and `releases/TTRL_Demo_Client.apk` (signed **HTTPS remote demo-client shell**). Windows/phone runtime tests are pending. The APK requires a separately activated owner HTTPS backend; the EXE requires installed Python/dependencies and external owner/operator configuration. Neither binary enables real-money execution.

An unbuilt iOS Xcode source project is included; **no IPA is delivered** because Mac/Xcode signing/provisioning is unavailable here. See [native/README.md](native/README.md) for platform scope, installation prerequisites, build/signing limitations and the exact Android toolchain. No CI/Actions was run.

## Offline setup diagnostics

`CHECK_SETUP_WINDOWS.bat` and `python3 scripts/setup_check.py` list missing dependencies, compiled frontend assets, owner activation and operator configuration together. `--json` prints a redacted support report without private paths or credentials. `START_WINDOWS.bat` now checks setup before startup. See [docs/SETUP_CHECK.md](docs/SETUP_CHECK.md); a passing report is not authorization or device/network certification. Real owner activation remains separate.
