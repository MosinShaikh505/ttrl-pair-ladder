# Backup readiness

Prepared by Mosin Liyakat Shaikh · 1 December 2026.

Read-only local command verifies exact encrypted backup authenticity against an independently pinned latest owner checkpoint, then reports checkpoint age and optional rehearsal evidence. No passphrase, decryption, restore, signer, network call or file write is required. This is an on-demand CLI, not a web dashboard, scheduled backup or alert service.

```
python3 scripts/backup_readiness.py --backup /private/archive.ttrlbackup --checkpoint /private/latest.checkpoint --owner-public-key /private/owner-public.json --expected-checkpoint-sha256 TRUSTED_LATEST_RECEIPT_HASH --rehearsal-report /private/rehearsal.json
```

Default age limits are 24 hours for checkpoint and rehearsal; override with --max-backup-hours and --max-rehearsal-hours (integers 1..8760). Exact age boundaries pass. Exit 0 is LOCAL_CHECKS_PASS, exit 2 means ACTION_REQUIRED, and verification/input errors are nonzero failures. Age refers to signed checkpoint creation, not necessarily the age of underlying source data. Obtain the owner public key and latest receipt hash through separate trusted custody. A pin supplied only by the same untrusted bundle does not prove freshness.

Rehearsal evidence must match exact archive, checkpoint, owner fingerprint, sequence and preservation flags. New rehearsals include completed_at_unix; legacy reports missing it require a fresh rehearsal. Failed/mismatched reports and invalid/future timestamps cannot produce a passing result. Rehearsal JSON is unsigned and forgeable by a local administrator: matching fields show consistency only, never independent proof of execution. A local clock can also be manipulated. Reports explicitly retain production_ready=false and off_host_durability_verified=false.

Ten targeted tests cover fresh/missing/legacy/stale/mismatched reports, unpinned checkpoints, invalid policy, finite/type validation, exact boundaries and clock problems. scripts/backup_readiness_drill.py invokes the real CLI with disposable signed backup artifacts: fresh pass, missing report exit 2 and wrong pin exit 1. It also simulates 25 hours for stale-policy evaluation. No actual 25-hour burn-in is claimed. The original account remains unchanged. Buyer acceptance includes this CLI drill.

Current release evidence: evidence/readiness-acceptance/report.json. Earlier reports and docs/BACKUP_READINESS_DRAFT.md are historical. No new rendered screenshot is available under the existing preview restriction. Official deployment licenses bind backend source and require renewal; no owner key is provisioned by these commands. CI remains disabled.
