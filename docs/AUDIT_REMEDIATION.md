# Audit remediation checkpoint — 30 November 2026

This checkpoint corrects two reproduced audit failures and adds release preflight checks. It does not declare the full roadmap complete. Previous runtime screenshots and benchmark files are historical evidence, not screenshots or performance certification for this revision.

## Delivered

### Journal-to-state accounting reconciliation

`backend/ledger.py` reconstructs each synthetic account from the complete FILL and SETTLE journal. It compares fixed initial paper capital, cash, cumulative fees, realized profit, open share quantities and cost bases, first-fill ticks, total fill count, retained fill history and settlement history. All persisted sessions are checked during startup and encrypted backup/restore verification. The visible 500-fill retention limit does not truncate reconstruction. Existing databases are supported when their full journals reconcile; no destructive reset or automatic repair is performed.

The current account's runtime audit also includes reconstruction. Paper commands are refused when its journal/accounting audit fails; the worker stops through its existing fault/kill path. A negative test changes cash to 999999 without changing events and now verifies startup refusal. Tests also cover inventory and accounting fields, older-session corruption, six settlement rounds and more than 500 fills.

This is not a cryptographic external anchor: an administrator able to replace both database state and its entire journal can forge a consistent local history. Venue reconciliation, off-host signed checkpoints and independent custody remain separate work.

### Operator authentication

A deployment license no longer gives every reachable client a demo control token. Every API except the minimal health endpoint and login now requires an authenticated operator cookie. Static UI assets remain available behind the owner-license gate so the sign-in screen can load.

Operator passwords are provisioned offline using `scripts/operator_account.py`, salted with 16 random bytes and hashed with scrypt N=32768/r=8/p=1. No plaintext password is written. The credential file must have private POSIX permissions. Login has at most two concurrent expensive verifications plus the existing POST rate limiter. Process-local random sessions last 30 minutes, are bounded to 64 entries and are invalidated by logout, restart, configuration removal/change or deployment-license revocation. Credential hashes are re-read on protected requests. This is a single-operator login, not enterprise SSO or multi-user RBAC.

Cookies use HttpOnly, SameSite=Strict and Path=/api/. The Secure flag is set for HTTPS forwarded by an explicitly trusted proxy. Direct non-loopback login without a trusted HTTPS proxy is refused. The default trusted-proxy socket addresses are 127.0.0.1 and ::1. Set `TTRL_TRUSTED_PROXY_IPS` to the exact trusted proxy IPs only if deployment networking requires it; do not configure public client ranges. The proxy must overwrite X-Forwarded-Proto, preserve the intended Host and keep Python unreachable from untrusted networks. Local loopback HTTP is for local use/testing. TLS/mTLS and owner CIDR controls are still required for remote deployment.

The browser now has sign-in/sign-out, restores a valid HttpOnly session and opens SSE only after login. SSE rechecks operator authorization while connected; expiry/logout sends operator_locked and removes the displayed account. Founder research credentials and exact scopes remain independently required. No financial signing or live mode was enabled.

### Read-only release preflight

`python3 scripts/check_readiness.py [--db /absolute/path/to/terminal.sqlite3]` checks owner activation, private operator configuration, required dependencies, build outputs and optionally all-session DB reconciliation. Missing databases are not created. An unprovisioned installation exits nonzero, reports outstanding gates and always reports `production_ready: false` in this checkpoint. It does not contact exchanges, change a firewall or run CI.

## Secure provisioning on the owner host

1. Retain the existing owner signing/enrollment procedure in OWNER_SECURITY.md. Keep the founder private key off application servers.
2. Create a new private operator file outside the repository with `python3 scripts/operator_account.py --out /secure/operator-account.json`. The command prompts twice and refuses overwriting an existing file. For rotation, create a new file and switch the service configuration to it; sessions tied to the former hash are invalidated after configuration changes.
3. Set `TTRL_OPERATOR_FILE` to that file. Compose expects it in the dedicated activation-only directory alongside the public trust policy, deployment license and installation private key. Never mount the founder signing key there.
4. Rebuild after owner-root pinning, issue fresh deployment/research approvals for the changed source digest and run the local preflight. Earlier approvals intentionally do not authorize changed code.
5. Provision real TLS/mTLS, exact trusted proxy addresses, owner networks and offsite backups. Validate on the actual host before exposing it.

No actual owner key, password, license, public account credential, exchange key, TLS certificate or host firewall was provisioned by this checkpoint. Tests use disposable credentials and authorities.

## Remaining audit gaps

| Area | State / next evidence required |
| --- | --- |
| Copied file-backed activation key | Still copyable with license/config. Requires owner-hosted critical services/authority or hardware-backed non-exportable key enrollment and device verification. A modified source fork cannot be made unpatchable by local Python checks. |
| Deployment perimeter | nginx/nftables/Compose templates prepared; actual TLS/firewall/container certification requires the chosen host and real certificates/network policy. |
| Live data | Read-only connectors and scoped tests exist; sustained authorized real-feed operation, source lifecycle/recovery and raw-event archival remain open. |
| Live trading | Signer, order lifecycle, execution realism, exchange balance reconciliation and real settlement remain unimplemented. DEMO stays locked. |
| Models | Fixed educational rules and synthetic assumptions; no trained model, walk-forward evaluation, calibrated forecast or demonstrated profitable alpha. |
| Native clients | Responsive web client only. Native Android/iOS/desktop signed builds, update channel and device testing remain open. |
| Production operations | Offsite retention, migrations, independent supervisor/alerts and multi-user identity/RBAC remain open. |
| Screenshot evidence | Updated backend served locally with disposable test authority. The cloud browser could not connect to the environment's loopback preview (ERR_CONNECTION_REFUSED); no new rendered UI screenshot is claimed. Prior screenshots remain explicitly historical. |

## Local verification

See `evidence/audit-remediation-local-tests.txt` for fresh commands and results. CI/GitHub Actions were not dispatched. Test counts are not coverage percentages or independent penetration-test certification. New reconciliation work adds verification cost to changed-state audits; old performance benchmarks should not be represented as current end-to-end latency.
