# TradePulse OI Android v1.3.0+4

## Added
- In-app Black–Scholes–Merton option calculator; no browser or external calculator required.
- Strike selector populated from the latest saved option-chain snapshot.
- Implied volatility and selected contract LTP auto-filled from the chosen CE or PE record in local snapshot storage.
- Expiry date prefilled from the imported CSV filename when it contains a `DD-MMM-YYYY` date; expiry time is editable and defaults to 15:30 local time.
- Calculates call/put theoretical premiums, call/put delta, gamma, daily call/put theta, call/put rho per 1 percentage point, and vega per 1 percentage point.
- Displays selected-side theoretical premium versus LTP from the imported CSV.
- Cash dividend input in ₹ per share with ex-dividend date; present-value cash-dividend approximation used when it occurs before expiry.
- Saves spot, risk-free rate, cash dividend and ex-dividend date in SharedPreferences.

## Input availability
- Supplied option-chain CSV includes strike, CE/PE LTP and CE/PE IV; these are loaded from the saved local snapshot.
- Supplied CSV does not include the underlying spot price. User must enter spot manually.
- Risk-free rate is editable; initial 6.5% is a starting assumption, not live RBI data.
- Dividend is a cash amount per share, not a yield percentage. If no dividend is expected before expiry, leave it at zero. If one is expected, enter its ex-dividend date.

## Model conventions
- European Black–Scholes–Merton model. A single known cash dividend is discounted to present value and represented as an equivalent continuous dividend yield; this is an approximation.
- Time to expiry is computed to the selected expiry timestamp using a 365-day year.
- Theta is per calendar day. Vega and Rho are per 1 percentage-point change.
- Both call and put result rows use the selected CE or PE IV from the database snapshot.

## Validation
- Formula sanity-checked against the standard S=100, K=100, T=1 year, r=5%, no dividend, volatility=20% example (call approximately 10.4506; put approximately 5.5735).
- Full Flutter release build has not been run in this environment; compile with the included Codemagic workflow.
