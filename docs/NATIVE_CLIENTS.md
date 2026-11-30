# Desktop and mobile delivery plan

Native applications are planned; no APK, IPA or desktop installer is claimed in this checkpoint. The existing responsive React UI remains the review client.

## Shared backend contract

Clients never store the founder's signing key or venue master key. Both client families consume a versioned same-origin/authenticated API, explicit provenance, expiry and execution-mode state. Live execution belongs to a separate server-side signer/risk boundary, not the phone or desktop renderer.

## Desktop target

Windows first; full terminal, research replay, portfolio/journal inspection and founder-admin view. Package a signed installer with a least-privilege update channel. Bind a client-generated device public key to enrollment and sign challenges rather than relying on a copied bearer secret. Exact native framework selection, code signing, installer build and platform testing remain open.

## Mobile target

Android first, then iOS; monitoring, alerts, signed approvals, inventory and emergency controls. Use platform secure storage and passkey/device-key authentication. Biometric unlock alone is not server authorization. Network loss must show stale state and cannot approve a queued financial action silently on reconnect. Native provisioning, store signing, push notifications, deep links and physical-device testing remain open.

## Founder authority

The current offline Ed25519 grant issuer is a functional starting point. A native founder console should add passkeys/hardware security keys, human-readable approval details, explicit scope/expiry/capital policy, secure revocation distribution and a separately audited authority API. It must not convert the public demo operator token into a founder credential.

## Acceptance gates

1. Signed, reproducible platform build with dependency inventory.
2. Credential storage, challenge replay and device-revocation tests.
3. Responsive/keyboard/accessibility and physical-device interaction tests.
4. Notification behavior, offline states and reconnect reconciliation.
5. Founder-reviewed mode transitions and independent risk/signer checks before real-money capability.

No CI is run or enabled as part of this plan; the owner's restriction remains in force.
