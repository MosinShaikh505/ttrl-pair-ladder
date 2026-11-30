# Visual QA status

final result: blocked

- Source visual truth: `docs/reference-overview.png`, extracted from the supplied `1000272170.mp4` at 00:00; zoomed 00:18 / 00:20 / 00:22 / 00:26 source views inspected during analysis.
- Reference dimensions: 1080×2392 recording; dashboard content is approximately 1080×1360 after removing black phone-player margins. It is a desktop terminal displayed within a phone recording, not a native phone UI.
- Implementation: `src/App.jsx`, `src/charts.jsx`, `src/styles.css`; build `dist/client/`.
- Browser target: local preview route. Browser returned **Site Unavailable / Unable to access this site**; preview relay navigation was blocked by client policy. The app root and API health returned 200 in an in-process/local probe, which is NOT a visual verification.
- Implementation screenshot: unavailable. No screenshot or source-versus-rendered comparison was fabricated.
- Viewport / density normalization: not completed because no rendered screenshot could be captured through the supported browser route.
- State: synthetic paper execution, fresh paused account by default; no original claimed profits loaded.
- Full-view comparison evidence: source inspected; rendered comparison blocked.
- Focused comparison evidence: source wallet/trades/ladder/torus labels inspected; rendered focused comparison blocked.

## Required fidelity surfaces

1. Fonts / typography: monospaced DejaVu Sans Mono / SFMono-Regular / Consolas fallback selected; exact source font unavailable. Rendered metrics and wrapping unverified.
2. Spacing / layout: source-derived three-column top region, left trades/quant and right large torus, bottom fill/trace/significance region implemented. Relative proportions require screenshot comparison and correction before claiming a faithful match.
3. Colours / tokens: dark navy background, grey-blue borders and cyan/green/red/yellow semantic palette implemented; rendered colours and contrast unverified.
4. Image / visualization quality: torus is a live mathematical Canvas inventory visualization and all plots are backend-sample-driven. No static screenshot used as the frontend. Exact torus trajectory, filament density and anti-aliasing differ or remain unmeasured. The source does not prove its geometry is a trained neural network.
5. Copy / content: panel names largely preserved, product/wallet identity replaced with TTRL paper identity, source/provenance and model-limit labels added. Original dollar profit and unsupported live status deliberately not copied.

## Findings

- [P1] Browser-rendered visual fidelity is unverified. Required fix: restore an authorized preview route, capture the same-sized content region, compare full view and focused panels, and correct actionable mismatches.
- [P1] Primary browser interactions and console errors have not been checked. Required fix: exercise start/pause/step/speed/order/limits/kill/source/journal/session/asset/outcome filters/animation, then inspect console errors.
- [P2] Responsive mobile layout is implemented but unverified. Required fix: test 393px and 760px breakpoints for overflow, touch access, dialog focus and labels.

## Comparison history

Source inspection was completed before implementation. The supported preview did not render; no completed visual QA iteration exists. Build success and the 43 backend tests do not change this status.

## Acceptance checklist still open

Capture reference and implementation at the same viewport; normalize density; inspect full-view and zoomed pairs; fix P0/P1/P2 differences; test browser actions and console; repeat visual comparison. Change final result only after evidence is obtained.


## Actual browser runtime verification — 30 November 2026

The previous browser-connectivity blocker was resolved using the supported preview. Tested the actual paper UI: initial account, twelve-share manual fill, 60x strategy, settlements, pause, persisted risk setting, ETH/DOWN filter, verified journal and kill switch. Captured seven actual application screenshots in [runtime gallery](evidence/RUNTIME_SCREENSHOTS.md). 148 Python tests passed locally; CI not run. This closes the exercised desktop-control checks only, not pixel-perfect/mobile/live-source certification.
