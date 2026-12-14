# MCX Commodity Option-Chain Import Guide

1. In OI Analyzer, select **MCX Commodity** (not NSE).
2. Upload the MCX `.xlsx` workbook or CSV export.
3. Set the **MCX commodity / expiry key** (for example `GOLD 05JAN2027`). Keep it identical for successive snapshots of the same exact contract and expiry. Change it when switching contracts or expiries.
4. First upload is the baseline; the next upload for that key is compared with it.
5. Enter a strike in the lookup field or select a row to see CE and PE classifications separately.

## Supplied workbook field mapping

| Side | Field | Use |
|---|---|---|
| CALLS | OI (Lots) | Current CE open interest |
| CALLS | LTP | Current CE premium |
| Centre | Strike Price | Contract strike |
| PUTS | LTP | Current PE premium |
| PUTS | OI (Lots) | Current PE open interest |

The import is header-driven rather than tied to fixed column numbers. Snapshot movement is calculated from successive uploads:

- Premium delta = latest LTP − previous LTP
- OI delta = latest OI (Lots) − previous OI (Lots)

The file's daily `Abs. Chng` and `Chng in OI` columns are not used for the inter-upload comparison. Empty strike placeholders are skipped. Missing values stay `None`, so they cannot produce a fake zero-change signal.

The provided workbook does not contain underlying spot or implied volatility; enter those manually for Black–Scholes calculations.
