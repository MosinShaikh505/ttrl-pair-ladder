# Owner deployment approval and perimeter hardening

## What is protected

The official server entrypoint now refuses to start without an owner-signed deployment license, matching registered installation private key, pinned public owner root, current release digest, unexpired lifetime and current trusted policy. Every HTTP request is checked again. An open paper SSE stream receives a license-lock event on revocation, clears the browser state and closes. A half-second local monitor stops observation and attempts to pause/kill a running paper engine; an engine lock held indefinitely still requires process supervision.

This deployment permission is separate from founder research grants. A deployment license is only `DEMO_ONLY`; it cannot unlock real exchange execution or authorize new research scopes. Existing exact-market/symbol/wallet grants remain necessary. Code changes require renewed research and deployment approvals.

The trust root in `config/owner-public-key.json` is deliberately UNPROVISIONED. No real owner private key, installation private key, deployed license or production firewall has been created or published. Tests use ephemeral test authorities, with an explicit injected test trust root; those authorities are not an activation for the official build.

## Hard boundary and residual risk

The source repository was verified public at this checkpoint. Someone who receives source code can modify local checks, replace the pinned root in their fork, use an alternative launcher, reimplement public algorithms or run the engine library with their own data. A local machine administrator can steal a file-backed installation key or manipulate local time. This release is not unpatchable DRM, hardware attestation, TPM binding, globally synchronized online leasing or complete protection against reverse engineering. There is no honest technical promise that publicly distributed source can never be run in a modified independent fork.

The effective protection for the owner's actual service is to keep the authoritative core, model artifacts, signing keys, exchange credentials and private data on an owner-controlled host, behind network and identity boundaries. Restrict source distribution, protect backups and protect release provenance. This patch introduces the owner-approval boundary and deployable perimeter configuration; it does not move already-public source or historical copies out of other people's possession. GitHub visibility remains public; repository privacy and moving proprietary core/model material to a private service remain outstanding deployment decisions.

File binding proves possession of the registered Ed25519 installation key in the official verifier. Copying code plus the license without that key fails. Copying a stolen key too is not prevented by this file-based binding. Do not distribute the installation key with the license or put the founder private key on a server/client. An attacker editing the verifier is outside this local-check guarantee, not evidence of access to the owner's protected keys or account.

## Owner-controlled activation

Use a secure machine controlled by the owner. Replace example paths with private paths outside the repository. Install `requirements-authority.txt`. If an encrypted founder key/trust configuration already exists, reuse it instead of overwriting it.

```bash
# Founder machine: existing CLI creates an encrypted founder key, prompting for its passphrase.
python3 scripts/founder_authority.py init --private-key /secure/owner.pem --trust /secure/trust.json

# Installation machine: creates a mode-0600 installation key and signed PUBLIC request.
python3 scripts/deployment_license.py identity --installation-id owner-server-01 --key-out /secure/installation-key.pem --request-out /secure/installation-request.json

# Founder machine: transfer only the public request here; enroll it into trusted policy.
python3 scripts/deployment_license.py enroll --trust /secure/trust.json --request /secure/installation-request.json
python3 scripts/deployment_license.py pin-owner --trust /secure/trust.json

# Build the release AFTER pinning. The public root belongs in the release; the private key does not.
npm run build
python3 scripts/deployment_license.py issue --trust /secure/trust.json --private-key /secure/owner.pem --installation-id owner-server-01 --hours 8 --out /secure/deployment.license
```

Issue from exactly the backend/config/compiled frontend files shipped to the server. The release digest covers backend Python modules, the pinned owner public-key file and compiled client files. The signature uses a distinct deployment domain and audience; research grants cannot be substituted. The maximum license lifetime is 24 hours. `pin-owner` refuses replacing an existing different owner key; intentional key rotation needs a reviewed new release. There is no startup bypass flag in the official entrypoint.

Install the matching public trust policy, license and installation key on the protected server, keeping its key readable only by the runtime user. Set:

```bash
export TTRL_TRUST_FILE=/secure/trust.json
export TTRL_DEPLOYMENT_LICENSE=/secure/deployment.license
export TTRL_INSTALLATION_KEY=/secure/installation-key.pem
export TTRL_ALLOWED_HOSTS=localhost,127.0.0.1,terminal.your-domain.example
python3 -m backend.server --host 127.0.0.1
```

The owner key is never one of these server environment variables. Hostname allowlists contain exact hostnames without ports/wildcards; IPs behind a proxy are not trusted from arbitrary forwarded headers. Use the actual public hostname only behind your secured TLS/VPN perimeter.

## Revoke, renew and restore

```bash
python3 scripts/deployment_license.py revoke --trust /secure/trust.json --license-id LICENSE_ID_FROM_OWNER_ISSUE_OUTPUT
```

