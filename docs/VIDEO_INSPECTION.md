# Video inspection and implementation brief

Prepared for Mosin Liyakat Shaikh · T TECHNOLOGY RESEARCH LAB

30 November 2026 · Source: `1000272170.mp4`

## 1. Executive finding

The recording shows a dense **Polymarket binary-outcome trading terminal**, principally BTC/ETH 5-minute UP/DOWN markets. Its visible strategy language is two-sided spread capture, asynchronous complete-set accumulation below $1, directional tilt, and holding residual shares to settlement. The central rotating “Neural Shell” is a visualization; nothing in the recording proves it is a trained neural model.

A frontend with this panel organization is implementable. A financially correct working system requires an independent backend for market identity, valid books, fee-aware orders, partial fills, cash/inventory accounting, settlement and reconciliation. Copying the displayed profit or animating charts would not establish those functions.

An independently built synthetic paper version accompanies this report. It has executable accounting and API tests. It is **not a completed live-money implementation** and its rendered frontend has not passed visual comparison because the supported cloud preview was inaccessible.

## 2. Inspection method and evidence boundaries

The file was probed programmatically, then sampled at half-second intervals across the full recording for transition review. Higher-resolution frames at 0, 10, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34, 36, 38 and 40 seconds were extracted for focused inspection. Whole-dashboard and enlarged wallet, trade, ladder, torus and statistical regions were examined. This is systematic sampled inspection, not a claim that all 2,302 frames were manually reviewed.

| Property | Observed value |
| --- | --- |
| Duration | 40.211833 seconds (container); video stream 40.166244 seconds |
| Recording size | 1080 × 2392 pixels, portrait phone recording |
| Video | H.264 High, 2,302 encoded frames, about 57.31 average frames/s |
| Audio | Mono AAC, 48 kHz; present, not transcribed or used as evidence |
| File size | 105,712,945 bytes |
| Actual app form | Desktop dashboard shown within a phone recording, with black margins and later zoom/pan |
| Source application identity | Visible MoneyForWhiskas / Polymarket bot labels; a social-media post overlay appears briefly |

The displayed screen is already a recording, not an interactive app session. No clickable navigation, order-entry dialog, API request, wallet authorization, exchange acknowledgement, server process or database is shown. No source code is supplied. Algorithms described below are either visible labels or explicitly identified inferences.

## 3. Recording sequence

Times are approximate because the source includes player controls and zoom/pan transitions.

| Segment | What is visible | What it establishes |
| --- | --- | --- |
| 00–12s | Whole terminal, changing metrics and trade feed, spinning torus | Overall panel composition, palette, visual rhythm and visible labels |
| Around 12–14s | Social-media/player overlay with an unrelated clip visible briefly, then the trading clip returns | The recording includes player navigation; it is not a continuous independently verified exchange feed |
| Around 14–17s | Whole terminal with social-media attribution/player chrome, then zoom begins | Attribution and source context; app content must be separated from phone/social-media chrome |
| Around 18–21s | Enlarged wallet, liquidity coverage, trades and quant region | P&L labels, fee/price/size conventions, two-leg language and trade status examples |
| Around 22–28s | Enlarged ladder, torus and lower significance panels | Cumulative ask-depth concept, inventory mapping and statistical chart labels |
| Around 30–35s | Enlarged left/central panels; fill arrival and decision trace become clearer | Residual holding, price ladder checks and sequence of visible decision labels |
| Around 36–40s | Continued pan/zoom between upper charts, trades and torus | Animation density, repeated status treatment and link lines between trade feed and torus |

The displayed profit moves through roughly $659k–$660k and playback returns to earlier values after player interaction. That movement does not authenticate profits, funding, fills or strategy performance.

## 4. Panel-by-panel visual inventory

