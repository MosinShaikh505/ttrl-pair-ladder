# Crypto universe, candle education and strategy research

## Delivered scope

The original complete-set paper account remains BTC/ETH synthetic binary contracts. The new spot lab is separate: BTC, ETH, SOL, BNB, XRP, DOGE, ADA, AVAX, LINK and DOT use deterministic historical synthetic OHLCV examples. These are teaching fixtures, not current prices or approved live instruments.

The live discovery adapter queries Binance's fixed `/api/v3/exchangeInfo` endpoint and paginates validated active spot listings. It accepts uppercase ASCII symbol IDs of 3–24 characters, excludes non-TRADING/non-spot entries, reads at most 20MB and caps catalog size at 20,000 entries. This is provider-specific, constrained discovery, not complete global coverage of every coin, DEX, futures contract or jurisdiction.

Exact approved symbols can be analyzed using `/api/v3/klines`. Intervals: 1m, 5m, 15m, 1h, 4h and 1d; the current UI requests 5m. At most 120 bars are requested. Closed bars only, strict ordering, interval continuity, source recency and valid OHLCV are required. The latest unclosed bar is excluded. Requests use only GET and never send founder grants or registered credentials upstream. No public network connection was attempted without a founder grant; actual provider availability is not certified.

## Founder approval

The offline `grant` CLI adds `--universe` for `binance.universe` and repeated `--symbol SOLUSDT` / `--symbol DOGEUSDT` for `binance.candles`, binding up to fifty exact symbols. `--market` is now optional for a spot-only grant. Enrollment, expiry, signed mode, code digest and revocation still apply. Metadata-discovery permission is not candle or trading permission. New source modules participate in the code digest, so old grants must be reissued by the founder.

POST `/api/research/universe`: `{ "after": "", "limit": 50 }`, maximum 200 per page. Requires registered credential, signed universe scope and the local operator token. POST `/api/research/candles`: `{ "symbol": "SOLUSDT", "interval": "5m", "strategy": "ema_trend" }`, with exact signed symbol binding. Authorization is checked before and after external reads. Existing grants with only `binance.read` cannot activate these new scopes. No wildcard symbol grants, API keys, signer or exchange order endpoint are added.

## Fixed educational strategy rules

| Rule | Entry | Rule exit | Limitation |
| --- | --- | --- | --- |
| EMA trend | EMA12 above EMA26 | EMA12 below EMA26 | Whipsaws; level rule, not a crossover event detector |
| Simple RSI mean reversion | Simple 14-bar RSI below 30 | Above 55 | Not Wilder smoothing; falling markets can remain oversold |
| Breakout | Close above prior 20 highs | Close below prior 10 lows | False breaks; current bar excluded from comparison window |
| Buy/hold baseline | First eligible next-open entry | Test-end liquidation | Uses the same ten-percent virtual allocation; not 100% portfolio buy/hold |

The candle interpreter describes body, upper/lower wick, doji-like geometry and selected bullish engulfing bodies. It does not infer a certain subsequent move. Indicators include EMA12/26, simple RSI14 and simple ATR14. No fitted ML model, calibrated confidence score, news model or learned investment policy exists in this release.

POST `/api/lab/demo` selects an asset and strategy from the synthetic teaching catalog. It requires the local operator token, does not fetch exchange data and cannot change the paper wallet. In the UI, STRATEGY LAB opens the candle chart, rule, indicator state, simulated performance and eight short lessons.

## Causal simulation

A single long-only spot position uses ten percent of current virtual cash at entry; no leverage or shorting. Decisions see only prior closed candles, with entries/rule exits at the next open. Fees are 0.10% and slippage 0.05% each side. Illustrative stop is 2%, target 4%; buy/hold has no stop/target. A candle touching both levels exits at the stop first. Stop gaps use the worse of open/stop; target fills use the threshold conservatively. Final positions liquidate at the final close with friction.

These are fixed test assumptions, not recommended allocation/stop values. No order-book depth, queue, exchange fee schedule, real stop execution or market impact is modeled. Simulated returns are in-sample and cannot establish future returns. There is no automated capital deployment or strategy promotion.

Tests cover all ten fixtures/four rules, deterministic results, future-bar perturbation invariance of earlier equity curves, closed-bar validation, friction, grant denial before networking, revocation during reads, stale bars and interval gaps. Full local regression is 188 Python tests; wallet/Sites 16 tests and production build pass. CI not run. See [actual UI screenshots](../evidence/MULTIASSET_SCREENSHOTS.md).

## Health and watchdog

HEALTH polls protected `/api/health/detail` once per second. An independent half-second monitor checks the paper worker heartbeat. A started worker more than four seconds late blocks new run/order requests. If it can acquire the engine lock, the monitor pauses and kills a running paper session, writes a WATCHDOG journal event and persists atomically. Alert transitions are deduplicated into a bounded in-memory ring; they do not survive restart or send messages externally.

The UI displays heartbeat age, engine lock, startup-chain verification, paper mode, and research feed age/staleness without publishing protected quotes. Research remains isolated from synthetic execution. A missing research feed is not a live feed and is labeled NOT CONNECTED. A busy/deadlocked engine lock cannot be forcibly released by this in-process watchdog; process supervision is still needed. This is not an independent exchange risk gateway or cancel service.

## Official data contracts reviewed

- Binance REST API, exchange information and kline schema: https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md
- Investor education context: https://www.investor.gov/introduction-investing/investing-basics/investment-products/crypto-asset-related-investments

## Rolling historical evaluation

Fixed spot rules now support a defined train/select/test protocol and baseline comparison on synthetic or separately approved candles. This advances research evaluation only; no predictive model or independent real-market alpha is established. See [STRATEGY_EVALUATION.md](STRATEGY_EVALUATION.md).
