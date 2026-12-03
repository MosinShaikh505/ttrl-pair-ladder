# Offline desktop setup check

Run `CHECK_SETUP_WINDOWS.bat` after extracting the entire source/native handover. From another supported environment run:

```sh
python3 scripts/setup_check.py
python3 scripts/setup_check.py --json
```

The second command prints a redacted support report to stdout. It does not save configuration or contact a server. Exit code 0 means all implemented blocking configuration checks passed at that instant; exit 2 means setup remains blocked. WARN findings describe optional streaming availability and do not unlock that feature.

Checks cover Python 3.11+, signature dependency availability, optional streaming dependency, compiled frontend entrypoint/local script/style assets, public owner-root format, external activation/operator file placement, **actual existing owner-license verification**, and operator account configuration. Missing/malformed/expired/revoked/wrong-release activation fails closed. Asset references outside the compiled frontend, external asset URLs, missing scripts and symlink escapes are rejected by this diagnostic.

All findings use fixed messages; exception details, environment values, credential contents, private paths, license IDs and installation IDs are omitted. Do not manually attach private configuration files alongside the JSON report. The checker reads configuration but does not create an operator, issue/renew a license, change file permissions, create/open a database or connect to a network socket.

`START_WINDOWS.bat` now runs this check before starting Python. The already cross-built EXE still invokes the backend directly, where the original owner/operator authorization checks remain enforced. Windows batch behavior and EXE runtime have not been tested on a Windows device.

## Resolve findings

1. Install Python/dependencies in the intended runtime environment. The checker does not install software itself.
2. Rebuild a missing frontend using `npm ci` and `npm run build` before obtaining approvals for that release.
3. Follow [OWNER_SECURITY.md](OWNER_SECURITY.md) to pin the genuine owner public root, register an installation and obtain an owner-signed DEMO license. Do not use disposable test fixtures as official activation. Final owner signing is separate and remains under owner control.
4. Provision an external operator account with `python3 scripts/operator_account.py --out /your-private-directory/operator-account.json`. It prompts twice for a password and refuses overwriting an existing file. Set `TTRL_OPERATOR_FILE` to that path; use private POSIX permissions. Existing accounts need not be recreated.
5. Set `TTRL_TRUST_FILE`, `TTRL_DEPLOYMENT_LICENSE` and `TTRL_INSTALLATION_KEY` to the existing external owner files. Rerun the checker. It validates the real signature/expiry/revocation/installation/code binding using the existing verifier.

Passing this offline snapshot is **not a grant**, a successful server startup, a port/database check, device proof, remote HTTPS/mTLS proof or an independent security audit. Authorization is rechecked at runtime and can expire or be revoked after this report. Native clients remain dependent on their documented backend requirements. No automatic LIVE promotion or exchange credential setup is provided.

Verification for this upgrade uses disposable authorities in tests. The real release remains owner-locked; `evidence/setup-check-unprovisioned.json` records that expected state. No new rendered screenshot or video is supplied; the prior browser-connectivity/policy blocker remains unresolved and no substitute was fabricated.