| Region | Directly observed content | Backend required for a truthful implementation |
| --- | --- | --- |
| Header | Bot identity, BTC/ETH, 5m UP/DOWN, spot, fair-UP, larger/smaller ratio, UP+DOWN VWAP and UTC clock | Exact market/token mapping, reference price, probability-model version, timestamp provenance and inventory-weighted costs |
| Feed strip | Live-feed badge and a scrolling decision/fill sentence | Ordered events with source, timestamp, sequence and freshness status |
| Wallet / all-time P&L | Wallet identifier, active/live labels, large green profit, average/median trade, rate and win percentage | Authoritative cash, fills, fees, inventory valuation and settled P&L; reconciled starting capital and deposits |
| Liquidity coverage | Bid/ask depth curves, coverage/shortfall metrics | Sorted validated order book, cumulative depth and executable quantity; reject stale/crossed books |
| Edge oscillator | Book-minus-fair line, thresholds, red/green excursions, cumulative yellow series and a narrow numerical rail | Time-aligned observations, explicit fair-value definition, fees and measured edge; explain normalization/scaling |
| Late entry | UP+DOWN / normalized deviation panels, Z-score and threshold annotations | Rolling sample window, minimum sample count, pair-cost and fee model; exact late-entry estimator is unknown |
| Where a buy lands | Rising ask-depth curve with fill markers and early/now/late depth text | Depth-weighted fill simulation, levels consumed, partial fills, quantity and slippage calculation |
| Live trades | BUY UP / BUY DOWN cards, market IDs, price, shares, dollar cost, residual / first-side / set-leg tags; settled result rows | Idempotent order intent, fills, per-leg inventory, matched sets, residuals and resolution provenance |
| Neural shell | Large rotating torus with many pale/cyan filaments, spikes, data labels and curved links from trades | Geometry/animation plus a documented event-to-marker mapping. No AI model can be recovered from the geometry |
| Quant metrics | Spot/candle chart, moving-average-like lines, bars for markets/inventory | Market-history storage, indicators with fixed window definitions and inventory aggregation |
| Model / scenario fan | Spot relative to strike, remaining time, probability and multi-path fan | Exact resolution reference, fitted/assumed volatility, scenario assumptions and validated probability calibration |
| Fill arrival | Small multicolour heatmap and fill statistics | Timestamped fill counts; bucket definitions; no random animated squares |
| Decision trace | Open → ladder checks → order → fill → sets → skip → residual → prior/shrink/hold labels | Inspectable state machine that records actual reasons and versions, not cosmetic log text |
| Edge significance | Rolling correlation matrix, PCA bars/loadings, posterior-like distribution, paired/unpaired P&L comparison | Measured data, robust sample handling, mathematically correct estimators and provenance; avoid causal/profit significance claims from decoration |
| Footer | P&L/rate/strategy summary strip | Same backend-derived values as other panels; no independent hardcoded profit display |

## 5. Frontend reconstruction specification

The source uses dark near-black/navy panel fills, thin grey-blue borders, minimal radii, small uppercase monospaced headings and tight spacing. Semantic colours are pale cyan/blue for curves, green for positive/UP, red/pink for negative/DOWN and yellow for pairs, thresholds or captured edge. There is no large marketing hero, left navigation sidebar or conventional rounded-card dashboard.

At the reference content crop, the upper area has a narrow wallet column, a wide central oscillator/late-entry region and a narrow buy-depth column. The middle has trades and quant panels on the left, with a large torus on the right. The bottom has fill arrival and trace on the left and a four-part significance panel on the right. The torus occupies the dominant area without obscuring the surrounding technical panels.

The new frontend implements this organization. Additional controls for paper execution, provenance, risk, source and journal are necessary because the new app is interactive and must not misrepresent synthetic data as a live wallet. Product identity is TTRL; the source's third-party wallet name, original profit balance, social post and Android/player controls are not part of the new application.

Exact source typography, the torus generative algorithm, small blurred labels and interaction states cannot be recovered reliably from the clip. Visual comparison at matching dimensions remains an acceptance gate. Mobile reflow is an added implementation behavior, not something demonstrated by the original desktop terminal.

## 6. Strategy reconstruction: observations and inference

**Observed language:** complete sets below $1, first side followed later by an opposite side, holding residual inventory, ladder checks, skipped levels above the allowed pair cost, UP/DOWN outcomes and settlement results.

**Inferred mechanism:** buy one outcome when its ask is below the estimated fair probability; later buy the opposite outcome only if its acquisition cost combines with the held leg to form an acceptable complete-set cost. Aggregate matched quantity is the smaller of UP and DOWN holdings. Excess shares remain directional exposure.

For U UP shares and D DOWN shares:

- Complete sets = min(U, D).
- Residual exposure = |U − D|.
- Same-market UP+DOWN gross payout per matched set = $1 upon the assumed binary settlement.
- A potential net edge requires: first-leg cost + second-leg cost + both fees + other execution costs < $1.

