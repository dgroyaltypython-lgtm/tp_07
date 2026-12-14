# MCX Commodity Option-Chain Import Guide

1. Open **OI Analyzer** and switch the market to **MCX Commodity** before importing the workbook.
2. Select the MCX `.xlsx`, `.xls` or `.csv` option-chain export.
3. Confirm the **Commodity + expiry series key** (for example `GOLD 05JAN2027`). Use exactly the same key for later snapshots of the same commodity contract and expiry. Change the key when you change the contract or expiry.
4. The first file is saved as a baseline. Upload a later snapshot from the same series to calculate the market status.
5. Enter a strike price or tap a strike in the list. CE and PE results are shown separately.

## Columns detected in the supplied workbook

| Side | Field | Use |
|---|---|---|
| CALLS | OI (Lots) | Current CE open interest |
| CALLS | LTP | Current CE premium |
| Centre | Strike Price | Contract strike |
| PUTS | LTP | Current PE premium |
| PUTS | OI (Lots) | Current PE open interest |

The parser uses the column labels, not fixed column numbers. It ignores the workbook's daily `Abs. Chng` and `Chng in OI` values when calculating changes between app uploads. It calculates:

- Premium delta = latest LTP − previous LTP
- OI delta = latest OI (Lots) − previous OI (Lots)

A missing LTP or OI remains unavailable and is shown as insufficient data. Completely empty strike placeholders are skipped.

## Black–Scholes note

The supplied workbook does not provide underlying spot or implied volatility. These must be entered manually in the app's Black–Scholes calculator; the app does not invent these values.
