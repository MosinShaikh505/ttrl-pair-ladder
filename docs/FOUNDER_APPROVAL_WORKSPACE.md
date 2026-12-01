# Founder approval workspace

Prepared by Mosin Liyakat Shaikh · 1 December 2026.

Open Research Access and verify the registered client credential and founder-signed grant. The workspace displays the server-verified account/device, grant ID, exact markets/symbols, wallet-binding count, code digest, scopes and expiry countdown. It does not list other clients or expose their credentials.

Select a subset of currently approved scopes and request a lifetime from 1 to 24 hours. EXPORT UNSIGNED RENEWAL REQUEST downloads a JSON review document. Export requires a non-expired last-verified grant; the device clock controls this display only. The server independently checks every protected request. Requests contain public resource bindings and identifiers; share them only with the founder. They exclude the bearer credential, compact signed grant and private key. Wallet addresses are included only when wallet.read is requested.

The JSON has authorizes_access=false. No server endpoint accepts it as an authorization, and no automated signing, privileged admin session, remote revocation console or approval notification is implemented. It is a renewal handover aid, not a founder identity proof. A revoked grant could still produce a local request from a stale browser snapshot before the next poll; that document remains unsigned and cannot grant access.

## Offline review and signature

1. Independently establish requester identity and registered account/device using the founder's protected trust configuration. Treat every request field as untrusted.
2. Compare the requested digest against the independently checked source version on the founder machine; verify exact markets/symbols/wallet chains and requested scopes/lifetime. Do not run shell text supplied in a request.
3. Use `python3 scripts/founder_authority.py grant --help` on the founder machine, then issue a new grant with independently selected arguments and encrypted offline private key. The request is not automatically imported. Existing clients need renewed grants after backend strategy-code changes.
4. Transfer the compact grant securely to the registered user. Re-verify it in Research Access. Revoke the previous grant using the existing `revoke --trust ... --grant-id ...` operation when appropriate. Suspension remains `suspend --trust ...` on the owner-controlled machine.

Private signing keys never belong in the web app, server, ZIP or repository. This workspace does not change the official DEMO_ONLY deployment license, enable real orders, or make local source-distributed checks unpatchable.

## Verification

Four Node tests cover secret-field exclusion, exact scope boundaries, expired grants, lifetime/code validation, public-wallet field filtering and input immutability. Production build verifies React integration. These are local functional checks, not a rendered-browser screenshot or independent security audit. Current preview policy/connectivity restrictions prevent a new rendered screenshot; historical screenshots remain labelled as historical.
