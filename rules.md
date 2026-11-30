# Engineering rules

1. Keep synthetic, recorded and live provenance explicit. Never replace a failed real feed with fake live values.
2. No preloaded profit, fabricated trade receipt or unsupported model/performance claim.
3. Use Decimal for financial arithmetic; preserve canonical persisted money strings.
4. Persist accepted state, journal and idempotency response atomically. Restore memory on failure.
5. Validate book identity, side, finite values, age, sorting, spread and executable quantity before fills.
6. Account for fees in order limits, inventory cost and P&L without double deduction.
7. Retain paired and unpaired exposure separately. Kill blocks new buys and does not promise liquidation.
8. Restart paused. Never introduce automatic real-money execution, credentials or transfer routes as an incidental refactor.
9. Preserve the source-derived panel composition. Visual acceptance requires rendered evidence, not build success.
10. Never commit wallet keys, tokens, live account records, database files, node_modules or local environment files.
11. Run tests appropriate to changed behavior and report blocked checks honestly. No automatic remote CI workflow is enabled in this initial import.
12. Keep implemented status distinct from planned production integrations in every document.

13. Owner explicitly prohibited CI runs. Do not add automatic workflows or dispatch/rerun Actions unless that instruction changes. Local targeted checks remain permitted.
14. Research data requires founder-signed approval; a demo token cannot substitute. Never place signing private keys in the server or client bundle.
15. Distinguish comparison spot from official settlement reference and HTTPS polling from exchange streaming.

16. Performance work must not cache positive founder authorization or skip financial checks. Record benchmark workload and limits; never label warmed component latency as order execution or exchange latency.


## Owner runtime authorization and request guards — 30 November 2026

Official startup now requires an owner-pinned, signed deployment license and registered installation key; every request and open SSE checks activation. Revocation halts a running paper engine and clears the UI. Host/origin/rate/framing protections and container hardening added; network firewall/TLS files are review-only templates. Owner root remains unprovisioned. Source forks remain patchable; no absolute anti-copy or hardware-attestation claim. 211 local Python tests, 16 JS tests and build pass; CI not run. See [security operations and limits](docs/OWNER_SECURITY.md) and [actual revocation screenshots](evidence/SECURITY_SCREENSHOTS.md).
