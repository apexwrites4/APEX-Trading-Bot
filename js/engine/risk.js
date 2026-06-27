// Risk Manager - Position limits, drawdown, position sizing
window.APEX = window.APEX || {};

window.APEX.RiskManager = function(config) {
  config = config || {};
  this.maxPositions = config.maxPositions || 3;
  this.maxTradesPerDay = config.maxTradesPerDay || 5;
  this.maxDrawdownPct = config.maxDrawdownPct || 5;
  this.riskPerTradePct = config.riskPerTradePct || 2;
  this.stopLossPct = config.stopLossPct || 0.02;
  this.takeProfitPct = config.takeProfitPct || 0.03;
  this.r2 = function(n) { return Math.round(n * 100) / 100; };
};

// Check if we can open a new position
window.APEX.RiskManager.prototype.canOpenPosition = function(portfolio) {
  var openCount = Object.keys(portfolio.positions).length;
  if (openCount >= this.maxPositions) return { ok: false, reason: "Max positions (" + this.maxPositions + ") reached" };
  if (portfolio.tradesCount >= this.maxTradesPerDay) return { ok: false, reason: "Max trades (" + this.maxTradesPerDay + ") reached" };
  return { ok: true };
};

// Check if drawdown limit is exceeded
window.APEX.RiskManager.prototype.checkDrawdown = function(portfolio, currentEquity) {
  if (portfolio.peakEquity <= 0) return { exceeded: false, drawdown: 0 };
  var dd = ((portfolio.peakEquity - currentEquity) / portfolio.peakEquity) * 100;
  return { exceeded: dd > this.maxDrawdownPct, drawdown: this.r2(dd) };
};

// Check if a position should be exited
window.APEX.RiskManager.prototype.shouldExit = function(pos, currentPrice) {
  if (currentPrice >= pos.target) return { exit: true, reason: "Target hit" };
  if (currentPrice <= pos.stopLoss) return { exit: true, reason: "Stop-loss hit" };
  return { exit: false };
};

// Calculate position size based on risk
window.APEX.RiskManager.prototype.calcPositionSize = function(cash, entryPrice) {
  if (entryPrice <= 0) return { qty: 0, cost: 0, stopLoss: 0, target: 0 };
  var riskAmount = cash * (this.riskPerTradePct / 100);
  var stopLoss = this.r2(entryPrice * (1 - this.stopLossPct));
  var stopDistance = entryPrice - stopLoss;
  if (stopDistance <= 0) return { qty: 0, cost: 0, stopLoss: stopLoss, target: this.r2(entryPrice * (1 + this.takeProfitPct)) };
  var qty = Math.max(1, Math.floor(riskAmount / stopDistance));
  var cost = this.r2(entryPrice * qty);
  return { qty: qty, cost: cost, stopLoss: stopLoss, target: this.r2(entryPrice * (1 + this.takeProfitPct)) };
};

// Validate a proposed trade
window.APEX.RiskManager.prototype.validateTrade = function(portfolio, symbol, qty, entryPrice) {
  var check = this.canOpenPosition(portfolio);
  if (!check.ok) return check;
  var cost = this.r2(entryPrice * qty);
  if (cost > portfolio.cash) return { ok: false, reason: "Insufficient cash" };
  if (cost <= 0) return { ok: false, reason: "Invalid trade size" };
  return { ok: true };
};

window.APEX.riskManager = new window.APEX.RiskManager();
