> Historical draft snapshot. Superseded by docs/BACKUP_READINESS.md after local verification; statements below describe the earlier environment outage.

# Backup readiness upgrade — UNTESTED REVIEW BRANCH

Prepared by Mosin Liyakat Shaikh · 1 December 2026.

This branch adds a read-only offline backup-readiness command and six proposed tests. No local execution environment was available. Syntax, tests, integration and runtime remain UNVERIFIED. Main retains the last locally verified release. Do not activate/deploy this branch or treat earlier 388-test results as evidence for it. No CI was run.

The command verifies an exact encrypted backup against its owner-signed checkpoint and an independently obtained latest receipt SHA-256. It reports checkpoint age, maximum-age policy, missing/stale/mismatched rehearsal evidence and future-clock problems. The existing rehearsal gains completed_at_unix. Older reports without this field require a fresh rehearsal.

Usage after review and local verification:
python3 scripts/backup_readiness.py --backup /private/archive.ttrlbackup --checkpoint /private/latest.checkpoint --owner-public-key /private/owner-public.json --expected-checkpoint-sha256 TRUSTED_HASH --rehearsal-report /private/rehearsal.json

Defaults: backup and rehearsal each at most 24 hours old; explicit integer limits 1..8760 hours. Exit 0 means LOCAL_CHECKS_PASS, 2 means action required, other failure means verification/input error. This performs no decryption, recovery, network access, scheduling, signing or file writes. No automatic backup or notifications are created. Age is signed checkpoint creation age, not necessarily original source-data age.

The local rehearsal JSON is unsigned and forgeable. Matching fingerprints and timestamps establish consistency only, not independent proof that rehearsal occurred. LOCAL_CHECKS_PASS never means production-ready, off-host durable or independent audit. Owner public key and latest receipt digest require independent trust. Do not obtain the trusted pin solely from the same untrusted bundle.

Before merge: review source; run targeted and full tests, build, disposable-key recovery/readiness drill; regenerate source-checksums; run buyer acceptance and archive fresh evidence. Review dependency/licensing implications. Keep CI disabled. Deployment licenses bind backend code and need renewal if this branch is released. Current rendered screenshots remain pending.

As-is estimate for the last verified main remains ₹2–5 lakh, low-to-medium confidence. This untested draft adds no claimed sale premium or new verified test count.
