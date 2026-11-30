# Local operation and deployment boundary

## Included build

The repository includes `dist/client/`, so Python 3.10+ can serve the app without installing Node or Python packages. From the repository root, run `python3 -m backend.server`; on Windows the included `START_WINDOWS.bat` uses `py -3`. Default listening address is 127.0.0.1:8787. Startup is paused.

## Development

Use a supported recent Node runtime (22+) and npm: `npm ci`, then `npm run dev -- --host 127.0.0.1 --port 4173 --strictPort`. The script starts the Python API and Vite together. `PYTHON` can select a Python executable. Rebuild with `npm run build`, then serve through Python.

## Container

`docker compose up --build` uses a non-root Python image, named database volume, read-only root filesystem and a port mapped to the host's loopback address. The supplied Docker configuration has not been executed in the initial verification environment.

## Public deployment

Not configured. The server is for one local operator. It does not supply production identity, authorization roles, TLS termination, rate limiting, distributed DB ownership or secret management. Do not expose its operator-token endpoint to a public network and mistake it for authenticated multi-user access.

The retained static Worker template is not a substitute for the Python engine. A static Sites upload alone cannot run the account/SQLite service. Public hosting and real exchange operations require the explicit production gates in `docs/PRODUCTION_GATES.md`.

## Verification

`npm test` runs the Python tests. `npm run build` creates the client bundle. `npm run test:sites` checks the retained static Worker behavior only and does not certify the full backend. Record the exact results in `evidence/` and keep visual QA status separate.

## Optional research authority

Install `requirements-authority.txt` before enabling grant verification or running the expanded tests. Set `TTRL_TRUST_FILE` to a founder-controlled public policy file outside the checkout. Keep the encrypted private signing PEM on the founder machine only. The Dockerfile installs the verifier dependency; provide the public policy using a protected external read-only mount and environment variable if deploying research mode. No example contains real credentials. See `docs/FOUNDER_ACCESS.md`.


## Encrypted recovery checkpoint — 30 November 2026

Added local AES-256-GCM/scrypt SQLite backup, authenticated verification, restore to a new path, all-session journal/startup checks and a recovery drill. Restored balances and idempotency persist; strategy opens paused. No web backup endpoint, authority-key backup or offsite scheduling. 164 local Python tests pass; CI not run. See [recovery operations](docs/RECOVERY.md).


## Owner runtime authorization and request guards — 30 November 2026

Official startup now requires an owner-pinned, signed deployment license and registered installation key; every request and open SSE checks activation. Revocation halts a running paper engine and clears the UI. Host/origin/rate/framing protections and container hardening added; network firewall/TLS files are review-only templates. Owner root remains unprovisioned. Source forks remain patchable; no absolute anti-copy or hardware-attestation claim. 211 local Python tests, 16 JS tests and build pass; CI not run. See [security operations and limits](docs/OWNER_SECURITY.md) and [actual revocation screenshots](evidence/SECURITY_SCREENSHOTS.md).

## Operator provisioning and preflight

A license alone is no longer enough to start the official service. Provision a private operator password hash with `python3 scripts/operator_account.py --out /secure/operator-account.json`, set `TTRL_OPERATOR_FILE`, and run `python3 scripts/check_readiness.py`. Compose expects operator-account.json in its dedicated activation-only mount. nginx overwrites X-Forwarded-Proto; adjust exact trusted proxy socket IPs for the chosen deployment. See [remediation instructions](docs/AUDIT_REMEDIATION.md). No production host/firewall was changed.

## HTTPS and process-local strategy update

Compose now requires HTTPS transport. Use the owner mTLS proxy with exact trusted socket IPs, or provide all --tls-cert/--tls-key/--tls-client-ca flags for direct mutual TLS. Direct TLS requires client certificates and private server-key permissions. Real local mTLS has been tested; production certificates/network/firewall still need owner-host deployment. The paper strategy worker starts stopped and requires explicit owner-scoped operator arming. See docs/AUTO_PAPER_TLS.md.

## Independent backup attestation

Provision the owner public root and encrypted signing key on the controlled offline signing machine; signing rejects private-key paths inside the repository. Keep receipts/latest digest or stream-sequence pins outside the app host write boundary. Signed guarded restore is optional for compatibility; unsigned encrypted restore is explicitly not latest-owner-checkpoint verification. See docs/SIGNED_CHECKPOINTS.md. No remote store was configured.
