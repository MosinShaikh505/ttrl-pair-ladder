# Encrypted local backup and verified recovery

## Delivered boundary

The local operator can capture a consistent SQLite snapshot, encrypt it, verify it and restore it to a new path. The web API does not expose backup/download/restore endpoints. Founder signing keys, trust policy files and registered bearer credentials are external and are not included. Research observations inside the database are included and may be private; protect the passphrase and archive accordingly.

Install `requirements-authority.txt` for encrypted backups. The synthetic demo and startup integrity checks still use the Python standard library. Run the CLI from the project root:

```bash
python3 scripts/terminal_backup.py backup --db data/terminal.sqlite3 --out /secure/backups/terminal.ttrlbackup
python3 scripts/terminal_backup.py verify --backup /secure/backups/terminal.ttrlbackup
python3 scripts/terminal_backup.py restore --backup /secure/backups/terminal.ttrlbackup --out /secure/recovery/terminal.sqlite3
python3 -m backend.server --db /secure/recovery/terminal.sqlite3
```

The CLI prompts for a passphrase of at least sixteen characters, with confirmation on creation. No passphrase argument, environment variable, key file or secret output is used. Store the passphrase separately; there is no recovery backdoor. Keep protected offsite copies yourself; no upload or recurring backup schedule has been configured.

## Snapshot, encryption and publication

SQLite's online backup API copies committed pages, including the WAL, without copying a live main database file blindly. A thirty-second progress deadline and 128MiB snapshot limit bound this implementation. Both the file structure and all stored session journal chains are checked before sealing.

The envelope is `TTRLDB01`, sixteen random salt bytes, twelve random nonce bytes, then AES-256-GCM ciphertext/tag. The complete header is authenticated as additional data. The key is derived by scrypt N=32768, r=8, p=1, 32 bytes; randomness is regenerated for every backup. Wrong passphrases and modified authenticated content fail verification. The cryptographic library handles AES/GCM; no custom cipher is implemented.

Temporary snapshots are plaintext inside a private temporary directory. The final archive and restored database are mode 0600 on the tested Linux host. Temporary data is removed normally but not guaranteed securely erased from storage. Parent-directory access permissions remain an operator responsibility. Output uses a same-directory hard link followed by directory fsync on POSIX. Existing paths, symlinks and SQLite WAL/SHM/journal sidecar destinations are refused. Filesystems without required hard-link support fail rather than silently overwriting. Windows/filesystem portability is not yet certified.

## Restore and startup

Decryption/authentication, SQLite integrity, required table columns, basic accounting/clock fields, session references, JSON command records and every session's journal chain are verified. Restore publishes a new database only after those checks pass. It never overwrites the current database. Stop the intended server, start it explicitly with the new `--db` path and retain the original until owner review. Do not replace a running database or manually delete its WAL.

Engine startup now checks all persisted session chains before loading the selected account. Corrupt retained history or invalid basic accounting state prevents startup. The engine continues its existing safe restart policy: strategy is paused, while positions, killed state and idempotency records persist. A previously running account cannot silently resume buying because it was restored.

The state hashes and journal heads describe the captured snapshot. Startup intentionally rewrites the current session's `running` flag to false, so its saved-state hash may change after opening. Hash chains are local and unsigned. These checks do not reconcile all accounting from events, independently anchor the ledger, authenticate exchange data or make arbitrary local state rewriting impossible. External founder policy must be separately restored/distributed; research never auto-resumes. The code-version digest includes this recovery module, so earlier research grants require offline founder reissuance after this upgrade.

## Recovery drill evidence

[Recovery drill](../evidence/recovery-drill.json) captured two synthetic sessions and 76 journal events. The latest session had 30 fills at t+360, cash 9941.927890, and `running=true`. Decryption/restore returned identical snapshot proofs. Opening the restored engine preserved balances, fills and tick but set `running=false`. Reissuing an existing order idempotency key returned its saved response without adding a fill.

Focused tests cover WAL restore, all-session history, research-row preservation, encrypted bytes/permissions, wrong password, damaged ciphertext, existing destinations, sidecars, absent source, invalid state, old-session tampering, kill persistence and cleanup. Full local regression: 164 Python tests passed; CI not run. See [actual restored application screenshots](../evidence/RECOVERY_SCREENSHOTS.md).

## Optional owner-signed guarded restore

An offline checkpoint signer/public verifier now authenticates exact encrypted backup bytes. Restore accepts --checkpoint/--owner-public-key and independent latest-digest or stream/minimum-sequence guards, verifying and decrypting a single held ciphertext buffer. Default compatibility restore remains password-authenticated only. See [SIGNED_CHECKPOINTS.md](SIGNED_CHECKPOINTS.md).

## Stored report integrity

Startup/backup/restore verification now checks the bounded evaluation archive's canonical report and normalized dataset hashes. This is local unsigned integrity; owner-signed whole-backup checkpoints remain the separate independent-authentication option.
