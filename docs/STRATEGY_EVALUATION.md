# Rolling out-of-sample rule evaluation — 1 December 2026

## Delivered scope

The strategy lab now evaluates four existing fixed long-only spot rules using a rolling, chronological protocol. It selects a rule using earlier candles and evaluates that frozen choice on later candles. The result includes normalized input candles, their SHA-256, train/test boundaries, training rankings, selected-rule and baseline test results, analytically compounded curves, drawdown and limitations.

This is historical rule selection, not training a machine-learning predictor, predicting the next candle or certifying profitable alpha. It does not validate the binary-contract pair-cost strategy, change automatic paper rules, promote an execution mode or submit any orders.

## Fixed protocol

- Input: 100–300 contiguous, strictly ordered closed OHLCV candles at one interval. The underlying source validates active spot symbol, envelope, freshness, gaps and unfinished bars before approved analysis.
- Training window: 60 bars; the existing simulator uses the first 30 as warmup and evaluates the later 30. Candidates are ema_trend, rsi_reversion, breakout and buy_hold.
- Selection: highest net training return, with alphabetical strategy-ID tie breaking. No test metric is used to select that fold's rule.
- Test window: the next 20 bars. Only the frozen selected rule and the fixed buy_hold baseline are evaluated. Thirty prior bars are provided solely as indicator warmup; no test-period capital is allocated before its first bar.
- Advance: 20 bars per fold, with a rolling 60-bar training history. Earlier test bars may become later training data after they are observable. Test windows do not overlap. At least two complete folds are required; incomplete tail candles are reported as unused.
- Existing simulator assumptions: 10% cash allocation per entry; 0.10% fee and 0.05% slippage each side; illustrative 2% stop and 4% target for active rules; stop-first if both thresholds touch. Signals use earlier closed candles and execution uses the following open.
- Positions, account capital and indicator state are reset per fold; positions are liquidated at fold end. The displayed aggregate compounds fold return factors analytically and stitches scaled fold curves. It is not a replay of one uninterrupted real account. Warmup is limited and indicator initialization can affect results.
- The buy_hold baseline uses the same 10% allocation and friction. It is not full-capital buy-and-hold. A separate cash baseline is zero return.

The evaluation is bounded to two concurrent jobs. Numeric simulation failures/nonfinite outputs are refused rather than published as valid metrics. Protocol data returned to a caller is copied; editing a report cannot mutate subsequent evaluation configuration.

## User surfaces and approvals

`POST /api/lab/evaluate` accepts a synthetic teaching asset and requires the normal owner deployment and operator session/token. The response is visibly synthetic and does not contact a provider. The Strategy Lab includes a RUN WALK-FORWARD CHECK button and fold table.

`POST /api/research/evaluate` accepts an exact approved spot symbol and supported interval (UI uses 5m). It additionally requires registered client credentials and exact-symbol binance.candles plus research.evaluate scopes. The founder CLI adds --evaluate; --symbol approval is still separately required. Before source work, after source work and before publication, relevant permissions are rechecked. Revocation during evaluation denies the result. The source-data panel displays this control only as approved historical research; it cannot unlock investing or signing.

The current approved source adapter fetches at most 120 klines. If one is unfinished, 119 closed bars yield two complete test folds and 19 unused tail bars. At a 5-minute interval this is a short sample, not broad regime coverage. The low-level evaluator supports up to 300 bars for local research; no larger dataset warehouse or historical ingestion service is claimed. Changed backend code requires fresh owner deployment/research approvals.

## What the results mean

A successful report means the defined computation completed with the declared historical split. It does not establish statistical significance, independent venue validation, causal economic advantage, future profitability or suitability for investment. Report curves are closing-mark simulations, not intrabar risk bounds; real spreads, queues, fees, latency, liquidity, gaps and corporate/protocol events can differ. Floating-point simulation metrics are separate from the Decimal paper-accounting engine.

Repeatedly changing the candidate set/protocol after examining test results can still overfit the research process. A broader frozen protocol, untouched confirmation dataset, longer multi-regime histories, multiple-testing controls and independent review remain open. Source provenance/coverage and truthful closed-bar labels must be established separately; the dataset hash identifies bytes/normalized values, not truthfulness.

## Evidence

334 Python tests, 16 JavaScript tests and the production build pass locally. See [local test output](../evidence/evaluation-local-tests.txt) and [local HTTP proof](../evidence/evaluation-drill-proof.json). Tests alter later candles and confirm earlier fold selection/results remain identical; alter the current test window and confirm that fold's training ranking/selection remain identical; reject gaps, insufficient rows, nonfinite outputs and excess capacity; and check missing scopes and revocation during computation.

`python3 scripts/evaluation_drill.py` uses disposable authority/operator credentials, real local HTTP login/evaluation routes and mocked provider data. It confirms identical dataset/selection on repeat and unchanged synthetic account cash/journal. The proof includes the test input so the computation is reproducible. No public-exchange validation, trained model, new credentials on production, real orders or CI is involved.

The UI compiles with the production build. No new rendered screenshot is claimed because the browser-to-environment preview connection was unavailable at earlier checkpoints. Existing runtime screenshots are historical, not evidence of this new panel.

Methodological reference: https://www.freqtrade.io/en/stable/lookahead-analysis/ explains how future-candle access can falsify backtests. It is not an external certification of this implementation.

## Follow-up: approved report archive

Approved-symbol results now persist with scoped history, input/hash provenance, local reproduction and JSON export. Synthetic lessons remain ephemeral. See [EVALUATION_ARCHIVE.md](EVALUATION_ARCHIVE.md) for identity/runtime limits and offline verification.
