# Database and ledger

Database: SQLite, created at `data/terminal.sqlite3` by default; WAL enabled. Financial arithmetic uses Python Decimal with six decimal places. State is JSON; authoritative events retain canonical JSON strings for reproducible linkage.

| Table | Fields | Purpose |
| --- | --- | --- |
| sessions | id PRIMARY KEY, state, created | Persistent account state; earlier sessions retained |
| events | seq PRIMARY KEY AUTOINCREMENT, session, kind, payload, prev, hash | Ordered command/execution/settlement/guard journal |
| commands | session, key, request, response | Accepted command response cache; unique global key index |

`events(session, seq)` is indexed. Command key uniqueness extends across sessions so a retried `new_session` cannot create a second account. Sessions do not have a schema-versioned migration framework yet.

## Hash rule

`SHA256(previous_hash + "|" + kind + "|" + canonical_payload_json)`; a fresh session starts with 64 zeroes. `encode()` fixes JSON key ordering and separators and rejects non-finite floats. The chain is local and can be recomputed by someone with database write access; it is not external proof or an independently signed receipt.

## Account state

Includes current tick, running/speed/killed flags, cash/initial/fees/realized costs, positions, per-tick consumed depth, cumulative fill count/high-water/drawdown, recent fills/history/trace, all settlement summaries and risk settings.

The journal is retained fully. Recent fills retain 500, SSE exposes the last 60, trace retains 80 and samples retain 600. Averages/medians are recent-window values; total fills and max drawdown are cumulative.

## Recovery and backup

Startup loads the newest account and forces `running=false`. Copy a closed database or use SQLite's online backup API; copying only the main file during WAL activity is not a reliable backup. Database files, WAL/SHM files and operator tokens must never enter source control. Backup automation, migration tooling, corruption recovery and restore drills remain production work.

## Research observations

`research_observations(id, account_id, device_id, grant_id, received_at, payload)` records accepted, validated public-data snapshots separately from synthetic positions and cash. Index: `(account_id, id)`. Payload contains provenance, source timestamps and normalized books/reference prices; it excludes client keys and signed grants. The table is not yet hash-chained, externally anchored, encrypted or subject to automated retention. It is not the raw stream recorder required for a real historical replay engine.


## Encrypted recovery checkpoint — 30 November 2026

Added local AES-256-GCM/scrypt SQLite backup, authenticated verification, restore to a new path, all-session journal/startup checks and a recovery drill. Restored balances and idempotency persist; strategy opens paused. No web backup endpoint, authority-key backup or offsite scheduling. 164 local Python tests pass; CI not run. See [recovery operations](docs/RECOVERY.md).

## Raw diagnostic archive

`raw_runs` binds recording metadata, counters/head and lifecycle status to account/device/grant/slug; `raw_frames` retains exact accepted WebSocket text, local sequence/receive time, saved view hash and previous/current digest per run. Quotas bound raw text to 32MiB globally. These tables are preserved in encrypted whole-DB backups, but raw semantic verification uses the independent reconstruction route. The paper ledger is unchanged.

## Observed-data virtual accounts

observed_paper_accounts is unique per owner account/device/slug; observed_paper_events records chained FILL events, and observed_paper_commands persists idempotent request/responses. Event, state and response updates are atomic. All observed account balances/inventory are reconstructed during startup and encrypted backup/restore verification. Payload quotas exclude SQLite overhead. See docs/OBSERVED_PAPER.md.

## Saved evaluation reports

research_evaluations stores owner account/device, symbol, interval, original creation time, code/runtime fingerprint, normalized dataset hash, canonical report hash and full report/input payload. Unique dataset/runtime identity deduplicates records per principal/symbol/interval. The archive is bounded and included in startup/encrypted backup integrity checks.
