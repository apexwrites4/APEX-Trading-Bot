// Performance Engine - Calculates performance metrics
window.APEX = window.APEX || {};

window.APEX.PerformanceEngine = function() {
  this.r2 = function(n) { return Math.round(n * 100) / 100; };
};

// Calculate win rate from closed trades
window.APEX.PerformanceEngine.prototype.getWinRate = function(portfolio) {
  var closed = portfolio.trades.filter(function(t) { return t.status === "CLOSED"; });
  if (closed.length === 0) return 0;
  var wins = closed.filter(function(t) { return (t.pnl || 0) > 0; }).length;
  return this.r2((wins / closed.length) * 100);
};

// Calculate profit factor
window.APEX.PerformanceEngine.prototype.getProfitFactor = function(portfolio) {
  var closed = portfolio.trades.filter(function(t) { return t.status === "CLOSED"; });
  var grossProfit = 0, grossLoss = 0;
  closed.forEach(function(t) {
    if ((t.pnl || 0) > 0) grossProfit += t.pnl; else grossLoss += Math.abs(t.pnl || 0);
  });
  if (grossLoss === 0) return grossProfit > 0 ? "Infinity" : 0;
  return this.r2(grossProfit / grossLoss);
};

// Calculate Sharpe ratio (simplified)
window.APEX.PerformanceEngine.prototype.getSharpeRatio = function(portfolio) {
  var closed = portfolio.trades.filter(function(t) { return t.status === "CLOSED"; });
  if (closed.length < 2) return 0;
  var returns = closed.map(function(t) { return t.pnl || 0; });
  var avg = returns.reduce(function(a, b) { return a + b; }, 0) / returns.length;
  var variance = returns.reduce(function(a, b) { return a + (b - avg) * (b - avg); }, 0) / returns.length;
  var stdDev = Math.sqrt(variance);
  if (stdDev === 0) return 0;
  return this.r2((avg / stdDev) * Math.sqrt(252)); // Annualized
};

// Calculate max drawdown from equity curve
window.APEX.PerformanceEngine.prototype.getMaxDrawdown = function(equityCurve) {
  if (!equityCurve || equityCurve.length < 2) return 0;
  var peak = equityCurve[0].equity, maxDd = 0;
  for (var i = 1; i < equityCurve.length; i++) {
    if (equityCurve[i].equity > peak) peak = equityCurve[i].equity;
    var dd = peak > 0 ? ((peak - equityCurve[i].equity) / peak) * 100 : 0;
    if (dd > maxDd) maxDd = dd;
  }
  return this.r2(maxDd);
};

// Get average win/loss
window.APEX.PerformanceEngine.prototype.getAvgWinLoss = function(portfolio) {
  var closed = portfolio.trades.filter(function(t) { return t.status === "CLOSED"; });
  var wins = closed.filter(function(t) { return (t.pnl || 0) > 0; });
  var losses = closed.filter(function(t) { return (t.pnl || 0) < 0; });
  var avgWin = wins.length > 0 ? wins.reduce(function(a, t) { return a + t.pnl; }, 0) / wins.length : 0;
  var avgLoss = losses.length > 0 ? losses.reduce(function(a, t) { return a + (t.pnl || 0); }, 0) / losses.length : 0;
  return { avgWin: this.r2(avgWin), avgLoss: this.r2(avgLoss), largestWin: this.r2(wins.length > 0 ? Math.max.apply(null, wins.map(function(t) { return t.pnl; })) : 0), largestLoss: this.r2(losses.length > 0 ? Math.min.apply(null, losses.map(function(t) { return t.pnl || 0; })) : 0) };
};

// Get score distribution
window.APEX.PerformanceEngine.prototype.getScoreDistribution = function(signals) {
  return {
    "90-100": signals.filter(function(s) { return s.total >= 90; }).length,
    "75-89": signals.filter(function(s) { return s.total >= 75 && s.total < 90; }).length,
    "60-74": signals.filter(function(s) { return s.total >= 60 && s.total < 75; }).length,
    "45-59": signals.filter(function(s) { return s.total >= 45 && s.total < 60; }).length,
    "0-44": signals.filter(function(s) { return s.total < 45; }).length
  };
};

window.APEX.performanceEngine = new window.APEX.PerformanceEngine();
