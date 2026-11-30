# Actual multi-asset lab and health UI

The running React/Python application was opened in the supported browser preview. These are actual UI screenshots, not mockups or repository-page captures.

## SOL candle research

Opened STRATEGY LAB and verified SOL / EMA trend: closed OHLC candles, body/wick description, EMA12/26, simple RSI/ATR, rule state and a cost-adjusted in-sample simulation. The chart and prices are synthetic teaching fixtures, explicitly labeled not live.

![SOL candle and strategy lab](multiasset-screenshots/01-sol-candle-strategy-lab.jpg)

## DOGE strategy change

Changed Teaching asset to DOGE and Research strategy to RSI mean reversion. The candle chart and values changed. The latest rule state was WAIT; it did not submit a paper or real order.

![DOGE RSI teaching example](multiasset-screenshots/02-doge-rsi-lab.jpg)

## Health and watchdog

Opened HEALTH. The UI showed an active worker and sub-second heartbeat age, available engine lock, verified startup journal, and NOT CONNECTED research source. The old paper kill flag remained visible as KILLED; system health OK meant the worker was responsive, not that trading was armed.

![Actual health monitor](multiasset-screenshots/03-health-watchdog.jpg)

188 Python tests and 16 wallet/Sites tests pass locally; build passes. CI was not run. [Python evidence](multiasset-local-tests.txt) · [Strategy/data contract](../docs/MULTIASSET_STRATEGIES.md) · [Complete-system remaining gates](../docs/COMPLETE_SYSTEM_ROADMAP.md).

No real founder grant or live exchange data was provisioned for these screenshots. The real-data adapter was tested with mocked provider responses and ephemeral test authority. Physical mobile/native clients and real model training are not claimed.
