# Saved validation reports — 1 December 2026

## Delivered

Approved-symbol historical evaluation now saves the original report and its normalized candle dataset in SQLite. Account/device/symbol filtering, dataset/report SHA-256 checks, evaluator/runtime fingerprinting and storage quotas apply. The same dataset and reviewed runtime reuse the existing record instead of creating duplicates; the returned report retains its original recorded receive/creation metadata. Synthetic teaching-asset evaluations remain temporary lessons and are not written to this approved-data archive.

The existing operator cookie/CSRF boundary and exact-symbol binance.candles plus research.evaluate grants remain mandatory. Permissions are checked before/after protected reads and after reproduction. No client-supplied report-save endpoint exists: the server stores its own approved evaluation result. Expiry/revocation blocks further application reads, but cannot recall already exported files.

## User flow and API

The approved research evaluation panel now offers SAVED REPORTS, loading a historical result, REPRODUCE SAVED RESULT and EXPORT REPORT JSON. Symbol/grant changes and expiry clear the panel. New evaluation responses include a recording object with the saved ID, timestamp, dataset/report digest and runtime-match flag.

`POST /api/research/evaluations` accepts:

- `{ "action": "list", "symbol": "SOLUSDT" }`: scoped report metadata, newest first.
- `{ "action": "load", "symbol": "SOLUSDT", "id": "saved-id" }`: checks local canonical payload/dataset hashes and returns the archived report plus metadata.
- `{ "action": "verify", "symbol": "SOLUSDT", "id": "saved-id" }`: rebuilds the historical computation from saved input and compares all analytical fields. No provider request, account change or execution promotion occurs.

The source/runtime fingerprint binds existing code-digest rules plus the Python build/version string. If it changes, historical reports remain viewable with current approval but exact reproduction is refused until the original reviewed environment or an explicit migration/re-evaluation process is available. This conservative restriction can also trigger after unrelated backend changes; cross-runtime bit-identical floating-point output is not promised.

## Offline export verification

The export contains the report, input and recording metadata. It contains no operator password, founder grant, signing private key or exchange account key. Exports are historical research records, not executable strategies.

```bash
python3 scripts/reproduce_evaluation.py \
  --report /owner/exported-report.json \
  --expected-report-sha256 OWNER_SEPARATELY_SAVED_REPORT_DIGEST
```

The expected digest is optional but must come from a separate trusted record if used as a tamper reference. A checksum copied from the same untrusted file is not independent authentication. The offline verifier performs bounded reads, checks report hash and evaluator fingerprint, reruns the saved dataset and compares the analytical result. The browser emits compact JSON so bounded export/re-import works within the archive's supported size. Default checksum/reproduction does not establish an owner signature, provider provenance, statistical significance or future profitability.

## Persistence, integrity and limits

The research_evaluations table is unique by owner account/device/symbol/interval/evaluator fingerprint/dataset hash. A duplicate retains the initial report; a fresh source timestamp by itself does not create another dataset version. Stored payload integrity and scope/dataset consistency are checked during reads, process startup and encrypted backup/restore verification. Entire-database encrypted backups preserve reports. Existing offline owner-signed backup checkpoints can authenticate the whole archived database artifact; individual report hashes are not automatically owner-signed.

Limits are 64 reports globally, 512 KiB canonical payload/report and 8 MiB aggregate payload bytes. SQLite/index/WAL overhead is additional. Quota exhaustion refuses new records without deleting earlier ones. No automatic destructive pruning, cloud report store or cross-tenant warehouse is claimed. Review/export/retention tooling remains future work.

Local administrators can rewrite reports and their unsigned hashes consistently. The independent owner-signed whole-backup workflow or separately retained digest can detect substitutions against that trusted reference; a local checksum alone cannot. Metadata checks are not an independent source attestation.

## Verification and documentation correction

The README author line now reads **Prepared by Mosin Liyakat Shaikh**. Its opening description distinguishes current research/paper capabilities from older screenshots and incomplete production gates; the original reference-video/source limitations remain intact. Earlier README test/benchmark sections document their historical milestones, not the latest regression count.

348 Python tests, 16 JavaScript tests and the production build pass locally. See [local test output](../evidence/evaluation-archive-local-tests.txt) and [extended HTTP drill](../evidence/evaluation-drill-proof.json). Tests cover deduplication, scoped list/load, missing grants/revocation, checksum tampering, code-version mismatch, quota preservation, restart/backup/restore and offline export reproduction. The HTTP drill uses disposable authority and mocked provider candles, verifying one deduplicated report, identical load, server-side reproduction, offline export verification and unchanged synthetic account.

The current UI builds; no new rendered screenshot is claimed because the earlier browser-to-environment preview was unavailable. No CI, real exchange orders, actual owner signing key provisioning or production deployment was performed.
