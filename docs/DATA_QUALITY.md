# Quote-quality safety gate

Prepared by Mosin Liyakat Shaikh · 1 December 2026.

The research response now includes data_quality: a deterministic report on the current binary outcome quotes. It checks unique token/outcome mapping, matching book token IDs, finite non-boolean timestamps, each source age at most 15 seconds, future tolerance at most 2 seconds, pair timestamp difference at most 3 seconds and finite uncrossed binary top-of-book prices. Exact boundaries pass. The fixed three-second pair limit is a conservative local policy, not a venue-certified latency threshold.

PASS means these quote checks passed at server evaluation time. It does not establish active market lifecycle, full depth validity, permission, network health, queue position, correct resolution or profitability. Existing observed-paper checks still enforce lifecycle, depth, identity, received-at freshness, account ownership, risk and approvals. HTTP snapshots do not provide sequence numbers, so continuous feed-gap detection cannot be claimed. The stream adapter retains its separate resynchronization checks. A browser panel is a polled view; it can lag server enforcement.

The same quality assessor runs in ObservedPaper.book before virtual matching. Therefore individually fresh quotes whose timestamps differ by more than three seconds cannot be paired. Manual paper commands fail; a running automatic paper strategy catches the failure, pauses and drops job credentials. Existing cash, fills and unresolved inventory are preserved. There is no automatic restart, synthetic hedge or settlement. The module participates in strategy_digest, so previously signed research grants require renewal after this update. Official deployment licenses also bind runtime code and require renewal.

No extra network request, database scan, order submission or dependency is added by the quote assessor. Existing depth checks are retained. No claim is made about world-fastest performance.

## Reproduction

Run `python3 scripts/data_quality_drill.py` locally. It creates a disposable licensed/operator-authenticated HTTP server and mocked market provider. Initially aligned books pass, one virtual entry is recorded, then a four-second timestamp mismatch causes BLOCKED diagnostics and a strategy safety pause. It asserts exact account state preservation. evidence/data-quality-drill-proof.json records the actual run. This is mocked-provider functional evidence, not real-exchange uptime or a rendered screenshot.

Nine new Python tests cover the policy boundaries, stale/future/non-finite timestamps, identity, crossed quotes, immutability and unresolved-inventory preservation. Existing local suites and production frontend build are rerun; no CI is dispatched. New rendered screenshot remains pending under the previously observed browser preview access restriction; do not substitute a fabricated runtime image.
