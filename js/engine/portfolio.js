// Portfolio Engine - State management, scanning orchestration
window.APEX = window.APEX || {};

window.APEX.PortfolioEngine = function() {
  this.r2 = function(n) { return Math.round(n * 100) / 100; };
};

window.APEX.PortfolioEngine.prototype.init = function() {
  return {
    capital: 10000000, cash: 10000000, cumulativePnl: 0, peakEquity: 10000000,
    positions: {}, trades: [], equityCurve: [{ t: 0, equity: 10000000, drawdown: 0 }],
    dailyPnl: 0, weeklyPnl: 0, monthlyPnl: 0,
    tradesCount: 0, winCount: 0, lossCount: 0, scanCount: 0
  };
};

// Run a full scan cycle: signals -> execution -> portfolio update
window.APEX.PortfolioEngine.prototype.scan = function(portfolio, prices, mode) {
  var signalEngine = window.APEX.signalEngine;
  var execEngine = window.APEX.executionEngine;

  // Generate signals for all symbols
  var signals = signalEngine.generateSignals(window.APEX.NIFTY50, mode, {}, prices);

  // Check exits
  var exits = execEngine._checkExits(portfolio, prices);

  // Process entries
  var entries = execEngine._processEntries(portfolio, signals, prices);

  // Apply to portfolio
  var result = execEngine.applyToPortfolio(portfolio, entries, exits);

  // Update scan count
  result.portfolio.scanCount = (result.portfolio.scanCount || 0) + 1;

  // Update equity curve with current prices
  var eq = window.APEX.positionManager.getEquity(result.portfolio, prices);
  result.portfolio.peakEquity = Math.max(result.portfolio.peakEquity, eq);
  var dd = result.portfolio.peakEquity > 0 ? window.APEX.r2(((result.portfolio.peakEquity - eq) / result.portfolio.peakEquity) * 100) : 0;
  result.portfolio.equityCurve = result.portfolio.equityCurve.slice(-199);
  result.portfolio.equityCurve.push({ t: result.portfolio.scanCount, equity: window.APEX.r2(eq || result.portfolio.capital), drawdown: dd });

  return result;
};

// Update equity curve with current prices
window.APEX.PortfolioEngine.prototype.updateEquityCurve = function(portfolio, prices) {
  var equity = window.APEX.positionManager.getEquity(portfolio, prices);
  var peak = Math.max(portfolio.peakEquity, equity);
  var dd = peak > 0 ? this.r2(((peak - equity) / peak) * 100) : 0;
  var curve = portfolio.equityCurve.slice(-199);
  curve.push({ t: portfolio.scanCount, equity: this.r2(equity), drawdown: dd });
  return { equity: this.r2(equity), peakEquity: peak, drawdown: dd, equityCurve: curve };
};

window.APEX.portfolioEngine = new window.APEX.PortfolioEngine();
