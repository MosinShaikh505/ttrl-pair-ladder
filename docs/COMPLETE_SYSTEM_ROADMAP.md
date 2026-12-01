# Approved complete-system scope and remaining work

The owner approved all six delivery areas plus broad crypto and strategy learning. This document distinguishes implemented components from remaining acceptance work. A component implementation is not production certification.

| Area | Implemented now | Remaining acceptance work |
| --- | --- | --- |
| Health and safety | Heartbeat watchdog, run/order stale-worker gate, bounded alerts, feed age/stale display, startup integrity, actual UI verification | External process supervisor, durable alerts, delivery destinations, fault/load drills and independent exchange risk gateway |
| Discovery and rotation | Scoped Binance spot catalog pages; exact-symbol closed-candle reads; existing exact-slug Gamma discovery | Automatic binary round discovery/rotation within signed policies; live provider/region and clock verification |
| Recording and replay | Scoped sampled normalized replay, frozen pagination, checksums | Raw event archive, connection epochs, deterministic full-depth replay and gap evidence; sampled pages are not raw ticks |
| Paper on real data | Approved candle analysis plus separately granted manual virtual BUY/SELL on observed books, consumed-depth tracking and journal reconstruction | Sustained real-feed datasets, automated strategy/shadow execution, venue fee/queue matching certification and official settlement |
| Founder console | Offline encrypted signing CLI, registered bearer enrollment, scopes, expiry/revocation; new exact spot symbols | Hardware/device-key authentication, passkey authority UI, secure remote policy distribution and audit review |
| Desktop and mobile | Browser terminal, locally verified controls, responsive lab layout | Native clients, signed APK/EXE/IPA, secure storage, physical-device tests and store/update channels |
| Multi-asset learning | Ten synthetic teaching fixtures, four versioned fixed rules, OHLCV validation, candle anatomy and indicators | More providers/instruments, research registry, real training datasets, walk-forward evaluation and any validated ML model |

## Research and training acceptance sequence

1. Obtain approved real datasets with source IDs, exchange/receive timestamps, listing/delisting history, gaps and versioned immutable checksums. Retain failed/delisted instruments to assess survivorship bias.
2. Define the target and horizon separately for spot, perpetuals and binary contracts. Pair-payout accounting cannot be reused for a spot coin.
3. Build features only from data available at the decision timestamp; exclude unfinished bars and align decision/execution latency. Preserve untouched chronological train/validation/test partitions; account for overlapping labels.
4. Evaluate fixed rules and any fitted candidate against no-trade and matching-exposure buy/hold baselines. Include friction, turnover, worst drawdown, downside tails, regime stress, calibration when forecasting probabilities and data-quality failure cases.
5. Freeze a version before forward paper testing. Do not promote a candidate because it looks profitable in the teaching fixture or because one backtest wins. Separate model approval from market/data grants and capital authority.
6. Advance only after owner-reviewed evidence and external account/region/platform prerequisites. Live execution stays disabled until a separately implemented, reviewed signer/risk/reconciliation path exists.

There is no promise to implement every possible trading strategy or predict future prices with certainty. Native signing, actual founder identity provisioning and real exchange/account access remain external prerequisites, not invented completed work. CI stays off until the owner changes that instruction.

## Observation rotation checkpoint

Finite approved observation rotation is implemented with safe market-boundary pause and retained inventory. Automated strategy rearming, official settlement, cross-market capital allocation, sustained venue certification and native clients remain open. See MARKET_ROTATION.md.
