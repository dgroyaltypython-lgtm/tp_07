# TradePulse Android v1.4.0 — MCX Commodity Support

- Added a separate NSE / MCX market selector while retaining the existing NSE CSV path and storage.
- Added Excel workbook parsing through `excel_community`; MCX `.xlsx`, `.xls` and `.csv` imports are accepted.
- Added MCX CALLS / PUTS field mapping for `OI (Lots)`, `LTP` and `Strike Price`.
- Added explicit market-format validation to help prevent importing MCX lot-based workbooks while NSE is selected, or vice versa.
- Added a commodity + expiry series identifier prompt; successive MCX uploads only compare within the same selected series key.
- Added filtering of completely empty strike placeholders.
- Kept MCX snapshots separately in local storage; OI flush clears both NSE and MCX histories while preserving journal and Black–Scholes settings.
- Kept snapshot history, delete, export CSV, PCR, signal distribution, Black–Scholes, journal, PDF/CSV reports and WhatsApp/share features.
- The provided MCX sample contains no spot or IV, so those Black–Scholes inputs remain manual.
