# Binance test status · 1 December 2026

Prepared by Mosin Liyakat Shaikh · T TECHNOLOGY RESEARCH LAB.

## Actual live public checks

From this execution environment, HTTPS GET requests to https://testnet.binance.vision/api/v3/ping, /api/v3/time, /api/v3/exchangeInfo?symbol=BTCUSDT and /api/v3/depth?symbol=BTCUSDT&limit=5 returned HTTP 200 and passed basic JSON/schema checks. Evidence: evidence/binance-testnet-public-checks.json. These are real unauthenticated Spot Testnet reads, not mocked responses. They do not establish sustained uptime, private-account authentication, order lifecycle or agent execution on Binance.

The official browser page showed a signed-in test user with no API keys. An HMAC-SHA-256 creation form was prepared with description TTRL-Spot-Test; its visible permissions were TRADE, USER_DATA and USER_STREAM. Generate was NOT submitted. No API credential has been generated, read, configured, committed or included in this evidence. New persistent API access requires explicit confirmation at the final browser action. No login secrets should be shared in chat.

Binance supports HMAC-SHA-256, RSA and Ed25519 authentication. HMAC uses an account-issued secret; asymmetric variants require a locally generated private key and registered public key. Documentation examples are not a usable shared credential inventory. One correctly registered key type is sufficient for its supported interface; creating all types does not prove all product integrations.

## Not completed

- Authenticated account/balance and trading-history requests.
- Signed test-order validation, testnet submit/cancel/fill reconciliation, user-data stream lifecycle and permission-negative tests.
- Futures, COIN-M, options or all-product adapter certification.
- Agentic Binance trading: current agent draft processes mocked binary-market virtual accounts, not Binance spot execution.
- Sustained real-feed operation, final rendered demo screenshots and 3-minute recording.

No real-money order, CI run, account withdrawal/deposit or production-key configuration was performed. Current BinanceReader remains public-only. A standalone HMAC account/test-order-validation adapter is now locally mock-tested; actual submit/cancel and authenticated exchange verification remain unimplemented/pending. See docs/BINANCE_TESTNET_ADAPTER.md. Do not put a real-account key into it as a fallback.

Official references checked today:
- https://github.com/binance/binance-spot-api-docs/blob/master/testnet/general-info.md
- https://developers.binance.com/en/docs/products/derivatives-trading-usds-futures/general-info

The Spot test-network account and credentials are separate from product-specific futures/demo integrations. The USD-M documentation lists https://demo-fapi.binance.com for its testnet REST base; that product was not tested here.
