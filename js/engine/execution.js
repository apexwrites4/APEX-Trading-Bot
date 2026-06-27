// Execution Engine - Processes signals into orders, handles trade lifecycle
window.APEX = window.APEX || {};

window.APEX.ExecutionEngine = function() {
  this.r2 = function(n) { return Math.round(n * 100) / 100; };
};

// Process scan results: check exits first, then entries
window.APEX.ExecutionEngine.prototype.processTick = function(portfolio, prices, mode) {
  var risk = window.APEX.riskManager;
  var signals = window.APEX.signalEngine.generateSignals(window.APEX.NIFTY50, mode, {}, prices);
  var exits = this._checkExits(portfolio, prices);
  var entries = this._processEntries(portfolio, signals, prices);
  return { exits: exits, entries: entries };
};

// Check all open positions for exit conditions
window.APEX.ExecutionEngine.prototype._checkExits = function(portfolio, prices) {
  var risk = window.APEX.riskManager;
  var orderMgr = window.APEX.orderManager;
  var exits = [];
  var positions = portfolio.positions;
  Object.keys(positions).forEach(function(sym) {
    var pos = positions[sym];
    var cur = prices[sym] ? prices[sym].price : pos.entryPrice;
    var check = risk.shouldExit(pos, cur);
    if (check.exit) {
      exits.push({
        symbol: sym, qty: pos.qty, entryPrice: pos.entryPrice,
        exitPrice: cur, reason: check.reason,
        pnl: window.risk ? 0 : 0 // calculated below
      });
    }
  });
  return exits;
};

// Process entry signals: find best BUY and execute if valid
window.APEX.ExecutionEngine.prototype._processEntries = function(portfolio, signals, prices) {
  var risk = window.APEX.riskManager;
  var orderMgr = window.APEX.orderManager;
  var canOpen = risk.canOpenPosition(portfolio);
  if (!canOpen.ok) return [];
  var buys = signals.filter(function(s) { return s.action === "BUY" && !portfolio.positions[s.symbol] && s.price > 0; });
  if (buys.length === 0) return [];
  var pick = buys[0];
  var sizing = risk.calcPositionSize(portfolio.cash, pick.price);
  if (sizing.cost <= 0 || sizing.cost > portfolio.cash) return [];
  return [{
    symbol: pick.symbol, qty: sizing.qty, price: pick.price,
    score: pick.total, cost: sizing.cost,
    stopLoss: sizing.stopLoss, target: sizing.target
  }];
};

// Apply entries and exits to portfolio, return updated state info
window.APEX.ExecutionEngine.prototype.applyToPortfolio = function(portfolio, entries, exits) {
  var risk = window.APEX.riskManager;
  var orderMgr = window.APEX.orderManager;
  var r2 = window.APEX.r2;
  var np = Object.assign({}, portfolio, { positions: Object.assign({}, portfolio.positions), trades: portfolio.trades.slice() });
  var pnlDelta = 0;
  var notifications = [];

  // Apply exits
  exits.forEach(function(exit) {
    var pos = np.positions[exit.symbol];
    if (!pos) return;
    var pnl = r2((exit.exitPrice - pos.entryPrice) * pos.qty);
    pnlDelta += pnl;
    np.cash = r2(np.cash + exit.exitPrice * pos.qty);
    if (pnl > 0) np.winCount += 1; else np.lossCount += 1;
    delete np.positions[exit.symbol];
    np.trades.push({
      id: orderMgr._genId(), symbol: exit.symbol, action: "SELL",
      qty: exit.qty, entryPrice: pos.entryPrice, exitPrice: exit.exitPrice,
      pnl: pnl, status: "CLOSED", mode: np.mode || "Balanced",
      time: new Date().toLocaleTimeString(), exitReason: exit.reason
    });
    notifications.push({ type: "sell", msg: exit.reason + " " + exit.symbol + " P&L:" + pnl });
  });

  // Apply entries
  entries.forEach(function(entry) {
    var validation = risk.validateTrade(np, entry.symbol, entry.qty, entry.price);
    if (!validation.ok) return;
    var sizing = risk.calcPositionSize(np.cash, entry.price);
    var cost = r2(entry.price * sizing.qty);
    if (cost <= 0 || cost > np.cash) return;
    np.cash = r2(np.cash - cost);
    np.positions[entry.symbol] = {
      qty: sizing.qty, entryPrice: entry.price,
      stopLoss: sizing.stopLoss, target: sizing.target, score: entry.score
    };
    np.tradesCount += 1;
    np.trades.push({
      id: orderMgr._genId(), symbol: entry.symbol, action: "BUY",
      qty: sizing.qty, entryPrice: entry.price, status: "OPEN",
      score: entry.score, mode: np.mode || "Balanced",
      time: new Date().toLocaleTimeString()
    });
    notifications.push({ type: "buy", msg: "BUY " + entry.symbol + " Score:" + entry.score });
  });

  // Update cumulative PnL
  np.cumulativePnl = r2(np.cumulativePnl + pnlDelta);
  np.dailyPnl = r2(np.dailyPnl + pnlDelta);

  return { portfolio: np, notifications: notifications, pnlDelta: r2(pnlDelta) };
};

window.APEX.executionEngine = new window.APEX.ExecutionEngine();
