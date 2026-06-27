// Position Manager - Tracks open positions, calculates P&L
window.APEX = window.APEX || {};

window.APEX.PositionManager = function() {
  this.r2 = function(n) { return Math.round(n * 100) / 100; };
};

// Get all open positions as array
window.APEX.PositionManager.prototype.getOpenPositions = function(portfolio) {
  return Object.keys(portfolio.positions).map(function(k) {
    return Object.assign({ symbol: k }, portfolio.positions[k]);
  });
};

// Calculate unrealized P&L for a position
window.APEX.PositionManager.prototype.getUnrealizedPnl = function(pos, currentPrice) {
  return {
    pnl: this.r2((currentPrice - pos.entryPrice) * pos.qty),
    pnlPct: this.r2(((currentPrice - pos.entryPrice) / pos.entryPrice) * 100)
  };
};

// Calculate total unrealized P&L across all positions
window.APEX.PositionManager.prototype.getTotalUnrealizedPnl = function(portfolio, prices) {
  var self = this;
  return Object.keys(portfolio.positions).reduce(function(total, sym) {
    var pos = portfolio.positions[sym];
    var price = prices[sym] ? prices[sym].price : pos.entryPrice;
    return total + self.r2((price - pos.entryPrice) * pos.qty);
  }, 0);
};

// Calculate current equity
window.APEX.PositionManager.prototype.getEquity = function(portfolio, prices) {
  var self = this;
  var invested = Object.keys(portfolio.positions).reduce(function(a, k) {
    var pos = portfolio.positions[k];
    return a + pos.qty * (prices[k] ? prices[k].price : pos.entryPrice);
  }, 0);
  return this.r2(portfolio.cash + invested);
};

// Get position summary for display
window.APEX.PositionManager.prototype.getPositionSummary = function(portfolio, prices) {
  var self = this;
  return this.getOpenPositions(portfolio).map(function(pos) {
    var cur = prices[pos.symbol] ? prices[pos.symbol].price : pos.entryPrice;
    var upnl = self.getUnrealizedPnl(pos, cur);
    return Object.assign({}, pos, {
      currentPrice: cur,
      unrealizedPnl: upnl.pnl,
      unrealizedPnlPct: upnl.pnlPct,
      toTarget: pos.target > 0 ? self.r2(((pos.target - cur) / pos.target) * 100) : 0,
      toStopLoss: pos.stopLoss > 0 ? self.r2(((cur - pos.stopLoss) / pos.stopLoss) * 100) : 0
    });
  });
};

window.APEX.positionManager = new window.APEX.PositionManager();
