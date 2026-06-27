// Market Data Engine - Handles price data and simulation
window.APEX = window.APEX || {};

window.APEX.MarketDataEngine = function() {
  this.r2 = function(n) { return Math.round(n * 100) / 100; };
};

window.APEX.MarketDataEngine.prototype.generateCandles = function(base, count, vol) {
  count = count || 80; vol = vol || 0.015;
  var c = [], p = base, r2 = this.r2;
  for (var i = 0; i < count; i++) {
    var s = i * 137 + base;
    var ch = (Math.sin(s) * 0.7 + Math.cos(s * 1.3) * 0.3) * vol * p;
    var o = p;
    p = Math.max(p * 0.8, p + ch);
    var h = Math.max(o, p) * (1 + Math.abs(Math.sin(s * 7)) * 0.003);
    var l = Math.min(o, p) * (1 - Math.abs(Math.cos(s * 5)) * 0.003);
    c.push({ t: i, o: r2(o), h: r2(h), l: r2(l), c: r2(p), v: Math.floor(500000 + Math.abs(Math.sin(s * 3)) * 2000000) });
  }
  return c;
};

window.APEX.MarketDataEngine.prototype.initCandles = function(symbols) {
  var ic = {};
  var self = this;
  symbols.forEach(function(sym) {
    var base = 500 + (sym.charCodeAt(0) * 17 + sym.charCodeAt(1) * 7) % 4000;
    ic[sym] = self.generateCandles(base, 80);
  });
  return ic;
};

window.APEX.MarketDataEngine.prototype.tick = function(prices, symbols) {
  var next = Object.assign({}, prices), r2 = this.r2;
  symbols.forEach(function(sym) {
    var base = 500 + (sym.charCodeAt(0) * 17 + sym.charCodeAt(1) * 7) % 4000;
    var prev = prices[sym];
    var pp = prev ? prev.price : base;
    var noise = (Math.random() - 0.495) * 0.003;
    var price = r2(Math.max(pp * 0.9, pp * (1 + noise)));
    var pc = prev ? prev.prevClose : base;
    next[sym] = {
      price: price, prevClose: pc,
      change: r2(price - pc),
      changePct: r2(((price - pc) / pc) * 100),
      volume: Math.floor(100000 + Math.random() * 2000000),
      high: prev ? Math.max(prev.high, price) : price,
      low: prev ? Math.min(prev.low, price) : price
    };
  });
  return next;
};

window.APEX.MarketDataEngine.prototype.tickCommodities = function(prev) {
  var next = Object.assign({}, prev), r2 = this.r2;
  Object.keys(next).forEach(function(sym) {
    var c = next[sym];
    var np = r2(Math.max(c.basePrice * 0.5, c.price * (1 + (Math.random() - 0.498) * 0.002)));
    next[sym] = Object.assign({}, c, { price: np, change: r2(np - c.basePrice), changePct: r2(((np - c.basePrice) / c.basePrice) * 100) });
  });
  return next;
};

window.APEX.MarketDataEngine.prototype.tickGlobal = function(prev) {
  var r2 = this.r2;
  return prev.map(function(g) { return Object.assign({}, g, { price: r2(g.price * (1 + (Math.random() - 0.499) * 0.003)) }); });
};

window.APEX.MarketDataEngine.prototype.initCommodityPrices = function(commodities) {
  var cp = [], r2 = this.r2, genPrice = window.APEX.genPrice;
  [].concat(commodities.metals, commodities.energy, commodities.agri).forEach(function(c) {
    var seed = c.symbol.length * 37;
    cp[c.symbol] = Object.assign({}, c, {
      price: r2(genPrice(c.basePrice, seed, 0.002)),
      change: r2((Math.sin(seed) * 0.015) * c.basePrice),
      changePct: r2(Math.sin(seed) * 1.5),
      high: r2(c.basePrice * 1.008), low: r2(c.basePrice * 0.992),
      openInt: Math.floor(50000 + seed * 1000)
    });
  });
  return cp;
};

window.APEX.marketData = new window.APEX.MarketDataEngine();
