# Actual running program — browser test and screenshots

Captured on 30 November 2026 from the running React frontend and Python/SQLite paper backend, using the supported preview. Source checkpoint: `7bdb2e6f95f6d0eae726d25cbb321064d8a9c3f9`. These are unedited browser screenshots of the application itself. The previous repository-page images were process documentation; this gallery is the runtime evidence requested by the owner.

All trades and displayed funds are synthetic. No exchange order, wallet transfer or real money was used. The UI is an independent implementation based on the supplied video; this run does not certify pixel-perfect equivalence.

## Fresh account

Initial session `f3568d8ee101`: $10,000 cash, zero fills, zero P&L. Empty charts state that samples have not arrived yet.

![Initial running dashboard](runtime-screenshots/01-dashboard-initial.jpg)

## Paper order submission

Entered BTC / UP, twelve shares, $0.55 limit and clicked SUBMIT PAPER BUY. The server returned twelve shares filled across two depth levels, $6.3618 including $0.1498 fees. Cash updated to $9,993.64; inventory and the fill card updated. The screenshot shows the actual ticket immediately before submission.

![Paper order ticket](runtime-screenshots/02-paper-order-ticket.jpg)

## Automated strategy, charts and settlements

Selected 60× replay speed and START PAPER. Observed changing charts, new UP/DOWN fill cards, decision traces and synthetic settlements. The screenshot was captured while the strategy was running around t+720s. It includes negative P&L: this is not a claim of profitability. Then clicked PAUSE at t+780s; the UI showed 43 fills and four settled markets, cash $9,932.39, equity $9,998.64 and P&L −$1.36.

![Strategy running with actual paper fills and charts](runtime-screenshots/03-strategy-running.jpg)

## Journal verification

Opened JOURNAL. The dialog displayed VERIFIED and 151 events before the later risk-setting and kill events. A local hash chain is not independently anchored proof.

![Journal dialog](runtime-screenshots/04-journal-verified.jpg)

## Saved risk controls

While paused, changed max order from $50 to $45 and saved. Reopened RISK and verified the field remained $45.

![Persisted risk control](runtime-screenshots/05-risk-controls-saved.jpg)

## Founder approval lock

Opened DATA SOURCE and verified DEMO ACCOUNT, LIVE EXECUTION LOCKED, and NOT CONFIGURED — RESEARCH LOCKED. No credentials or grants were entered and no external research feed was enabled.

![Founder approval lock](runtime-screenshots/06-founder-approval-locked.jpg)

## Emergency stop

Switched ETH and the DOWN filter, confirmed corresponding ETH DOWN fill cards, then returned to BTC / ALL. Clicked KILL. The UI displayed KILL SWITCH ACTIVE and disabled START PAPER and PAPER ORDER; existing inventory remained visible.

![Kill switch with disabled order controls](runtime-screenshots/07-kill-switch-active.jpg)

## Verification scope

148 Python regression tests passed locally after the browser run: [complete output](runtime-local-tests.txt). [Structured browser observations](runtime-browser-results.json) retain the checks and accounting figures. No application-origin errors were observed in inspected browser logs; the browser extension emitted metadata errors. No CI was run.

Desktop controls and rendered charts were exercised at a 1348px browser width. Full-page screenshots are taller than the visible viewport, and modal screenshots use the viewport. Responsive mobile layouts, physical devices, founder-approved live research/replay and real exchange execution are not certified by these screenshots.
