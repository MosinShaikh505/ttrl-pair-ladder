# Design specification

## Visual source and current acceptance

The source is the user-supplied 40.21-second portrait recording of a desktop pair-ladder terminal. Its SHA-256 and media properties are recorded in `evidence/status.json` and `docs/VIDEO_INSPECTION.md`. Phone status bars, social-media/player controls and black margins are outside the app's visual scope.

The implementation follows the observed dense dark panel arrangement. It is not certified as pixel-identical: supported cloud-browser access failed during the initial build. `design-qa.md` is the authoritative visual acceptance record and remains blocked until rendered comparisons and browser checks succeed.

## Layout

Desktop uses a 12-column grid. Wallet occupies the upper left, oscillator and late-entry panels occupy the upper middle, and buy-depth ladder occupies the upper right. Trades and quant panels occupy the middle left; the animated torus occupies the middle right across two rows. Fill arrival and decision trace sit below the left region; significance panels sit below the right region.

The mobile breakpoint at 760 CSS px reflows the terminal into two narrow top panels followed by full-width chart/trade/torus sections. It is an added behavior and must be tested at 393px and 760px. Desktop typography has an additional compact adjustment below 1100px.

## Tokens

| Token | Value / intention |
| --- | --- |
| Page | `#080d16` |
| Panel | `#0b121d` |
| Panel header | `#101824` |
| Border | `#2c3544` |
| Primary text | `#bec8d8` |
| Muted | `#748196` |
| UP / positive | `#6be6b0` |
| DOWN / negative | `#e55772` |
| Pair / threshold | `#dcca65` |
| Analytical curve | `#a6dce6` |
| Typeface | DejaVu Sans Mono, SFMono-Regular, Consolas, monospace |

Spacing is compact, borders thin, corners nearly square. The interface does not use a marketing hero or sidebar.

## Interactions

| Control | Behavior |
| --- | --- |
| BTC / ETH | Select asset views and trades |
| START PAPER / PAUSE | Start or pause the synthetic strategy and clock |
| +30s | Advance scenario clock without automatic buys; positions may settle |
| Replay speed | Select 1×, 10× or 60× |
| PAPER ORDER | Open whole-share quantity / side / asset / limit ticket |
| RISK | Edit bounded limits while paused |
| KILL | Block new buys; preserve inventory |
| DATA SOURCE | Query a separate GET-only public snapshot |
| JOURNAL | Inspect chain, export CSV, list sessions, create a new retained session |
| Outcome filter | Show all, UP or DOWN fills |
| FREEZE / ANIMATE | Freeze or resume torus animation |
| MODEL ASSUMPTIONS | Explain source, valuation and model limitations |

## States and truthful copy

Fresh accounts have $10,000 synthetic cash, zero fills and zero profits. Statistics requiring settled markets or varying samples display an empty/insufficient-sample state. Lost SSE connection displays stale-data messaging and disables order controls. Live-reader failures display explicit errors and no fresh books.

The torus is an inventory visualization, not proof of an AI model. The main feed and all paper fills identify synthetic provenance. Fees and negative outcomes must remain visible. Do not copy the reference video's claimed $660k balance into the application.

## Accessibility and performance

Controls have labels and visible keyboard focus. Dialogs use native dialog semantics. Reduced-motion preference disables continuous torus movement by default. Charts have accessible descriptions; the complete underlying time-series table is not currently exposed as an accessible table. Canvas density is capped at devicePixelRatio 2 and animated drawing is throttled. Rendered readability, touch targets, keyboard traversal, focus return and console checks remain acceptance work.

## Access dialog update

DATA SOURCE now opens the founder access/research dialog. It accepts a registered client credential and compact signed grant in memory, displays approved account/device/expiry, limits market choices to the grant, and controls a separate observer. The main synthetic dashboard cannot be promoted by this dialog. Rendering/keyboard/mobile checks for the new dialog remain part of the blocked visual QA gate.

## Read-only exchange and wallet panels

The access dialog adds an optional Binance feed, an independent Binance snapshot control, and a Trust Wallet native-balance read panel. USD and USDT labels remain distinct. The UI explicitly distinguishes provider-reported wallet data from verified accounting. No signing/transfer controls are shown. Rendered visual and actual-wallet acceptance remain open.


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

## Operator sign-in update

The terminal now opens with an operator password form after owner activation. A valid HttpOnly session restores access; sign-out and session-lock SSE clear account data. The existing terminal layout is preserved. New browser screenshots could not be captured because the cloud browser could not reach the environment loopback preview.

## Raw research diagnostics

The existing data-source panel includes a separately approved recording checkbox in stream mode. The recording subpanel lists scoped runs and offers VERIFY AND REBUILD BOOK after observation stops, displaying historical bid/ask and verification counts. No new browser screenshot is claimed; see docs/RAW_RECORDING.md.

## Independent observed-paper panel

The data-source modal adds clearly labelled independent virtual cash, realized result, fees, inventory and reconciled fill history. Manual BUY/SELL controls use exact observed outcomes and require separately granted research.paper scope. The main synthetic terminal remains separate. UI compilation passed; a new rendered screenshot is not claimed.

## Controlled paper automation controls

The observed-paper panel now includes ARM AUTO PAPER, PAUSE AUTO PAPER and STRATEGY STATUS, explicitly gated by separate founder scope. While armed it polls virtual account/status and disables manual-order submission; server-side enforcement is independent. No real-money promotion or automatic settlement is exposed. Current UI compiles; new rendered screenshots are not claimed.

## Walk-forward research panel

Synthetic Strategy Lab and approved-symbol research now include a manual RUN WALK-FORWARD CHECK control, temporal split table, selected-rule/baseline return, drawdown and explicit limitations. Symbol/grant changes and expiry clear protected reports. UI compilation is verified; new rendered screenshots are not claimed.

## Evaluation history and export

The approved evaluation panel adds SAVED REPORTS, historical load, exact reproduction and JSON export controls. It distinguishes a historical runtime mismatch from a verified current-runtime computation. Data clears on symbol/grant/expiry changes. New UI build is verified; no new rendered screenshot is claimed.

## Rotation controls

The approved research panel includes exact-market checkbox selection and finite queue arm/pause/status. Virtual account controls follow the current observed market and reset visibly on changes; retained earlier accounts are not erased. Strategy and queue polling use protected GET routes. New rendered screenshots are not claimed.


## Founder approval workspace · 1 December 2026
Verified current-client permission/expiry panel and unsigned subset-scope renewal JSON export delivered. Export does not authorize access; founder signing/revocation stays offline via existing CLI. No private key or bearer credential is exported. See docs/FOUNDER_APPROVAL_WORKSPACE.md and ZIP_HANDOVER.md. Native installers, hosted owner service and new rendered screenshots remain pending.


## Quote-quality gate · 1 December 2026
/api/research includes data_quality with per-outcome age, pair skew, limits and reason codes. Shared deterministic assessor blocks snapshot paper matching for stale/future/invalid timestamps, mismatched identity, crossed quotes and >3s pair skew. Automatic strategy pauses retaining inventory. No new feed, network request or real execution. Code-bound approvals/licenses require renewal. See docs/DATA_QUALITY.md.
