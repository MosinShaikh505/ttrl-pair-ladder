# Exact WebSocket recording and reconstruction — 1 December 2026

## Delivered scope

An owner-approved market WebSocket observer can now opt into a separate raw-frame archive. The existing sampled normalized replay stays available. This archive stores exact accepted text frame bytes, receive timestamps, market condition/token/outcome mapping, sequence numbers local to the recorder, per-frame rebuilt-view hashes and a chained SHA-256 head. Initial one-sided snapshots are retained, allowing two-sided books and subsequent deltas to be reconstructed in arrival order.

The archive covers accepted market WebSocket data frames. It excludes PONG control messages, rejected/invalid frames, public HTTP snapshots and comparison feeds. It cannot prove that the venue delivered every event, recover events never received or provide a venue sequence counter. The observer still reconnects every 60 seconds for fresh full snapshots; each connection is a separate recording run. No gap-free dataset or live-strategy equivalence is claimed.

## Approval and API

The offline founder issuer adds `--raw` for the separate `research.raw` scope. Recording requires `polymarket.read`, `polymarket.stream` and `research.raw` for the exact approved market. Start observation with `stream:true,record_raw:true`; recording is off by default and cannot be enabled for HTTP polling. Re-issue approvals after this source/digest change; a signed research grant never enables financial execution.

Listing/reconstruction require the operator cookie/CSRF boundary plus current exact-market `polymarket.read`, `research.replay` and `research.raw` grants. A grant for another device/account/market cannot access the recording. Revocation/expiry are checked before work and again before publishing a reconstructed result. Recording rechecks permissions after receive and before persistence/publication. Server credentials and founder grants are never sent to the venue or stored in raw frames by this implementation.

- `POST /api/research/raw/runs` with `{ "slug": "exact-approved-market" }` lists at most 100 scoped runs.
- `POST /api/research/raw/verify` with `{ "slug": "exact-approved-market", "run_id": "32-character-run-id" }` verifies and reconstructs a stopped/ended/failed/interrupted run. Active runs must be stopped first. The response returns frame/view counts, byte count, final historical book and checksum head; no order is sent.
- The data-source panel adds an opt-in recording checkbox and a scoped recording list/rebuild control. Parent research-grant expiry/revocation and operator-session loss clear the protected panel.

## Resource and failure bounds

| Bound | Current limit |
| --- | --- |
| One frame | 1 MiB |
| One recording run | 4 MiB and 500 accepted frames |
| Total archived raw text | 32 MiB |
| Retained runs | 100 |
| Concurrent reconstruction jobs | 2 |
| Reconstruction time check | 5 seconds, checked between frames and events |

The byte quota counts archived raw UTF-8 payloads, not total SQLite/WAL/index storage. Existing book-depth and batch-size limits remain. These are short diagnostic recordings, not an unbounded historical data warehouse. On quota exhaustion the observer halts and stops automatic retries rather than silently discarding frames. No automatic destructive pruning is performed; storage lifecycle/export/retention automation remains open. Final status identifies interrupted/failed/stopped recordings; a verified empty or partial run is not a complete two-sided market dataset.

A process restart marks unfinished recordings INTERRUPTED. It does not resume the subscription or silently treat a recovered prefix as continuous. Encrypted whole-database backups preserve these tables; raw frames are independently checked through reconstruction after restore with renewed permissions. Existing backup verification does not certify raw-frame semantics by itself.

Checksums detect local edits, truncation and view mismatches against the saved head. They are unsigned and locally stored. A database administrator can rewrite both data and hashes; independent off-host anchors and venue provenance remain open. No licensing, hardware attestation or financial reconciliation claim follows from a matching checksum.

## Verification

Fresh local tests: 257 Python tests, 12 wallet tests, 4 Sites tests and the production build pass. New tests include frame-byte retention, snapshots/deltas, repeatability, tamper/truncation/metadata detection, account/device/market isolation, missing scopes, revocation during reconstruction, receive-clock regression, interrupted runs, quota handling and bounded verification capacity/time.

`python3 scripts/raw_archive_drill.py` uses a real local WebSocket server, disposable authority and synthetic messages. It verifies three exact frames/two reconstructed views and unchanged paper cash/journal. It never calls public exchanges. See [machine-readable proof](../evidence/raw-recording-proof.json) and [local test output](../evidence/raw-recording-local-tests.txt). No CI was run.

The browser-to-environment loopback preview was unavailable at the previous checkpoint. No new rendered browser screenshot is claimed for this revision; screenshots from earlier revisions remain historical evidence. The local protocol drill is machine-readable runtime evidence, not a UI screenshot or sustained public-feed test.
