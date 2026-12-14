# TradePulse OI Android v1.2.0

- Added snapshot history with individual snapshot deletion.
- Added confirmed flush-all operation that clears only `oi_snapshots`, preserving `trades`.
- Added OI comparison CSV export.
- Added snapshot timestamps and auto-retention label (latest 10).
- Improved Android file picking by requesting file bytes through the Storage Access Framework.
- Made CSV daily change fields optional; current LTP and OI are the required fields.
- Added identical-snapshot duplicate upload guard.
- Added OI PCR and market-positioning signal distribution to the analyzer.
