// Order Manager - Creates, validates, tracks orders
window.APEX = window.APEX || {};

window.APEX.OrderManager = function() {
  this._orderCounter = 0;
  this.r2 = function(n) { return Math.round(n * 100) / 100; };
};

window.APEX.OrderManager.prototype._genId = function() {
  this._orderCounter++;
  return "ORD-" + Date.now().toString(36).toUpperCase() + "-" + this._orderCounter;
};

// Create a paper order (simulated execution)
window.APEX.OrderManager.prototype.createOrder = function(symbol, action, qty, price) {
  return {
    id: this._genId(),
    symbol: symbol,
    action: action,
    qty: qty,
    price: this.r2(price),
    status: "FILLED",
    timestamp: new Date().toISOString(),
    value: this.r2(qty * price)
  };
};

// Execute an order: create, validate, return result
window.APEX.OrderManager.prototype.execute = function(symbol, action, qty, price, portfolio) {
  var risk = window.APEX.riskManager;
  if (action === "BUY") {
    var validation = risk.validateTrade(portfolio, symbol, qty, price);
    if (!validation.ok) return { ok: false, reason: validation.reason };
  }
  var order = this.createOrder(symbol, action, qty, price);
  return { ok: true, order: order };
};

// Generate exit order for a position
window.APEX.OrderManager.prototype.createExitOrder = function(pos, currentPrice, reason) {
  return {
    id: this._genId(),
    symbol: pos.symbol,
    action: "SELL",
    qty: pos.qty,
    price: this.r2(currentPrice),
    status: "FILLED",
    timestamp: new Date().toISOString(),
    reason: reason,
    pnl: this.r2((currentPrice - pos.entryPrice) * pos.qty),
    pnlPct: this.r2(((currentPrice - pos.entryPrice) / pos.entryPrice) * 100)
  };
};

window.APEX.orderManager = new window.APEX.OrderManager();
