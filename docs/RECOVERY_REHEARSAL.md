# Isolated signed recovery rehearsal

Prepared by Mosin Liyakat Shaikh · 1 December 2026.

The operator can now prove that an owner-signed encrypted backup restores, opens and reconciles in a temporary directory without providing the production database path. No server, network client, signer, execution worker or scheduler is started. The restored copy is discarded on success or failure. This is an on-demand command, not a scheduled backup or hosted disaster-recovery service.

```
python3 scripts/recovery_rehearsal.py --backup /private/archive.ttrlbackup --checkpoint /private/latest.checkpoint --owner-public-key /private/owner-public.json --expected-checkpoint-sha256 TRUSTED_LATEST_RECEIPT_HASH --report /private/new-rehearsal-report.json
```

The passphrase is prompted locally, never passed on the command line or included in the report. The report destination must be new; existing paths are never overwritten. Reports are created with private file permissions. Supply the latest checkpoint digest and owner public key through independently trusted custody. A digest taken from the same untrusted bundle does not establish freshness. The routine holds bounded encrypted archive, receipt and public-key bytes once; signed restore authenticates those exact bytes before decryption.

The restored verification digest must equal the proof digest signed in the checkpoint. Engine startup is then exercised on the temporary copy. Journal heads, command count, session count, observed-paper account verification, saved evaluation verification, accounting reconstruction and all persisted session fields except running must match. The currently selected session must be paused. An older inactive session may retain its historical running field, but no worker is launched and it cannot execute. No automatic hedge, settlement or account reset is attempted.

The returned report contains artifact/checkpoint/owner fingerprints, sequence, record counts, elapsed local time and preservation booleans. It omits passphrases, account balances, account/session identities, original paths and owner private keys. It is an unsigned local result, not an independent attestation. OS temporary-file removal is not cryptographic secure erasure; use an encrypted local volume for sensitive data. The passphrase and decrypted data exist in process memory during verification.

Seven tests verify successful preservation/cleanup, mandatory latest pin, wrong password, altered ciphertext, wrong owner, report field exclusion and startup failure cleanup. scripts/recovery_rehearsal_drill.py uses disposable keys and an active synthetic account to prove the original stays running/unchanged while the restored copy starts paused. Buyer acceptance now includes this drill. Historical acceptance reports refer to their recorded code digest; the latest report is evidence/recovery-acceptance/report.json.

Off-host/immutable storage, actual owner provisioning, production failover, retention policy and recovery-time objectives remain unverified. Measured local rehearsal duration is not a production recovery SLA. Deployment licenses bind all backend source and must be renewed for the official updated runtime; this offline command does not activate production authority.
