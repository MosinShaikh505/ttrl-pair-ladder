# Product requirements

## Objective

Provide a reviewable research terminal for asynchronous pair-ladder strategies in binary prediction markets, with source-derived visuals and an inspectable accounting engine. Initial delivery is synthetic paper trading. Production own-account execution is a later milestone with separate acceptance gates.

## User and primary journey

The first user is a single local operator. Start the included program, inspect provenance, run or manually step the scenario, submit a paper order, inspect fills and inventory, pause or kill execution, and export the journal. New sessions retain earlier accounts.

## Implemented scope

- BTC/ETH synthetic 5-minute UP/DOWN markets and seeded replay.
- Fee-aware first-leg and asynchronous hedge strategy.
- Whole-share marketable limit buys, partial fills and per-tick depth accounting.
- Cost/exposure/loss limits and kill semantics.
- Decimal portfolio accounting and synthetic settlement.
- Persistent SQLite sessions, globally idempotent commands and linked journal export.
- Dense React terminal and separate live public-data snapshot reader.

## Excluded from release claims

Live signed orders, a funded wallet, real oracle redemption, recorded real-market backtesting, proven profitability, trained neural prediction, multi-user authentication, public production hosting and pixel-perfect visual certification.

## Acceptance requirements

| ID | Requirement | Evidence |
| --- | --- | --- |
| R1 | No invented starting profit | Fresh-account unit test |
| R2 | Cash conserves across fills and settlement | Decimal reconciliation and 6-round integration test |
| R3 | Retried command cannot execute twice | Idempotency tests, including new-session retry |
| R4 | Invalid/stale/crossed data cannot fill | Engine and provider tests |
| R5 | Kill and risk caps block new buys | Risk tests |
| R6 | Restart retains state and pauses automation | Restart test |
| R7 | Browser frontend works and matches source | BLOCKED: rendered visual and interaction QA required |
| R8 | Real live data is verified | OPEN: CLOB connectivity and stream/replay validation required |

Detailed production gates are in `docs/PRODUCTION_GATES.md`.


## Multi-asset strategy and health checkpoint — 30 November 2026

Added a separate ten-asset synthetic spot lab, four causal fixed strategy rules, OHLCV interpretation, approved Binance symbol discovery/candle reads and an independent local paper-worker watchdog. Existing binary-wallet accounting remains BTC/ETH. Spot scopes bind exact symbols; live execution stays disabled. 188 Python and 16 JS tests/build pass; actual SOL, DOGE and health screenshots captured. See [strategy contract](docs/MULTIASSET_STRATEGIES.md), [screenshots](evidence/MULTIASSET_SCREENSHOTS.md) and [remaining complete-system scope](docs/COMPLETE_SYSTEM_ROADMAP.md). This is not trained AI or complete live global crypto coverage. CI not run.
