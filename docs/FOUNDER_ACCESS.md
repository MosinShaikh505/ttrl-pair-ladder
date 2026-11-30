# Founder-controlled access

## Implemented boundary

Default mode is DEMO. Public demo commands cannot activate research or live trading. Research requests require both a registered client bearer credential and an Ed25519-signed founder grant. Live-money execution has no implementation and cannot be unlocked even by a correctly signed grant claiming LIVE mode.

The server has only a public verification key. The encrypted signing private key belongs on the founder's controlled machine. No keys or client grants are provisioned or embedded in this repository.

Research grants bind audience, issuer, authority epoch, grant ID, account ID, registered device label, backend code digest, exact market slugs, read scopes and activation/expiry times. Maximum lifetime is 24 hours. A source-code change requires a new signed approval. Missing/malformed/disabled trust policy denies research. Policy is reloaded for each check; there is no stale permission cache.

The worker verifies before external requests and again before saving/publishing their results. A revoked/expired grant clears the active observation. A generation check prevents an old in-flight request from being published after STOP or replacement.

Public demo `/api/state` and SSE never include research quotes. `/api/research` reauthenticates every request. No private key, bearer credential or full grant enters the research observation database.

## Owner setup (not performed automatically)

Install the optional signing/verifying dependency on the founder machine and the intended research server:

```sh
python3 -m pip install -r requirements-authority.txt
```

Use paths outside the git checkout. On Windows use the Python launcher and appropriate owner-controlled paths. Generated files use restrictive creation permissions on POSIX; configure equivalent ACLs on Windows.

```sh
python3 scripts/founder_authority.py init --private-key /secure/ttrl/founder.pem --trust /secure/ttrl/trust.json
python3 scripts/founder_authority.py enroll --trust /secure/ttrl/trust.json --account OWNER_ACCOUNT --device REGISTERED_DEVICE --client-out /secure/ttrl/client-credential.json
python3 scripts/founder_authority.py grant --trust /secure/ttrl/trust.json --private-key /secure/ttrl/founder.pem --account OWNER_ACCOUNT --device REGISTERED_DEVICE --market EXACT_APPROVED_SLUG --spot --hours 1 --out /secure/ttrl/research.grant
```

`init` prompts for a passphrase and encrypts the private PEM. `grant` prompts to unlock it. There is no HTTP endpoint that issues a grant. Deliver the client credential and signed grant through an appropriate secure channel. The private PEM and its passphrase must never go to the server or client application.

On the server, install the public trust JSON in a founder-controlled read-only location and set `TTRL_TRUST_FILE` to its absolute path before starting. The trust JSON contains the public key and hashes of registered credentials, not their plaintext keys. No environment variable with a signing key is required.

In DATA SOURCE, supply the client credential and compact signed grant. Verify approval, select an approved market and start observation. Credentials remain in dialog memory; closing it clears local inputs, but does not stop an already authorized server observer. Use STOP OBSERVATION or revoke its grant.

## Revocation

```sh
python3 scripts/founder_authority.py revoke --trust /secure/ttrl/trust.json --grant-id GRANT_ID
python3 scripts/founder_authority.py suspend --trust /secure/ttrl/trust.json
```

Deploy the updated public trust policy to the server atomically. The worker rechecks on its next observation, before publishing any network result, and each read request rechecks immediately. This release does not include a remote founder-admin dashboard or automatic authority-policy distribution; revocation is not globally instant until the server receives the update.

## Threat model and remaining work

- This protects the founder-controlled hosted service under its trust configuration. A public source checkout can be modified by its administrator; it is not unbreakable DRM or protection over third-party services they operate independently.
- The registered device is a label bound to a bearer credential, not cryptographic hardware attestation. A copied credential plus copied valid grant can be replayed as that principal until expiry/revocation. Passkeys, device-key challenge signing and hardware attestation remain open.
- Trust-file access and public-key pinning must be founder-controlled at deployment. Someone with server administration can replace code, policy or the public key. Deployment attestation and HSM/KMS authority controls remain open.
- No multi-user SaaS isolation claim: this release permits one active observer and rejects a different account/device taking it over. Per-tenant encrypted databases and independent resource quotas remain open.
- The grant binds the deployed backend code bytes. It does not attest to the operating system, dependency supply chain, correct system time or a remote signer.
- The policy authorizes read-only data, not financial transactions. Capital caps, execution permits, exchange signing, withdrawals and live settlement remain unimplemented.
- Founder passkeys, native desktop/mobile signing identities, public HTTPS/authentication, protected audit storage and production security review remain acceptance gates.

## Extra exchange/wallet grants

The issuer accepts `--binance` for `binance.read` and repeatable `--wallet CHAIN_ID:ADDRESS` for explicit wallet bindings and `wallet.read`. Backend authorization checks the requested address and chain before wallet access. The signing API/real-money boundary is unchanged. Changes to exchange/wallet backend modules invalidate earlier code-bound grants.
