import 'dart:math' as math;

/// European Black–Scholes–Merton pricing and first-/second-order Greeks.
/// Vega and rho are reported per 1 percentage-point move; theta is per calendar day.
class BlackScholesResult {
  final double callPremium, putPremium;
  final double callDelta, putDelta, gamma;
  final double callThetaPerDay, putThetaPerDay;
  final double callRhoPerPct, putRhoPerPct, vegaPerPct;

  const BlackScholesResult({
    required this.callPremium,
    required this.putPremium,
    required this.callDelta,
    required this.putDelta,
    required this.gamma,
    required this.callThetaPerDay,
    required this.putThetaPerDay,
    required this.callRhoPerPct,
    required this.putRhoPerPct,
    required this.vegaPerPct,
  });
}

double _normalPdf(double x) => math.exp(-0.5 * x * x) / math.sqrt(2 * math.pi);

double _normalCdf(double x) {
  // Abramowitz & Stegun 7.1.26 approximation; sufficient for a trading calculator.
  final sign = x < 0 ? -1.0 : 1.0;
  final z = x.abs() / math.sqrt(2);
  final t = 1 / (1 + 0.3275911 * z);
  final erf = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * math.exp(-z * z);
  return 0.5 * (1 + sign * erf);
}

BlackScholesResult blackScholes({
  required double spot,
  required double strike,
  required double yearsToExpiry,
  required double volatility,
  required double riskFreeRate,
  required double dividendYield,
}) {
  if (spot <= 0 || strike <= 0 || yearsToExpiry <= 0 || volatility <= 0) {
    throw ArgumentError('Spot, strike, time to expiry and volatility must be greater than zero.');
  }
  final t = yearsToExpiry;
  final sigma = volatility;
  final sqrtT = math.sqrt(t);
  final d1 = (math.log(spot / strike) + (riskFreeRate - dividendYield + 0.5 * sigma * sigma) * t) / (sigma * sqrtT);
  final d2 = d1 - sigma * sqrtT;
  final discountR = math.exp(-riskFreeRate * t);
  final discountQ = math.exp(-dividendYield * t);
  final nd1 = _normalCdf(d1);
  final nd2 = _normalCdf(d2);
  final nMinusD1 = _normalCdf(-d1);
  final nMinusD2 = _normalCdf(-d2);
  final pdf = _normalPdf(d1);

  final call = spot * discountQ * nd1 - strike * discountR * nd2;
  final put = strike * discountR * nMinusD2 - spot * discountQ * nMinusD1;
  final gamma = discountQ * pdf / (spot * sigma * sqrtT);
  final commonTheta = -(spot * discountQ * pdf * sigma) / (2 * sqrtT);
  final callTheta = commonTheta - riskFreeRate * strike * discountR * nd2 + dividendYield * spot * discountQ * nd1;
  final putTheta = commonTheta + riskFreeRate * strike * discountR * nMinusD2 - dividendYield * spot * discountQ * nMinusD1;
  final vega = spot * discountQ * pdf * sqrtT / 100.0;
  final callRho = strike * t * discountR * nd2 / 100.0;
  final putRho = -strike * t * discountR * nMinusD2 / 100.0;

  return BlackScholesResult(
    callPremium: call < 0 && call > -1e-9 ? 0 : call,
    putPremium: put < 0 && put > -1e-9 ? 0 : put,
    callDelta: discountQ * nd1,
    putDelta: discountQ * (nd1 - 1),
    gamma: gamma,
    callThetaPerDay: callTheta / 365.0,
    putThetaPerDay: putTheta / 365.0,
    callRhoPerPct: callRho,
    putRhoPerPct: putRho,
    vegaPerPct: vega,
  );
}
