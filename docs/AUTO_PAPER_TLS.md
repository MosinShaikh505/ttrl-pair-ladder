# Controlled automated paper strategy and HTTPS — 1 December 2026

## Automatic virtual pair-cost decisions

The observed-data paper account now supports an explicitly armed background strategy. It uses no predictive model or future-price estimate. For an active, fresh, approved binary market, it tests both best asks plus the existing illustrative fees. If the combined per-share cost is at most 0.98, it buys up to five whole virtual shares of the cheaper outcome. On a later observation it buys the complementary leg only when that leg plus the tracked original entry cost is at most 0.99/share. Depth limits may split hedging across observations; unfilled residual inventory remains visible. These are fixed educational rules, not a profitability claim or certified venue execution strategy.

Both top levels must have sufficient whole-share liquidity for a new entry. The original timestamp-based consumption guard remains active. The same observation ID is processed once per armed job; deterministic idempotency keys protect repeated strategy requests. Entry and hedge are asynchronous and never assumed to have both filled. No new first leg opens within 30 seconds of market end. Fixed observed-paper cash/exposure/loss/order/storage limits still apply. Partial/changed inventory, failed checks or uncertain outcomes cause a safety pause; no counterfactual hedge or payout is invented.

The strategy is process-local, stopped by default and never auto-resumes after a restart. Start/rearm requires balanced inventory. Paused residual positions need manual review/hedging before rearming. Manual order routes refuse orders while automation owns that account. Virtual positions are retained on pause, source stop, expiry and shutdown. Official resolution/redemption, automatic market rotation, historical strategy equivalence and trained predictions remain unimplemented.

## Explicit authority and lifecycle

The founder CLI adds `--strategy` for `research.strategy`; exact-market `polymarket.read` and `research.paper` are also required. Existing owner licensing, registered client credential and operator session remain independent. `POST /api/research/strategy` accepts PAPER-only start/state/pause actions with slug and observed-paper account ID. A licensed signed-in operator may pause without a strategy grant; starting and reading account-specific strategy status require the matching scopes and identity.

The background worker ticks every 500ms. It checks owner deployment activation, operator session, research scopes, heartbeat and a matching actively observing feed before decisions and again before fill commit. Data freshness is independently enforced by the execution module. Feed stop, logout, grant loss, deployment loss or shutdown pauses/removes the armed job and its credentials/callbacks. Starting a feed alone never arms a strategy. No endpoint can promote this feature to real exchange execution.

The current server has one automated-paper job at a time. Status is bound to the owner account/device/market/account ID even after pause; credential contents are never exposed in status or journal records. Orders remain virtual events in the independent observed-paper journal, with no venue network calls.

## HTTP versus HTTPS

The user's message used HTTPS twice; the likely comparison was HTTP versus HTTPS. HTTP provides no TLS encryption. HTTPS uses TLS for transport confidentiality, tamper detection and server authentication when certificate verification succeeds. It does not by itself prevent application bugs, stolen passwords, malicious source forks or compromised endpoints. TLS 1.3 is preferred where supported; TLS 1.2 remains the minimum allowed here for compatibility. Older TLS versions are not enabled.

Official reference: https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Transport_Layer_Security

Two supported deployment paths are prepared:

1. **Owner TLS/mTLS reverse proxy.** Keep Python private. nginx overwrites X-Forwarded-Proto, requires owner client certificates and CIDR policy, and sets HSTS. Its HTTP redirect uses the configured fixed hostname. Compose now sets `TTRL_REQUIRE_HTTPS=1`; requests must arrive directly over TLS or from exact trusted proxy socket IPs asserting HTTPS. Configure `TTRL_TRUSTED_PROXY_IPS` for the actual network only; forwarding headers from untrusted peers are ignored. Plaintext HTTP from non-loopback peers is refused, even when strict mode is not set. Local loopback HTTP remains a development-only default outside strict mode.
2. **Direct HTTPS with mandatory mTLS.** The official entrypoint accepts `--tls-cert`, `--tls-key` and `--tls-client-ca` together. The listener requires an owner-CA client certificate; there is no direct TLS mode that disables client verification. Server keys require private POSIX permissions. TLS handshakes execute in bounded request handlers with a ten-second socket timeout; an idle plaintext client cannot block the accept loop. Actual TLS sockets are recognized without forwarding headers. Secure session cookies and HSTS are emitted for direct TLS or the trusted TLS proxy path.

Example owner-host command after provisioning owner licensing and operator authentication:

```bash
python3 -m backend.server --host 127.0.0.1 --port 8787 \
  --tls-cert /secure/server-chain.pem \
  --tls-key /secure/server-key.pem \
  --tls-client-ca /secure/owner-client-ca.pem
```

Use a properly issued certificate matching the real hostname and an independently protected owner client CA. Client apps must verify server certificates/hostnames and keep owner-client keys in secure storage. No actual production domain, CA, certificate or firewall was provisioned by this checkpoint. The nginx configuration remains an unapplied template; this is not a production penetration-test certificate or distributed DDoS defense.

## Evidence

302 Python tests, 16 JavaScript tests and the production build pass locally. Fresh local output is in [automatic-paper-local-tests.txt](../evidence/automatic-paper-local-tests.txt). Tests cover scope separation, entry/hedge, cost holds, duplicate observation refusal, partial-depth avoidance, pause/revocation/staleness, commit-time guard loss, account binding, restart, TLS enforcement, Secure/HSTS headers and actual mutual-TLS certificate acceptance/refusal. A missing client certificate and an untrusted server certificate are rejected; no verification bypass is used.

`python3 scripts/automatic_paper_drill.py` runs a real local HTTPS/mTLS server with disposable test certificates, a certificate/hostname-verifying client, mocked Gamma/CLOB responses and the actual background strategy worker. It verifies entry then hedge on two observed snapshots, no duplicate fill from the same observation, observer-stop pause and unchanged synthetic cash/journal. See [machine-readable proof](../evidence/automatic-paper-mtls-proof.json). This is actual local TLS and virtual execution evidence, not sustained public-feed connectivity or real-money execution evidence. All generated secrets are temporary and discarded.

No new rendered screenshot is claimed; the browser-to-environment preview connection was unavailable at earlier checkpoints. Existing screenshots remain historical. No CI/GitHub Actions were dispatched.
