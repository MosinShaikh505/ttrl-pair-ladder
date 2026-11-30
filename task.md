# Delivery tasks

## Implemented

- [x] Systematic sampled video inspection and focused panel review.
- [x] Editable frontend and locally served compiled build.
- [x] Synthetic feed, asynchronous strategy, risk, depth-based paper execution and settlement.
- [x] Decimal ledger, SQLite persistence, duplicate protection, CSV journal and verifier.
- [x] Separate read-only public-data adapter with explicit failures and stale-data expiry.
- [x] Windows/Linux launchers, Docker configuration and developer scripts.
- [x] Architecture, design, PRD, API, database, engineering rules and operating documentation.

## Validation

- [x] Accounting, HTTP and provider test checkpoint: 43 tests passed in the initial delivery.
- [x] Frontend production build passed in the initial delivery.
- [x] Extracted-package local HTTP / static assets / paper fill / journal check passed.
- [ ] Browser-rendered visual match, controls, responsive behavior and console verification.
- [ ] Docker build/run and Windows-native execution.

## Production gates still open

- [ ] Authorized live book stream and sequence-aware reconnect/resync.
- [ ] Real feed recording and deterministic recorded-data replay.
- [ ] Venue-accurate fee deduction/rounding and matching behavior.
- [ ] Independently validated fair-value model.
- [ ] Signed order lifecycle, acknowledgement reconciliation and cancellation.
- [ ] Official resolution/dispute/redemption handling.
- [ ] Multi-user authentication, HTTPS, backups/restore, monitoring and operational certification.

GitHub upload does not close these gates. See `docs/PRODUCTION_GATES.md` and `design-qa.md`.
