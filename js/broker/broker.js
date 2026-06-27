// Broker integration (paper trading)
window.APEX = window.APEX || {};

window.APEX.PaperBroker = function(initialCash) {
  this.cash = initialCash || 10000000;
  this.positions = {};
  this.trades = [];
  this.mode = "paper";
};

window.APEX.PaperBroker.prototype.placeOrder = function(symbol, qty, action, price) {
  var orderId = "PAPER-" + Date.now().toString(36).toUpperCase();
  this.trades.push({ id: orderId, symbol: symbol, qty: qty, action: action, price: price, status: "FILLED", timestamp: new Date().toISOString() });
  if (action === "BUY") { this.cash -= price * qty; this.positions[symbol] = (this.positions[symbol] || 0) + qty; }
  else { this.cash += price * qty; this.positions[symbol] = (this.positions[symbol] || 0) - qty; }
  return { orderId: orderId, status: "FILLED" };
};

window.APEX.PaperBroker.prototype.getPositions = function() { return Object.assign({}, this.positions); };
window.APEX.PaperBroker.prototype.getBalance = function() { return { cash: this.cash }; };

window.APEX.KiteBroker = function(apiKey, apiSecret, accessToken) {
  this.apiKey = apiKey; this.apiSecret = apiSecret; this.accessToken = accessToken; this.mode = "live"; this.connected = false;
};

window.APEX.KiteBroker.prototype.connect = function() { this.connected = false; return Promise.resolve({ success: false, message: "Live trading not yet enabled" }); };
window.APEX.KiteBroker.prototype.placeOrder = function() { return Promise.resolve({ error: "Not connected" }); };
window.APEX.KiteBroker.prototype.getPositions = function() { return Promise.resolve({}); };
window.APEX.KiteBroker.prototype.getBalance = function() { return Promise.resolve({ cash: 0 }); };

window.APEX.createBroker = function(mode, config) {
  config = config || {};
  if (mode === "live") return new window.APEX.KiteBroker(config.apiKey, config.apiSecret, config.accessToken);
  return new window.APEX.PaperBroker(config.cash || 10000000);
};
