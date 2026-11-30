# Actual runtime authorization and revocation proof

These captures show the real React/Python application running in an isolated test harness, using an ephemeral TEST signing authority and registered installation key. They are not a real owner activation. The production pinned owner key remains unprovisioned, and the official startup is locked until the actual owner provisions it. No test private keys or activation credentials are committed.

## Authorized test run

The test instance loaded the dashboard and ran the paper strategy at 60× synthetic speed under a valid test license. No real funds, exchange credentials or external execution were involved.

![Authorized synthetic test runtime](security-screenshots/01-test-license-active.jpg)

## Revoked test license

Updated the test trust policy to revoke its deployment license. The independent monitor stopped the running paper session and journaled LICENSE_LOCK. The open SSE stream delivered its lock event and the browser cleared the dashboard, showing OWNER LICENSE LOCKED. This is an actual runtime capture, not a mockup or repository screenshot.

![Actual runtime after license revocation](security-screenshots/02-revoked-runtime-locked.jpg)

[Structured test observations](security-browser-results.json) · [211 local tests](security-local-tests.txt) · [Security design, activation and limitations](../docs/OWNER_SECURITY.md)

This evidence establishes official-verifier behavior with temporary test keys; it does not establish unpatchable anti-copy protection, hardware attestation, globally distributed revocation or an installed production network firewall.
