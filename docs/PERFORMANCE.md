# Runtime performance checkpoint

This is a measured local optimization of the existing Python research runtime. It is not a world-fastest claim, HFT certification, real exchange latency result or a replacement for native/mobile/browser testing.

## Reproducible comparison

Baseline code: repository commit `1b2653b7c2e8a227cadec82a497df951935643de`. Baseline was measured before changing runtime modules. Both runs used Python 3.12.14 on the same Linux environment, 80 repeated samples (26 for uncached full snapshots), an engine seeded through 1,800 synthetic ticks and 353 journal events. The protected all-source read benchmark uses 10 observations with a deliberately mocked 10ms delay per public request; no live network calls are made.

| Operation | Before p50 | After p50 | Before / after |
| --- | --- | --- | --- |
| Repeated unchanged public frame | 11.3317 ms | 0.1560 ms | 72.65× |
| Warm deterministic fixture tick | 0.1788 ms | 0.0269 ms | 6.64× |
| All-source observation, 10ms mock RTT | 85.0382 ms | 24.2830 ms | 3.50× |
| Uncached full snapshot | 7.9811 ms | 7.4486 ms | 1.07× |

Raw p50/p95/min/max, sample counts and workload conditions are in `evidence/performance-before.json`, `performance-after.json` and `performance-comparison.json`. CPU scheduling, Python/runtime/filesystem and concurrent host load affect repeatability. Ratios apply to these operations and this workload only. The public-frame case is deliberately an unchanged, warmed state shared by multiple viewers; a changed state still rebuilds and verifies the full snapshot.

## Implemented changes

1. **Shared immutable public snapshot serialization.** `PublicSnapshotHub` builds paper JSON once per committed revision/database mutation. Other viewers reuse that serialized core. Public capability metadata is refreshed separately; protected research grants are never cached.
2. **Invalidate on database changes.** Cache keys include engine revision, SQLite connection total_changes and PRAGMA data_version. Tests modify the journal through the same connection and an external connection; both force a full rebuild and expose failed journal verification.
3. **Event-driven SSE wakeup.** Successful persistence increments the in-memory revision and notifies waiting viewers. Unchanged states emit a small comment heartbeat instead of a repeated full JSON payload. Active state changes still deliver full snapshots. A maximum of 16 SSE clients is enforced per process.
4. **Bounded parallel public reads.** UP/DOWN book requests run together; the independent Polymarket, Coinbase and Binance source jobs overlap. Individual provider batches use at most 3 workers. Scoped executors join all in-flight calls before returning; all identity, scope, freshness and post-request revocation checks remain.
5. **Bounded immutable scenario-path cache.** Up to 16 deterministic round paths are retained internally. Each fixture invocation still constructs independent books and exposes only the current tick's values. A 600-tick output digest exactly matches the preoptimization version.
6. **Operator performance endpoint.** GET `/api/performance` requires the process operator token and reports bounded cache/build/observation counters. It contains no live credentials, market records or claim of exchange-side latency.

## Accounting and approval preservation

The 600-tick fixture digest is unchanged: `825e46cd6adf873dc1cd090b0681a982761006f2c53887858b67ce80c56f1501`. The benchmark's equity is unchanged at $10,011.264871 from the same synthetic scenario; this is correctness evidence, not an expected return. Decimal accounting, transaction atomicity, full journal verification on snapshot rebuild, kill limits and idempotency are preserved.

The public cache contains no research quotes. Founder grants are rechecked before provider work, again before publication and on every protected read. Public capability metadata is not an authorization decision. Changes to the performance/concurrency backend files also invalidate earlier code-bound grants.

A cached frame assumes application state is mutated through Engine commands/advance/persistence. Unsupported external mutation of in-memory dictionaries is not a public API. External SQLite writes invalidate the cache but editing the database and rewriting all hash links remains outside the local chain's guarantees.

## Network and operational limits

This remains a single-process local service with a single serialized SQLite execution writer. The per-batch concurrency limit is not a global worker/tenant quota; multiple simultaneous independent HTTP requests may create additional scoped pools. There is no shared HTTP connection pool, TLS/session latency guarantee, FPGA/GPU path or native execution engine in this checkpoint.

Live research still uses 5-second HTTP snapshot cycles. Parallel fetching reduces request completion time; it does not convert the source to a WebSocket stream or make source timestamps simultaneous. Official source/rate restrictions, 7-second per-call network timeouts and stale-data gates remain. Market WebSocket ingestion, sequence-aware recovery, production deployment, native desktop/mobile binaries, live signing and venue settlement remain open.

The paused-stream wire reduction in the comparison file is a calculation using the observed 176,716-byte frame and a 13-byte heartbeat. It is not an instrumented bandwidth benchmark. It includes one full frame plus 59 heartbeats, compared to 60 full frames.

## Verification and reproduction

123 Python tests passed locally, including cache isolation, external-database invalidation, revocation while public state is cached, immutable/bounded fixtures, bounded concurrency, outcome-book validation and committed-change wakeup. CI and GitHub Actions were not run.

```sh
python3 -m pip install -r requirements-authority.txt
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 scripts/benchmark_runtime.py --label local --output evidence/performance-local.json --iterations 80
```

The benchmark uses temporary databases, ephemeral test grant keys and mocked provider calls. It does not provision a founder identity or connect a funded account. Existing frontend build and wallet-adapter results describe the previous unchanged frontend; no browser/native performance result is asserted.
