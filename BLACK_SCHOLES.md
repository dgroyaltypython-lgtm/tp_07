# TradePulse Black–Scholes–Merton calculator

The in-app calculator follows the reference page's input/output structure: Spot, Strike, Expiry, Volatility, Interest and Dividend; outputs include call/put premium, call/put delta, gamma, call/put theta, call/put rho and vega. Reference: https://zerodha.com/black-scholes/.

## Database mapping
- Strike: latest saved option-chain snapshot.
- CE IV / PE IV: loaded from the selected contract row. Select CE or PE as the volatility source. The selected side's IV is used as the common volatility input for both call and put outputs, following the single-volatility reference input.
- CE / PE LTP: selected-side LTP from the latest imported CSV snapshot, shown for comparison. It is not live streaming data.
- Expiry: prefilled from a `DD-MMM-YYYY` date in the CSV filename when available; verify it and set the correct expiry time.
- Spot: not present in the supplied CSV, therefore entered manually. Spot is saved locally.
- Risk-free rate: editable annual percentage; the initial 6.5% is only a starting assumption, not a live RBI rate. Saved locally.
- Dividend: cash amount in rupees per share. If a cash dividend is expected before expiry, enter the ex-dividend date. Both are saved locally. For contracts without a dividend during the option's life, leave the cash dividend at zero.

## Cash-dividend treatment
For a single known cash dividend D with ex-dividend time tD before expiry, the calculator discounts the dividend to present value: `PV(D) = D × exp(-r × tD)`. It converts the resulting prepaid-spot adjustment into an equivalent continuous dividend yield over the option's life, then applies the standard BSM formulas. This is a practical approximation for one known cash dividend, not a claim to reproduce Zerodha's internal implementation exactly. The official Zerodha usage guide describes dividend as a rupee-per-share amount and asks for the ex-dividend date when it falls within expiry.

## Model equations and conventions
Let S be spot, K strike, T years to expiry, r continuously compounded risk-free rate, q the equivalent continuous dividend yield derived from the cash-dividend adjustment (zero when no dividend is entered), and sigma annualized volatility.

`d1 = [ln(S/K) + (r - q + sigma^2/2)T] / (sigma sqrt(T))`
`d2 = d1 - sigma sqrt(T)`

`Call = S exp(-qT) N(d1) - K exp(-rT) N(d2)`
`Put = K exp(-rT) N(-d2) - S exp(-qT) N(-d1)`

Greeks use standard European BSM definitions. Theta is divided by 365 to display per calendar day. Vega and Rho are divided by 100 to display per 1 percentage-point change. Time is actual seconds to expiry divided by 365 days.

The model assumes European exercise, constant volatility/rates, no transaction costs, and a simplified single cash-dividend adjustment. It does not model early exercise, complex discrete-dividend schedules, liquidity or volatility-surface changes. Theoretical values are estimates, not market guarantees or trading advice.
