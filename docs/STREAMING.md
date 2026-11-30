# Founder-approved market streaming

This milestone adds public Polymarket CLOB market WebSocket ingestion. It is an alternative to the five-second HTTP observer, isolated from synthetic paper execution. No real orders, signatures, custody or withdrawals are implemented.

## Approval and operation

Install `requirements-authority.txt` and `requirements-streaming.txt` for research. Demo remains usable without either optional package. The offline founder grant tool accepts `--stream`, adding `polymarket.stream`; existing grants cannot activate the stream. A grant still requires an exact market, registered bearer credential, code digest and expiry. The updated digest invalidates earlier code-version grants. There is no online grant issuer.

The research panel selects WebSocket mode only when approved. POST `/api/live` accepts `stream: true`. Stream mode excludes bundled Coinbase/Binance polling so slow comparison requests do not block book reception. Binance's independent approved snapshot button and the Trust Wallet read-only panel remain available. The browser fetches authorized snapshots every 500ms while stream mode is selected; this is not a measured end-to-end latency guarantee.

## Transport and validation

The fixed upstream is `wss://ws-subscriptions-clob.polymarket.com/ws/market`. Discovery uses the existing fixed Gamma endpoint. Credentials and grants never leave this server for either provider. Subscription includes only the two discovered outcome identifiers. Application PING is sent every ten seconds; PONG does not refresh a book.

Both initial full book snapshots are required. Price-change batches update exact Decimal levels and remove zero-size levels. Unknown tokens, wrong market identity, timestamp regression, invalid numeric values, crossed books and deltas before a full snapshot reject the connection. Full books are retained to apply deeper updates correctly; only fifteen levels per side are exposed. Limits: 1MiB frames, sixteen queued frames, 1,000 events per batch, 10,000 levels per side. A malformed batch is never published.

Every receive is bracketed by fresh grant checks, including revocation and expiry. The receive timeout is 500ms; initial HTTPS discovery and connection setup may each take up to seven seconds, with permission rechecked afterward. Stop and replacement use generation checks to prevent old workers publishing into new jobs. Graceful shutdown closes the connection. Freshness checks suppress both books if either source timestamp exceeds fifteen seconds, including during silence.

Disconnected or rejected sessions clear published books. Transient failures retry on the existing five-second worker schedule. Each session lasts at most sixty seconds before clearing books and resubscribing for fresh full snapshots. HTTP/handshake 401, 403, 418, 429 and 451 stop automatic retry. No alternate provider route is attempted to bypass a denial. The protocol does not document a sequence counter: timestamp checks and periodic resync cannot prove that every intermediate event was received.

Normalized observations persist at most twice per second into the separate `research_observations` table. This is sampled research evidence, not a raw tick replay archive. No credentials are recorded. Paper balances and journal are unaffected. Research storage retention remains an operator responsibility.

## Evidence and limits

Local tests cover initial synchronization, delta insertion/removal, atomic rejection, stale views, identity and numeric validation, timestamp ordering, scope refusal, revocation during receive, stop generation and accounting isolation. Full Python regression, wallet tests, Sites packaging tests and production build run locally; CI is not run.

Public exchange connectivity, real-device rendering, sustained production load, oracle ingestion and native installers remain unverified. No global speed claim is supported.

Official protocol reference: https://docs.polymarket.com/market-data/realtime-data
Client reference: https://websockets.readthedocs.io/en/16.0/reference/sync/client.html
