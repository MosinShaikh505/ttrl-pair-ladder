# Actual restored application screenshots

The screenshots below show the running program opened against a database restored from an encrypted backup, in an isolated preview checkout. They are browser captures of the application, not source-code pages or image mockups. The original working database was not replaced.

## Restored account opens paused

Session `65ec6acba4f6`, t+360, cash $9,941.93 and thirty paper fills loaded successfully. Before backup the strategy was running. The restored program shows STRATEGY PAUSED and waits for an explicit operator action. All figures use the synthetic feed, not real funds or observed exchange returns.

![Actual restored dashboard, paused](recovery-screenshots/01-restored-paused-dashboard.jpg)

## Journal and older session retained

The current session journal shows VERIFIED with 75 events. SHOW SAVED SESSIONS displays both restored accounts, including archived session `f3599136e1af`. The independent backup verification covered 76 total events across both sessions; the dialog intentionally shows only the active session chain.

![Restored journal and retained accounts](recovery-screenshots/02-restored-journal-sessions.jpg)

[Structured recovery drill](recovery-drill.json) · [164 local Python test results](recovery-local-tests.txt) · [Recovery instructions and limits](../docs/RECOVERY.md)

Local Linux recovery has been exercised. There is no claim of Windows/mobile certification, offsite retention, exchange execution or an externally anchored ledger. CI was not run.
