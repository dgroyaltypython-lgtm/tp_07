# TradePulse OI — Android Trading Journal & Snapshot Analyzer

Flutter Android app for a personal trading journal, NSE and MCX option-chain snapshot analysis, reports, WhatsApp trade setups and an in-app Black–Scholes calculator.

## v1.4.0 — MCX Commodity option-chain support
- Keeps the existing NSE option-chain CSV workflow and NSE history separate and unchanged.
- Adds a **NSE / MCX Commodity** selector in OI Analyzer.
- MCX imports accept `.xlsx`, `.xls` and `.csv` files. The supplied `sample_data/mcx-commodity-option-chain-sample.xlsx` is the workbook format used to map the importer.
- Reads the two-level CALLS / PUTS header structure and identifies columns by header name rather than hard-coded positions:
  - CALLS side: `OI (Lots)`, `LTP`.
  - Middle column: `Strike Price`.
  - PUTS side: `LTP`, `OI (Lots)`.
- MCX comparisons use **LTP delta and OI (Lots) delta between two saved uploads**. The workbook's daily `Abs. Chng` and `Chng in OI` fields are not used as snapshot-to-snapshot deltas.
- MCX CE and PE are classified independently as Short Build-up, Short Covering, Fresh Long Build-up or Long Unwinding.
- MCX snapshots are stored in a separate local preference key (`oi_commodity_snapshots`); NSE remains in `oi_snapshots`.
- After selecting a commodity file, the app asks for a **commodity + expiry series key** (for example `GOLD 05JAN2027`). Reuse the same key for every snapshot of that exact contract/expiry; change it when switching contracts. This prevents comparing two different commodities or expiries accidentally.
- The app filters out strike placeholders where both CE and PE have no LTP/OI market data. Missing values are treated as unavailable, not zero.
- The uploaded MCX workbook does not contain IV or underlying spot. Enter both manually in the Black–Scholes calculator. LTP and strike can be prefilled from the selected snapshot; IV is not fabricated.

## OI data management (v1.2+)
- Delete individual snapshots from OI Analyzer → Snapshot history.
- **Flush all OI Analyzer data** permanently removes both NSE and MCX snapshots after confirmation.
- Trades, trading journal, reports and saved Black–Scholes assumptions are not deleted by OI flush.
- Snapshot history shows filenames and timestamps. The app retains at most the latest 10 uploads per selected market.
- Export strike-by-strike CE/PE comparison as CSV.
- Duplicate snapshot values are detected within the same contract series and are not added twice.
- Deleting a snapshot rebuilds the latest comparison against the nearest remaining earlier snapshot in the same series.

## OI signal definitions
The app compares **current LTP with previous LTP** and **current OI with previous OI** independently for CE and PE. It does not use daily exchange `CHNG` or `CHNG IN OI` fields as snapshot deltas.

| Premium delta | OI delta | Classification |
|---|---|---|
| Down | Up | Short Build-up |
| Up | Down | Short Covering |
| Up | Up | Fresh Long Build-up |
| Down | Down | Long Unwinding |
| No clear movement | Any | Neutral / No clear signal |

## Upload workflow
1. Open OI Analyzer and select **NSE** or **MCX Commodity**.
2. Upload the first file for the selected instrument/contract and expiry. It becomes the baseline.
3. For MCX, enter a series key such as `GOLD 05JAN2027`; reuse exactly that key for subsequent snapshots of the same contract and expiry.
4. Upload a later snapshot. TradePulse compares the latest LTP and OI against the previous snapshot in that same series.
5. Enter a strike or tap it in the comparison list to see separate CE and PE status.

The supplied `mcxindia.xlsx` sample maps to 124 populated strike rows after empty strike placeholders are removed. Only one MCX snapshot was supplied, so it is a parser/input sample and baseline; a second later export is needed to produce actual MCX signal comparisons.

## Other features retained
- Dashboard with trade count, realised P&L and win rate.
- Add/edit/delete trade records, journal search and date range filter.
- Trading journal CSV export and PDF reports.
- WhatsApp/share-sheet tip builder for BUY/SELL, entry, stop-loss, targets and reasoning. You confirm and send the message.
- In-app Black–Scholes calculator with theoretical call/put prices and Greeks.

## Black–Scholes data notes
The calculator loads strike and LTP from the active market's latest saved option-chain snapshot. If IV exists in the file it can prefill it; the MCX sample does not provide IV, so enter volatility manually. The MCX workbook also does not contain underlying spot, so enter spot manually. Verify expiry, rate and any dividend assumptions before calculating. See `BLACK_SCHOLES.md` for model formulas and conventions.

## Codemagic build — important repository layout
The `codemagic.yaml` file is at the **project root** in this ZIP. After extracting, open the `TradePulse_OI` folder, select **all files and folders inside it** (including the hidden `.gitignore` and `codemagic.yaml`), and upload/push those contents directly to the **root of the GitHub repository**. Do not put the entire `TradePulse_OI` folder inside another repository folder.

The GitHub repository root must look like this:
```text
repository-root/
  codemagic.yaml
  pubspec.yaml
  lib/
  assets/
  sample_data/
  README.md
  .gitignore
```

Then connect that GitHub repository in Codemagic, click **Check for configuration file**, select workflow `tradepulse-android-release`, run the workflow, and download `app-release.apk` from build artifacts..

The workflow regenerates the Android platform folder, sets Android `compileSdk` to 36, resolves dependencies and builds the release APK. The project uses `excel_community` to read Excel workbooks, so Flutter/Dart stable must resolve the package SDK requirement (Dart 3.6+). A full Flutter release build was not run in this packaging environment; run Codemagic for compilation verification.

## Limitations
This is uploaded-file, offline analysis. It does not fetch live market prices, execute trades or guarantee market direction. The MCX sample has no spot or IV. Signals are descriptive snapshot changes, not predictions or trading recommendations.
