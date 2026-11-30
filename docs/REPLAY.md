# Recorded research replay

The research panel can load, scrub, play/pause at two frames per second, paginate and clear previously sampled observations. This is historical inspection: it never updates the paper ledger, starts a network observer or executes an order. It is not a raw tick archive, strategy backtest or venue matching simulator.

## Authority

The offline grant CLI accepts `--replay`, adding the separate `research.replay` scope. Every replay request requires both `polymarket.read` and `research.replay` for the exact slug. Source digest changes invalidate earlier grants. Queries are restricted to the approved account, registered device label and market; a newly issued valid replay grant may inspect that principal's older recordings. Other accounts/devices cannot be selected by request parameters.

POST `/api/research/replay` takes `{ "slug": "approved-market", "after": 0, "limit": 100 }`. The first page returns `through_id`, `next_after_id` and `has_more`; pass `through: through_id` and `after: next_after_id` for subsequent pages. This freezes the insertion boundary against newly arriving observations. It does not lock the underlying database against operator edits. Limits are 1–200 observations, nonnegative signed-64-bit cursors, exact slug and 2MiB per observation. Parameters use bound SQLite queries.

Binance and Coinbase comparison data is projected only when the requesting grant also authorizes its source scope. Stored object additions do not automatically enter the response. Credentials and founder keys are never part of the projection. The server rechecks authorization after reading the page; revocation during a read denies the whole response. Browser expiry and a two-second approval check clear loaded replay state. Downloaded data cannot be remotely unread or reliably erased from a third party's device.

## Determinism and integrity

Frames preserve observation IDs, captured receive timestamps, source book timestamps, transport and approved market identity. Canonical JSON SHA-256 links each frame to the preceding frame within the returned page; identical inputs and page boundaries give identical results. Pages start with a zero hash and are independently checksummed. These unsigned page checksums detect a content difference only against a previously retained checksum. They are not externally anchored proof against database rewriting and do not certify exchange authenticity or profitability.

No synthetic recording is inserted into a real research database to make the panel appear populated. If there are no approved recordings, the UI shows zero frames. Tests use isolated temporary SQLite data and ephemeral authority keys.

## Local verification

Tests exercise account/device/market isolation, source-scope filtering, absent approval, bad and overflow cursors, frozen insertion boundaries, stable and changed checksums, malformed JSON, revocation during read, ledger isolation and unauthenticated HTTP refusal. Full local Python regression and frontend build are required. CI remains disabled by owner instruction.

## Exact-frame diagnostics update

The sampled replay described above remains unchanged. A separate opt-in raw WebSocket archive now reconstructs books from exact accepted frame text; it does not yet replay strategy decisions/orders. See [RAW_RECORDING.md](RAW_RECORDING.md).