Example: 100 UP shares at $0.42 and 100 DOWN shares at $0.55 cost $97 before fees. Under a cash-equivalent 0.05 × p(1−p) taker fee on each leg, fees total about $2.4555, leaving about $0.5445 before other costs. The apparent $3 gross spread is not the net profit. A first leg that never finds a hedge is not a guaranteed arbitrage and may lose its entire cost.

The exact original fair-probability model, directional sizing, priors, “shrink” method, timing distribution and liquidation behavior are unknown. The implementation uses documented independent assumptions, not a claim to reproduce secret strategy logic.

## 7. Implemented architecture and data flow

The included implementation is one local process with a single execution writer, SQLite transactions and a same-origin frontend API. This is sufficient to review state and accounting without introducing an unnecessary distributed system.

| Component | Implemented responsibility | Material limit |
| --- | --- | --- |
| Synthetic market feed | Seeded BTC/ETH spot path, binary books, fair assumption and 300-second rounds | Generated scenario; not historical exchange data |
| Market-data adapter | Fixed-origin Gamma metadata GET; both outcome CLOB book GETs; freshness gating | Separate read-only snapshots; no live execution or automatic stream |
| Paper execution | Limit/slippage guard, ask-depth walk, partial fills, cancelled unfilled quantity | No queue priority, latency or real taker share deduction |
| Risk gate | Buy notional, inventory cost cap, session loss stop, kill and validation | Local paper risk; no independent production watchdog |
| Strategy | Fee-aware first-side entries; delayed opposite leg under pair-cost constraint | Known fixture model, no empirical alpha validation |
| Portfolio | Decimal cash/cost/fees, paired/residual valuation and round payout | Synthetic resolution rather than venue/oracle redemption |
| Persistence | State, event and command response in one SQLite transaction | Single-operator local storage; production auth/HA/backups not configured |
| Audit | SHA-256 linked event journal, CSV export and verifier | Local edit detection, not externally signed evidence |
| Frontend | Source-derived panels, charts, animation, filters and functional controls | Browser-rendered QA blocked in this environment |

The main dashboard always labels its data synthetic. The public-data modal never supplies the paper strategy or changes its cash. Failure or a stale quote produces an error/empty live-book state rather than invented live values.

## 8. Verification actually completed

The saved test checkpoint contains **43 passing Python tests** across accounting/execution, HTTP controls and the read-only connector. A six-round synthetic integration run produced 106 fills and 12 settled asset-markets; cash was reconciled as initial cash − all fill costs including fees + settled payouts. The resulting journal chain verified.

The sample's net equity P&L was approximately $11.26 with about $8.98 in paper fees. These numbers describe one deliberately generated research scenario only. They are not backtested historical returns, a forecast, or evidence of the source video's claimed profits.

The React production build completed. A local probe returned the application root and API health successfully. The supported browser route showed “Site Unavailable,” and access to the alternate exposed preview route was blocked by client policy. Browser screenshots, visual matching, interaction tests and console validation therefore remain **blocked**. Build success is not being substituted for them.

## 9. Real-world blockers and next acceptance gates

Public Gamma metadata returned HTTP 200 during inspection. The CLOB `/time` probe returned HTTP 403. This establishes a connectivity limitation here; it does not prove the cause, the user's account eligibility, or that real books/trading work elsewhere. No bypass was attempted.

Before calling the application a production trading system, complete: authorized live feed and sequence-aware resynchronization; persistent raw-book recording and replay; exchange-accurate fee/fill modeling; independent probability validation; signed order lifecycle and ambiguous-submit reconciliation; official outcome resolution/redemption; production authentication/TLS/backups/monitoring; then tightly controlled operational testing. The detailed gate checklist is in `PRODUCTION_GATES.md`.

A dark animated frontend can be reproduced relatively directly. Reliable accounting and exchange reconciliation determine whether it is a real working trading system. The enclosed code begins that implementation with testable state transitions and explicit limits; it does not represent those remaining gates as already complete.

## 10. Primary documentation consulted

- Polymarket API overview: https://docs.polymarket.com/api-reference/predictions/overview
- Order-book endpoint: https://docs.polymarket.com/api-reference/market-data/get-order-book
- Fees and current category parameters: https://docs.polymarket.com/trading/fees

Read on 30 November 2026. Real integrations must retrieve the actual market parameters and revalidate them when the venue changes. The source recording itself remains the evidence for the visual observations; documentation supports the integration plan, not the claimed video performance.
