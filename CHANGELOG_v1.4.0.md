# TradePulse Desktop v1.4.0 — MCX Commodity Support

- Added separate NSE / MCX market selector.
- Added `.xlsx` parsing through `openpyxl` while preserving NSE `.csv` handling.
- Added MCX column-name mapping for CALLS/PUTS OI (Lots), LTP and Strike Price.
- Added format checks to prevent wrong-market imports.
- Added a saved commodity + expiry series key so separate contracts are never automatically compared with each other.
- Kept legacy NSE series keys unchanged for existing MongoDB history.
- Filters completely empty strike placeholders and records OI unit metadata.
- Preserved snapshot history/delete/flush, OI CSV export, PCR/signal summary, Black–Scholes, trade journal, PDF/CSV and WhatsApp features.
