# TradePulse Desktop 1.4.0 — MongoDB OI Snapshot Manager

Windows desktop trading journal and NSE / MCX option-chain snapshot analyzer built with Python, ttkbootstrap and MongoDB.

## Setup
1. Install Python 3.10+ and MongoDB Community Server, then start the MongoDB service.
2. Extract the ZIP and run `run_windows.bat`. It creates a virtual environment and installs dependencies, including `openpyxl` for Excel workbook import.
3. For MongoDB Atlas, set `MONGODB_URI` before launching (default: `mongodb://localhost:27017`).

## v1.4.0 MCX Commodity option-chain support
- The OI Analyzer now has an **NSE / MCX Commodity** market selector.
- Existing NSE CSV parsing, old NSE `series_key` values and saved NSE snapshots are retained.
- MCX imports accept `.xlsx` and `.csv`. The importer reads the first populated worksheet and detects the two-level CALLS / PUTS layout by column names.
- MCX field mapping: CALLS `OI (Lots)` and `LTP`; middle `Strike Price`; PUTS `LTP` and `OI (Lots)`.
- Each new MCX upload compares LTP and OI (Lots) with the immediately previous saved snapshot for the same commodity/expiry series. It deliberately does not use the worksheet's daily `Abs. Chng` / `Chng in OI` fields as snapshot deltas.
- A **MCX commodity / expiry key** field lets you label the series (for example `GOLD 05JAN2027`). Reuse the same key for successive snapshots of the same contract and expiry; change it for a different commodity or expiry. This prevents mixing contracts when downloads share the generic `mcxindia.xlsx` filename.
- MCX snapshots are marked with `market=MCX` and `oi_unit=lots`; MCX series keys are namespaced (`mcx::...`). Old NSE series keys remain unchanged for backward compatibility.
- Empty strike placeholders with no CE or PE LTP/OI values are ignored. Missing values remain unavailable and do not create artificial zero-change signals.
- The supplied MCX workbook maps to 124 populated strike rows. It is a single baseline sample; upload a later matching file under the same series key to calculate market positioning.

## Existing OI features retained
- Snapshot-to-snapshot CE and PE classification: Short Build-up, Short Covering, Fresh Long Build-up and Long Unwinding.
- Snapshot history with filename, imported time, market, series and matching-strike count.
- Delete an individual OI snapshot and rebuild the latest comparison against the nearest remaining snapshot in the same series.
- **Flush ALL OI data** permanently clears all NSE and MCX records in `option_snapshots` after confirmation. It does not delete `trades` or `app_settings`.
- Export current strike-by-strike OI analysis to CSV; PCR and signal-count summaries.
- Duplicate repeat-upload detection within a series.

## OI interpretation
| Premium delta | OI delta | Signal |
|---|---|---|
| Down | Up | Short Build-up |
| Up | Down | Short Covering |
| Up | Up | Fresh Long Build-up |
| Down | Down | Long Unwinding |

Premium delta = latest LTP minus previous LTP. OI delta = latest OI minus previous OI. For MCX, OI is displayed and calculated in lots. For NSE, OI remains contracts as provided by the source file.

## Black–Scholes calculator
Use the **B&S Calculator** tab. Strike and market LTP load from the latest selected-market snapshot; IV loads if the file contains it. The MCX sample has no IV or underlying spot, so enter those manually. Verify expiry and risk-free-rate/dividend assumptions. The calculator's settings are saved in MongoDB `app_settings`.

## Trade journal
Dashboard P&L / counts / win rate; add, edit and delete trades; search and date filters; CSV/PDF reports; WhatsApp trade-tip composer.

## MongoDB collections
- `trades`: trading journal records.
- `option_snapshots`: NSE and MCX OI snapshots, identified by market and series.
- `app_settings`: Black–Scholes assumptions and saved MCX series label.

## Limitations
This app analyses uploaded files only. It does not fetch live market data or place orders. MCX signals are descriptive comparisons between two snapshots, not predictions or guaranteed trading advice.
