# Prototype Instructions

Run the local server yourself and open the preview in the browser available to this environment. Do not give the user server-start instructions when you can run it.

Before making substantial visual changes, use the Product Design plugin's `get-context` skill when the visual source is unclear or no longer matches the current goal. When the user gives durable prototype-specific design feedback, preferences, or decisions, record them in `AGENTS.md`.

When implementing from a selected generated mock, treat that image as the source of truth for layout, component anatomy, density, spacing, color, typography, visible content, and hierarchy.

Build app UI in `src/`. Keep `.openai/hosting.json`, `worker/index.js`, `scripts/prepare-sites-build.mjs`, and `tests/sites-worker.test.mjs` intact so the same local prototype can be handed to Sites. Before a Sites handoff, run `npm run build` and `npm run test:sites`; the build must leave `dist/client/index.html`, `dist/server/index.js`, and `dist/.openai/hosting.json`.

## Durable owner instructions

- Do not run CI or dispatch GitHub Actions; the owner explicitly prohibited it. Local verification is permitted.
- Keep default mode DEMO and require founder-controlled server-side approval for research capabilities. Live execution remains locked until separately implemented and verified.
- Preserve the source-derived desktop terminal. Windows console launcher and Android HTTPS demo-client binaries have been cross-built; neither has device-runtime certification. iOS source is delivered without a built IPA.

- Owner requested a very fast system. Use measured before/after improvements and preserve accounting/authorization. Do not claim world-fastest, live-exchange latency or native-device performance without the corresponding evidence.

- Owner requests work-process screenshots after each completed next milestone. Capture actual rendered states; label any screenshot/connectivity blockers and never fabricate runtime evidence.

- Owner clarified screenshots must show the program actually running after interaction tests, resembling the supplied video. GitHub/code/document screenshots do not satisfy this request.

- Owner expanded scope to broad crypto discovery, candle/strategy education and the six delivery areas (health, rotation, raw replay, live-data paper, founder console, native clients). Preserve distinctions between synthetic lessons, public research data, trained models and real execution. Do not claim all coins/strategies or future certainty. Track incomplete areas explicitly.

- Owner requested copy/reverse-engineering resistance, owner-only runtime authorization and firewall hardening. Official startup now requires a separate owner-signed deployment license; execution mode remains DEMO. Do not claim source-distributed local checks are unpatchable, hardware-attested or a substitute for owner-hosted core services. Never publish activation/private-key files.

- Owner requests an updated as-is market-value estimate with each completed update. Maintain docs/VALUATION_TRACKER.md, distinguish sale value from replacement cost and future scope, and do not mechanically increase the range per feature/test/commit.

- Owner requested authorship wording: use "Prepared by Mosin Liyakat Shaikh" in README rather than "Prepared for"; keep the existing reference-video/source limitations factual.

- Owner directs completing paper and real-money backend/web capabilities before EXE/APK/iOS packaging. Build agentic automation within founder-controlled limits; actual real-money order activation requires separate explicit owner permission.
- Agentic planner/coordinator/bridge work now has local tests and fixture-based virtual-fill/recovery proof, but remains inactive development functionality without an active endpoint/worker or hedge/exit lifecycle, even when its tested source is present on main. Never represent fixture tests as Binance private trading or independent certification. Activation requires code-bound approvals and fresh integration checks.

- Owner explicitly requested native packaging on 2 December 2026, superseding the earlier sequencing preference. Keep paper-only gates, state launcher/client-shell scope, and never imply an iOS IPA exists without an actual signed build. Do not run CI.
