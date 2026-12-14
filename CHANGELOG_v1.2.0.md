# TradePulse Desktop OI Data Management Upgrade

- Added OI snapshot history window and per-snapshot delete.
- Added confirmed flush-all that deletes only MongoDB `option_snapshots`; `trades` is kept.
- After deleting a snapshot, latest signals are recalculated against the most recent remaining snapshot from the same normalized file series.
- Added strike-by-strike OI comparison CSV export.
- Added PCR and signal-count summary.
- Normalized common export suffixes and added duplicate-upload detection.
- Added `.env` loading via python-dotenv and first-run `.env` creation in the Windows launcher.