Distribute updated public policy to each protected server over the owner's secure channel. Revocation is effective where that policy update is installed; this is not a hosted global revocation service. Disconnected copies retain their last policy until expiry or delivery of updated policy. Local trusted clock assumptions apply. Restart/re-approve observation after license loss; there is no automatic research resume or live promotion. Revocation/code mismatch prevents new HTTP reads/writes; existing trades are synthetic and the monitor retains inventory rather than fabricating settlement.

Restoring a database does not restore licensing authority or reset kill flags. Activation files, external trust policy, owner key custody and encrypted DB backup are separate operational concerns.

## Request guard implemented in the application

- Exact Host allowlist, duplicate Host refusal and cross-site API request rejection address the observed DNS-rebinding/host-trust gap in the earlier loopback server.
- Per-socket-IP token buckets: GET/other 120 burst, ten tokens/second; POST thirty burst, one token/second. Bounded LRU table of 2,048 IP/method entries. Forwarded IP headers cannot impersonate a different rate-limit principal. Behind a local proxy this conservatively groups traffic by proxy IP; use edge per-client limits as well. This local limiter is not distributed DDoS protection.
- Thirty-two handler slots and sixteen SSE slots, ten-second socket timeout, 16KiB JSON body limit, single Content-Length and no Transfer-Encoding for POST. Capacity exhaustion closes the excess connection.
- Strict duplicate-key/nonfinite JSON rejection; rejected POST bodies cannot poison a reused connection. Existing origin/operator-token and signed research authorization remain in place.
- `nosniff`, no-store, frame denial, CSP and restricted browser permissions. CSP permits inline styles because React charts use them; executable inline scripts are not allowed by the production backend's policy. The managed Vite development server is not a certified production reverse proxy.

## Network, TLS and container deployment

`deploy/nginx-owner.conf` is an owner-CIDR allowlist/TLS/mutual-TLS/rate-limit template. It requires an owner-issued client certificate before proxying requests; provision a private client CA and protect its signing key separately. Replace `.invalid` hostname, documentation CIDRs and TLS paths before review. `deploy/owner-firewall.nft.example` is a review-only default-deny INPUT template; it has not been applied. It can lock out new SSH sessions if used without replacing the documentation networks and planning recovery. It does not fully control Docker's forwarded/published-port packet path; keep the Compose listener on loopback and audit Docker/network rules on the actual host.

Compose keeps read-only filesystem, unprivileged runtime user and loopback publication, adds capability drop, no-new-privileges, memory/PID limits and a read-only externally provisioned activation directory. Set `TTRL_OWNER_CONFIG_DIR` to a dedicated activation-only directory containing exactly trust.json, deployment.license and installation-key.pem; never point it at the founder machine’s /secure folder if that also contains owner.pem or other secrets. Compose refuses a missing setting. No Docker socket or founder key is mounted.

The Python server remains a trusted-host single-operator backend; the production owner-client identity boundary is the required mutual-TLS proxy plus OS/network controls, not its publicly retrievable local demo operator token. Do not expose Python directly as an authenticated multi-user service.

No nginx, nftables or Docker binaries were available for native deployment validation in this environment. These configurations are prepared, not a running production firewall or TLS deployment. No host rules, network permissions, repository visibility or external account permissions were changed.

## Evidence

211 Python tests pass locally, including denial of missing/wrong/copied installation keys, owner-root mismatch, expiry, LIVE mode, release tamper, revocation, epoch invalidation, bad Host, duplicate JSON, transfer encoding, rate limits, HTTP state/command denial and open-stream revocation. Sixteen existing wallet/Sites tests and the production build pass; CI was not run. [Test output](../evidence/security-local-tests.txt) and [actual browser revocation proof](../evidence/SECURITY_SCREENSHOTS.md) distinguish ephemeral tests from pending owner provisioning.

Reviewed references: [OWASP REST Security](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html), [Docker security](https://docs.docker.com/engine/security/), [Docker rootless operations](https://docs.docker.com/engine/security/rootless/). These are guidance, not an external audit/certification of this program.

## Follow-up: operator and accounting controls

The earlier paragraph describing a publicly retrievable local operator token is superseded: `/api/session` and all account/research APIs now require an independently authenticated operator cookie. Password hashes are privately provisioned, sessions expire/revoke, and deployment revocation clears them. Journal-to-state accounting is reconstructed at startup/backup and current-session runtime audit. See [current remediation details and residual risks](AUDIT_REMEDIATION.md). File-backed installation-key copying and modified-fork limitations are unchanged; owner hosting/hardware custody still need deployment work.

## Offline signed audit checkpoints

SHA-256 is retained for digests; owner Ed25519 signatures can now anchor exact encrypted backup artifacts outside local journal hashes. Linked receipts and independent latest-digest/stream-sequence pins detect replacement/rollback when the owner retains a trusted reference. No signing server API, real key provisioning or off-host store was added. See [workflow and limits](SIGNED_CHECKPOINTS.md).
