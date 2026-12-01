# Clean-source buyer acceptance

Prepared by Mosin Liyakat Shaikh · T TECHNOLOGY RESEARCH LAB · 1 December 2026.

This release adds a stronger reproduction workflow: full buyer acceptance runs from a new temporary source tree containing only manifest-listed, SHA-256-verified release files. The working directory's untracked files, Python caches, test activations, databases, private keys, client grants and git metadata are not copied. Source bytes are verified again while captured and the staged code fingerprint must match. Per-file and aggregate staging bounds are 16 MiB and 128 MiB. Destination must be new.

```
python3 scripts/clean_source_verify.py --out /tmp/ttrl-clean-review-unique --expected-manifest-sha256 TRUSTED_SOURCE_MANIFEST_HASH
```

Obtain the manifest hash separately through trusted release custody and inspect downloaded verifier code before executing it. A replaceable verifier or manifest is not an independent trust root.

## What is isolated

The source tree and frontend dependencies are physically copied into a temporary workspace. Existing installed node_modules are separately fingerprinted by content/link targets, copied, verified, and checked again after execution. Links escaping that dependency tree are rejected. Host Python executable/packages are reused, with their runtime/dependency versions recorded. This is clean-source acceptance, not a fresh dependency installation, fresh OS, container, hardware attestation or fully hermetic build. No dependency download is attempted. Dependency content hashes establish consistency, not upstream authenticity or vulnerability freedom.

The child environment whitelists basic OS/tool-discovery variables and drops inherited TTRL credentials, API keys, Python injection paths and NODE_OPTIONS. The HOME path is retained for tool operation. This is process/workspace separation, not an OS security sandbox: code still runs as the same OS user and could read host files. Execute only independently reviewed code on a controlled review machine. The script does not claim hostile-code containment or that all credential files are inaccessible.

## Acceptance and evidence

The staged verifier runs Python/JavaScript tests, rebuilds the frontend, and executes local mTLS paper automation, quote-quality failure pause, signed backup, isolated recovery and readiness CLI drills. All provider data in these drills is mocked/disposable. Both staged source and dependency fingerprints must remain unchanged. Temporary staged files are deleted; reports/logs remain in a new output directory outside the source. No CI, real order submission or public-feed burn-in is performed.

Ten targeted tests cover exact manifest copying, wrong pin, existing stage, modified source, private artifacts/key markers, dependency-link escape, dependency mutation, environment filtering and staging size limits. Full acceptance includes those tests in the staged copy. Latest evidence is evidence/clean-source-acceptance/clean-source-report.json, with child logs/report in acceptance/. Earlier reports refer to their historical code fingerprints. Evidence is locally generated and unsigned; independent_audit=false and production_ready=false remain explicit.

The source manifest is regenerated after evidence is archived. The report's code-bundle hash covers executable/build input sources, so it can still be matched against the final release while the complete manifest changes to include the report itself. This does not prove an independent buyer ran the checks.

## Gates for a high-confidence buyer decision

| Gate | Evidence available now | External completion required |
| --- | --- | --- |
| Repeatable local behavior | Pinned temporary-source tests, build and local runtime/recovery drills | Buyer/independent reviewer reproduces from trusted release |
| Security | Local negative tests and explicit authority boundaries | Independent security assessment and remediation verification |
| Market data | Scope-bound adapters and mocked-source protocol tests | Authorized deployment-region connectivity and sustained real-feed logs |
| Production operations | Local TLS/restore/readiness proofs | Owner provisioning, off-host retention, production deployment/failover |
| Client delivery | Compiled web client | Current rendered desktop/mobile QA and signed native platform builds |
| Trading realism | Virtual accounting and rule evaluation | Venue fee/queue/settlement certification; real execution remains unimplemented |
| Commercial value | Source/evidence inventory | Verified rights, buyer indications, revenue/customer evidence where relevant |

This work strengthens reproducible technical evidence. It does not justify relabelling commercial valuation confidence as high, claiming independent certification or inventing buyer demand. The code/handover estimate remains ₹2–5 lakh with low-to-medium confidence. Current screenshot restrictions remain unresolved; historical screenshots are not represented as images of this build.

## Packaging defect found and fixed

The initial clean-source run passed its Python suite but failed Sites JavaScript checks because both root .openai/hosting.json and dist/.openai/hosting.json had been excluded from the versioned release by ignore rules. They existed in the working directory, hiding the omission in earlier local checks. Both required config files are now explicitly included in release source, and root index.html/hosting config participate in the code-bundle fingerprint. A regression test verifies changes to these root build inputs affect that fingerprint. Failed initial evidence is retained in evidence/clean-source-initial/.
