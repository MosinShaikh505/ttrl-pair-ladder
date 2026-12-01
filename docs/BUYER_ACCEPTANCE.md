# Buyer acceptance and handover

Prepared by Mosin Liyakat Shaikh · T TECHNOLOGY RESEARCH LAB · 1 December 2026.

The delivered asset is a local research and virtual-trading terminal with founder-scoped observation, paper accounting, replay, historical fixed-rule evaluation and offline signed recovery checkpoints. It is not a production live-money platform, trained predictive model, native app suite or unpatchable licensing service.

## Reproduce locally

Use a clean checkout/archive and independently inspect the verifier before executing downloaded code. Install Python dependencies with `python3 -m pip install -r requirements.txt`, frontend dependencies with `npm ci`, then run:

```
python3 scripts/buyer_verify.py --out /tmp/ttrl-buyer-review-unique
```

Choose a fresh output directory outside the repository. Existing logs/reports are never overwritten. The verifier checks every listed source hash, rejects symlinks/path traversal/duplicate manifest keys and detects extra files in runtime/test/build directories. It runs Python tests, JavaScript tests, frontend build, local mTLS automatic-paper drill, quote-quality HTTP drill and signed-backup checkpoint drill, then rechecks source integrity. It stops on failure, writes logs with hashes and a machine-readable report, and returns a nonzero exit code. It does not install packages, dispatch CI, modify owner policy, contact public feeds or activate real orders. Dependencies must already be installed. Test certificates/licenses are disposable and remain in temporary directories.

Use `--expected-manifest-sha256 HASH` only with a hash obtained through an independently trusted channel. A local manifest is unsigned and can be replaced together with source; an unpinned PASS is consistency evidence, not provenance or authorship certification. `--integrity-only` skips all runtime/tests and is explicitly labelled INTEGRITY_ONLY. FULL_LOCAL PASS still means local acceptance only. A modified verifier can lie; independent code review and trusted delivery are essential.

The report includes a code_bundle_sha256 across manifested backend/frontend/scripts/tests/config/build inputs. Evidence copied into the repository after a run changes the overall source manifest; compare the code-bundle digest to establish which executable source was tested. Historical reports are not signed independent attestations. Release source checksums are regenerated after the report is archived.

## Acceptance boundaries

| Area | Delivered verification | Remaining buyer/owner evidence |
| --- | --- | --- |
| Accounting | Journal reconstruction, idempotency, state tamper rejection, backup/restore tests | Independent accounting/security review |
| Observation | Scope-bound HTTP/WS adapters, quote safety and local mocked-source drills | Authorized region/provider access and sustained real-feed burn-in |
| Virtual automation | Explicit arming, safety pause, residual inventory preservation | Venue fee/queue realism and independent strategy evaluation |
| Owner control | Offline signing, demo license, operator session, local mTLS proof | Actual owner provisioning, hosted authority, production deployment/rotation |
| Recovery | Encrypted archives and independently pinned signed checkpoint verification | Off-host retention, owner recovery ceremony and operational drill |
| Frontend | Compiled web terminal and functional integration | Current rendered desktop/mobile interaction screenshots and device QA |
| Delivery | Source, build assets, dependencies entry point, tests and reproduction instructions | Native signed APK/EXE/IPA builds and platform certification |
| Rights/commercial | Third-party notices and source inventory | Verified ownership/contributor assignments, dependency-license review, buyer offer |

No score or test count proves high buyer confidence. A serious buyer should accept/reject these boundaries explicitly and commission an independent review. No promised profit, sales multiple, customer traction or independent certification is asserted.

Recovery update: FULL_LOCAL now also runs scripts/recovery_rehearsal_drill.py to verify isolated signed restore/startup/state preservation. Latest local report: evidence/recovery-acceptance/report.json. Historical reports are tied to their recorded code_bundle_sha256 and are not current-release attestations.

Backup readiness update: FULL_LOCAL additionally executes scripts/backup_readiness_drill.py. Latest report is evidence/readiness-acceptance/report.json; earlier reports remain tied to historical code fingerprints.

For a stronger reproduction route, run scripts/clean_source_verify.py with an independent source-manifest pin. It stages manifest-only source and copied fingerprinted frontend dependencies, then runs this full verifier under a filtered environment. See docs/CLEAN_SOURCE_ACCEPTANCE.md for limitations; latest report is evidence/clean-source-acceptance/clean-source-report.json.
