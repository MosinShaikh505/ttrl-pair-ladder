# Offline owner-signed backup checkpoints — 1 December 2026

## Delivered boundary

SHA-256 remains the digest algorithm. Ed25519 signatures now authenticate the exact encrypted backup artifact against an independently provisioned owner public key. This adds a separate, offline trust anchor to local database/journal checks; it does not replace existing password hashing, AES-GCM encryption, TLS, licensing or per-request permissions.

The offline signer reads a bounded encrypted archive once, validates/decrypts a private temporary copy and performs the existing structural, synthetic-ledger and observed-paper-account reconciliation. It signs the exact ciphertext SHA-256/byte count, a verification-proof digest, selected counts, owner-key fingerprint, random stream/checkpoint IDs, sequence, creation time and previous receipt digest. Payloads are domain-separated from research grants and deployment licenses. No private key or backup passphrase is embedded in the receipt.

The signing key must be an encrypted Ed25519 PEM with private POSIX permissions, resolved outside the repository. It must match the independently trusted public key. There is no signing API in the application server. Tests use disposable private keys and never provision the production owner root. Changing this release requires renewed deployment/research approvals as before.

## Owner workflow

Keep the encrypted founder key on an owner-controlled offline machine. Transfer only the encrypted backup there using the owner's secure process. Store the public verification root independently; accepting a public key supplied by the untrusted archive/receipt would remove the protection.

```bash
# Existing encrypted backup; enter passphrases only at the offline prompts.
python3 scripts/audit_checkpoint.py sign \
  --archive /owner/archive-01.ttrlbackup \
  --private-key /owner-offline/owner.pem \
  --owner-public-key /owner-offline/owner-public.json \
  --out /owner-records/archive-01.checkpoint

# Later checkpoint: authenticate the previous receipt before extending its stream.
python3 scripts/audit_checkpoint.py sign \
  --archive /owner/archive-02.ttrlbackup \
  --private-key /owner-offline/owner.pem \
  --owner-public-key /owner-offline/owner-public.json \
  --previous /owner-records/archive-01.checkpoint \
  --out /owner-records/archive-02.checkpoint
```

The public-key file has schema 1 and a base64url raw Ed25519 public_key. By default the CLI uses config/owner-public-key.json, which remains deliberately unprovisioned. The optional explicit public-root path is for owner-controlled offline trust configuration; it is not a runtime activation bypass. Receipt output refuses overwriting existing files. Canonical receipt bytes contain no trailing newline; the printed SHA-256 equals the file's SHA-256. A re-encrypted/re-created backup has new ciphertext and needs its own receipt even when its logical data is unchanged.

Keep receipts and the current trusted stream/sequence/latest receipt digest outside the application host's write authority, ideally in independently administered storage. This update implements creation/verification/export, not a configured remote immutable store, timestamp notary or online latest-checkpoint authority.

## Verification and rollback policy

Public verification needs neither the signing private key nor the encrypted backup password:

```bash
python3 scripts/audit_checkpoint.py verify \
  --archive /incoming/archive-02.ttrlbackup \
  --checkpoint /owner-records/archive-02.checkpoint \
  --owner-public-key /owner-offline/owner-public.json \
  --minimum-sequence 2 \
  --expected-checkpoint-sha256 OWNER_SAVED_64_CHARACTER_LATEST_RECEIPT_DIGEST \
  --previous /owner-records/archive-01.checkpoint
```

The expected latest digest must come from the owner's separately trusted record, not from files delivered by the potentially compromised application. Alternatively --expected-stream-id plus --minimum-sequence can enforce a minimum within one independently trusted stream. A minimum greater than 1 without a stream ID or exact latest digest is refused, preventing ambiguity across multiple checkpoint streams.

A valid old signature alone does not prove that a backup is latest. Without external latest/minimum pins, verification explicitly reports that no latest digest is pinned. The previous-receipt option checks one authenticated link/sequence/stream/time relationship; it does not automatically fetch or validate an entire remote lifetime history. Receipt time is the owner's signed local-clock claim, not an independently trusted timestamp.

## Guarded restore

```bash
python3 scripts/terminal_backup.py restore \
  --backup /incoming/archive-02.ttrlbackup \
  --out /restore/new-terminal.sqlite3 \
  --checkpoint /owner-records/archive-02.checkpoint \
  --owner-public-key /owner-offline/owner-public.json \
  --minimum-sequence 2 \
  --expected-checkpoint-sha256 OWNER_SAVED_64_CHARACTER_LATEST_RECEIPT_DIGEST
```

The restore path holds the exact encrypted bytes once, verifies those bytes against the signed receipt/pins and decrypts that same buffer. A file replacement between hashing and decryption cannot substitute another artifact. Signature/pin/decryption/reconciliation failure publishes no restored database. Existing exclusive destination/no-sidecar/paused-startup rules remain. Supplying signed-restore guards without a checkpoint file is refused.

For backward compatibility, restore without --checkpoint remains password-authenticated encrypted backup restoration and explicitly returns checkpoint:null; it is not owner-signature or latest-version verification. There is no automatic repair or live-execution resume.

## Limits and evidence

The existing 128 MiB backup-size limit and a 16 KiB receipt limit apply. All underlying data is covered by the exact ciphertext digest, but signing does not prove that a provider's data was truthful or complete, that raw feed semantics were independently certified, or that an owner-signed snapshot was already free of problems. A stolen owner signing key or compromised independent latest-digest store requires separate key-custody/rotation/incident controls. Local checks remain modifiable in a source fork.

321 Python tests, 16 JavaScript tests and the production build pass locally. Tests cover signature/domain/root mismatch, artifact/receipt edits, canonical encoding, malformed inputs, owner-key permissions, wrong passwords, linked receipts, independently pinned rollback guards, guarded restore and failure without database publication. A test deliberately rewrites local state and journal consistently: local reconciliation accepts that internally consistent replacement, while the independently saved original owner checkpoint rejects its replacement archive.

`python3 scripts/checkpoint_drill.py` uses disposable offline keys and a synthetic paper account to prove sign → linked verification → rollback/tamper refusal → guarded restore with paused strategy and unchanged source account. See [machine-readable proof](../evidence/checkpoint-drill-proof.json) and [fresh local tests](../evidence/checkpoint-local-tests.txt). No production owner key or off-host store was configured, no real orders were sent and no CI was run. This is an offline security feature; no new rendered UI screenshot is claimed.

Ed25519 API reference: https://cryptography.io/en/latest/hazmat/primitives/asymmetric/ed25519/
