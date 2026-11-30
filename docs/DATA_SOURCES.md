# Live-data sources and current transport

| Data | Provider | Purpose | Implemented |
| --- | --- | --- | --- |
| Market identity/outcomes/token IDs/start/end/rules | Polymarket Gamma, `https://gamma-api.polymarket.com/markets?slug=...` | Discover the exact approved market | Permission-gated GET |
| UP/DOWN bids, asks and visible quantities | Polymarket CLOB, `https://clob.polymarket.com/book?token_id=...` | Observe executable prediction-market prices | Both outcome snapshots, every 5 seconds after approval |
| BTC/USD and ETH/USD spot | Coinbase Exchange, `https://api.exchange.coinbase.com/products/BTC-USD/ticker` and ETH-USD equivalent | Optional independent comparison only | GET every observation when `spot.read` is approved |
| Settlement reference | Exact source stated in the selected market's rules / `resolutionSource` metadata | Determine the market's official settlement reference | Metadata captured and displayed; direct oracle ingestion not implemented |
| Account fills, balances, order acknowledgements | Authenticated venue order/account interfaces | Actual live reconciliation | Not implemented; no funded account linked |

## Simultaneous observation

After the founder grants a specific market, the server fetches its metadata, validates both outcome books and optionally fetches both spot products, then records the accepted observation with account/device/grant ID and receive time. These requests are collected in one observation cycle but are **not simultaneous exchange ticks**: each provider has its own source timestamp. Current transport is 5-second HTTPS polling, not an exchange WebSocket stream or a guaranteed-latency feed.

Books and spot values expire after 15 seconds. Stale/non-finite/crossed books, a wrong token/condition, or a provider returning a different slug cannot become a valid observation. Scope, revocation and code identity are checked before requests and again before publication. HTTP 401/403/429 stops automatic retries and requires an authorized restart; no alternate route or proxy bypass is attempted.

The synthetic main account remains separate. Reading live data does not alter its cash, fills or settlement. Provider failure never becomes synthetic data labelled live.

## Settlement must follow each market

Some Polymarket BTC 5-minute rules specify Chainlink BTC/USD, while other rules can specify a TWAP stream or other exact criteria. Never infer an official outcome from a Coinbase or Binance comparison quote. The integration must parse and verify the selected market's actual rule and official resolution; this release does not yet ingest or validate oracle proofs, resolve disputes or redeem collateral.

Examples inspected on 30 November 2026 demonstrate that the resolution source can differ even within short-duration crypto markets. Examples are illustrative historical market rules, not approved active-market selections:

- https://polymarket.com/event/btc-updown-5m-1771499700/btc-updown-5m-1771499700
- https://polymarket.com/bn/event/btc-updown-5m-1789186200

## Connectivity status

Earlier environment probes returned 200 from Gamma metadata and 403 from CLOB `/time`. The new worker and access paths are verified with controlled provider fixtures. No authenticated real account, actual founder grant or continuous real-data session has been provisioned in this environment. End-to-end live connectivity is not certified.

The public data APIs do not require a trading private key for these reads; actual availability, rate limits and provider access terms still apply. No paid oracle service is activated here.

## Next transport milestone

Adopt Polymarket's documented market stream for book/price/tick-size/lifecycle events, with source-aware normalization, resubscription, full-book resync, gap and freshness detection. Keep HTTP snapshots for initial state/recovery where supported. Coinbase's documented market-data WebSocket can provide lower-latency comparison ticks. Neither stream is labelled implemented in the current release.

Official references:

- https://docs.polymarket.com/api-reference/predictions/overview
- https://docs.polymarket.com/market-data/market-details
- https://docs.polymarket.com/market-data/realtime-data
- https://docs.polymarket.com/concepts/resolution
- https://docs.cdp.coinbase.com/exchange/introduction/welcome

## Additional sources

Binance `https://api.binance.com/api/v3/aggTrades` supplies optional BTCUSDT/ETHUSDT/BNBUSDT comparison trades. Trust Wallet supplies user-initiated injected-provider account/native balance snapshots on ETH/BNB. Wallet data is not an independent settlement oracle or a server-verified portfolio. These integrations require extra scopes; see `BINANCE_TRUST_WALLET.md`.
