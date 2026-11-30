# Recorded replay work process — 30 November 2026

1. Inspected current observation schema, signed scopes, server routes and native-client gaps.
2. Implemented a separate scoped replay API with frozen boundaries and source projections.
3. Added React historical controls and authorization/expiry clearing.
4. Passed 148 local Python tests, 12 wallet tests, 4 Sites tests and the production build. Full Python output: [phase6-local-tests.txt](phase6-local-tests.txt).
5. Started the app on loopback port 8793. The screenshot browser reported `net::ERR_CONNECTION_REFUSED`; the native browser launch returned no window. Therefore there is no verified running-app screenshot or rendered replay-control claim for this checkpoint.
6. Source is published with `[skip ci]`; CI was not run. Repository work screenshots, if captured, document source/evidence pages only and are not proof of exchange access or UI execution.

See [replay contract](../docs/REPLAY.md) and [status](phase6-status.json).


## Captured repository screenshots

These actual browser captures show the published work/evidence pages at source commit `8b08c87`. They are repository-process evidence, not app-rendering or exchange-connectivity evidence.

![Published work process](screenshots/phase6-work-process.jpg)

![Published verification status](screenshots/phase6-verification.jpg)
