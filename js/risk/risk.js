// Risk management
window.APEX = window.APEX || {};

window.APEX.canTrade = function(portfolio, maxPositions, maxTrades) {
  maxPositions = maxPositions || 3; maxTrades = maxTrades || 5;
  var openCount = Object.keys(portfolio.positions).length;
  if (openCount >= maxPositions) return { ok: false, reason: "Max positions reached" };
  if (portfolio.tradesCount >= maxTrades) return { ok: false, reason: "Max trades reached" };
  return { ok: true };
};

window.APEX.checkDrawdown = function(portfolio, maxDdPct) {
  maxDdPct = maxDdPct || 5;
  var equity = portfolio.cash + Object.keys(portfolio.positions).reduce(function(a, k) { var p = portfolio.positions[k]; return a + p.qty * p.entryPrice; }, 0);
  var dd = portfolio.peakEquity > 0 ? ((portfolio.peakEquity - equity) / portfolio.peakEquity) * 100 : 0;
  return { exceeded: dd > maxDdPct, drawdown: window.APEX.r2(dd) };
};

window.APEX.shouldExit = function(pos, price) {
  if (price >= pos.target) return { exit: true, reason: "Target hit" };
  if (price <= pos.stopLoss) return { exit: true, reason: "Stop-loss hit" };
  return { exit: false };
};

window.APEX.calcPositionSize = function(cash, riskPct, price, stopPct) {
  stopPct = stopPct || 0.02;
  var riskAmt = cash * (riskPct / 100);
  var stopDist = price * stopPct;
  if (stopDist === 0) return 0;
  return Math.max(1, Math.floor(riskAmt / stopDist));
};

window.APEX.calcStopLoss = function(entry, dir, pct) {
  pct = pct || 0.02;
  return dir === "BUY" ? window.APEX.r2(entry * (1 - pct)) : window.APEX.r2(entry * (1 + pct));
};

window.APEX.calcTarget = function(entry, dir, pct) {
  pct = pct || 0.03;
  return dir === "BUY" ? window.APEX.r2(entry * (1 + pct)) : window.APEX.r2(entry * (1 - pct));
};
