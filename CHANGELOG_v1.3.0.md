# TradePulse Desktop v1.3.0

- Added in-app Black–Scholes–Merton calculator tab.
- Strike and CE/PE IV auto-load from the latest MongoDB `option_snapshots` document.
- Selected contract LTP from the uploaded CSV is shown and compared with theoretical premium; it is not live streaming data.
- Expiry is prefilled from a `DD-MMM-YYYY` date in the source filename when present; verify expiry and time.
- Spot is not present in the supplied CSV, so it is entered manually and saved in MongoDB `app_settings`.
- Risk-free rate (initial 6.5%) and cash dividend in ₹ per share are editable and saved; specify an ex-dividend date when dividend occurs before expiry.
- Computes call/put premiums, delta, gamma, theta per day, rho per 1% and vega per 1%.
- Parser stores CE IV and PE IV in snapshot data. Older snapshots without IV require a one-time CSV re-import.
- Formula sanity-checked against a standard Black–Scholes benchmark.
