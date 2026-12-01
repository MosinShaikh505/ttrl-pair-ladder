# Spot Testnet validation-only HMAC adapter

Prepared by Mosin Liyakat Shaikh · 1 December 2026.

The new standalone adapter can construct signed account-balance reads and LIMIT/GTC order-validation requests for USDT-quoted symbols. Its sole HTTPS origin is https://testnet.binance.vision. There is no configurable production host or matching-engine order/cancel/withdrawal route. Redirects are refused. POST /api/v3/order/test validates input/authentication without placing an order; remote validation is not a fill, fee/queue certification or strategy profit.

Only HMAC-SHA-256 is implemented in this adapter. RSA/Ed25519 registration, futures/options, streams and actual Spot submit/cancel/fill reconciliation remain unimplemented. The binary-market paper agent is not connected to this Spot adapter. No UI/API endpoint exposes private operations; this is an operator-invoked CLI utility, not an autonomous Binance worker.

## Credential entry after approved Testnet key creation

Run on the owner-controlled backend machine:

```
python3 scripts/configure_binance_testnet.py --out /private/binance-testnet.json
python3 scripts/binance_testnet_check.py --credentials-file /private/binance-testnet.json account
python3 scripts/binance_testnet_check.py --credentials-file /private/binance-testnet.json validate --symbol BTCUSDT --side BUY --quantity 0.0001 --price 100000
```

The example validation price/quantity are illustrative test inputs, not current market quotes or investment advice. Testnet may reject them under its current symbol filters. No matching-engine order is sent. Local validation notional is capped at exactly 50 USDT using high-precision arithmetic. This cap limits validation inputs, not real trading exposure.

The setup prompts for API key and secret using hidden input; neither belongs in chat, source, screenshots, logs or release ZIP. It refuses repository destinations and overwrites, creates private files with mode 0600, and performs no network request or activation. The loader requires explicit BINANCE_SPOT_TESTNET metadata, HMAC_SHA256 key type, bounded strict JSON and owner-only regular files on POSIX. Final symlinks and FIFOs are rejected on the verified Linux runtime. Other platform ACL handling is not certified. The secret is plaintext in the protected local file and process memory; a production secret manager/encrypted volume is separate work. Environment metadata cannot cryptographically distinguish a mistakenly supplied production key: enter only a key issued by the Spot Test Network.

## Request and failure behavior

Each signed operation first reads server time, requires a finite local clock and at most 30 seconds observed clock offset, then signs the exact URL-encoded payload with recvWindow=5000. Latency/asymmetric delay can still cause timestamp rejection; there is no automatic retry. Account output is normalized; the CLI prints asset count/canTrade rather than balances. Invalid/duplicate balance assets, nonstandard decimal strings, oversized/duplicate-key JSON and unexpected order-validation responses fail closed.

HTTP 401/403/418/429/451 and selected negative authentication/rate codes latch the client stopped. Later calls on that instance perform no requests. This is not a persistent global limiter, distributed quota service or scheduled retry/backoff manager; operators must respect provider restrictions before reconfiguration. No provider error body, full signed URL, API key or secret is put into raised errors. Runtime crash dumps, host instrumentation and file access remain operator responsibilities; source-distributed checks are not unpatchable.

## Evidence

22 adapter tests plus three setup tests cover signing/wire layout, fixed origin and forbidden routes, credential representation, redacted timeout/error handling, no retry, rate/auth stop, redirect refusal, clock skew, JSON/input/notional bounds, balance schema and private credential file behavior. The existing code-binding test also covers this module. scripts/binance_testnet_mock_drill.py verifies two signed request objects against a fake local transport and proves rate-denial latching. These tests use dummy credentials and NO authenticated Binance network traffic.

Latest clean-source report: evidence/binance-adapter-acceptance/clean-source-report.json. The earlier four actual public Testnet reads remain separately recorded in evidence/binance-testnet-public-checks.json. No API key has been created/configured, no authenticated live Testnet account/test-order request has passed, and no matching-engine order or real-money action was performed. New API-key creation confirmation remains pending. Historical screenshots and videos are not evidence for this adapter.

Module source participates in founder strategy_digest and the deployment runtime digest, so official code-bound approvals/licenses require renewal on this branch. CLI credential possession does not activate the web terminal or authorize real-money execution. Before any server/agent integration, enforce owner/operator permissions and independently review secret custody and private-account boundaries.

Official references checked 1 December 2026:
- https://developers.binance.com/en/docs/products/spot/testnet/rest-api
- https://developers.binance.com/en/docs/products/spot/rest-api
