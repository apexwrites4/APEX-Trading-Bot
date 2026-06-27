// Signal Engine - Technical analysis and scoring
window.APEX = window.APEX || {};

window.APEX.SignalEngine = function() {
  this.r2 = window.APEX.r2;
};

window.APEX.SignalEngine.prototype.calcEMA = function(data, period) {
  if (data.length < period) return data.map(function() { return null; });
  var k = 2 / (period + 1), r2 = this.r2;
  var result = Array(period - 1).fill(null);
  var ema = data.slice(0, period).reduce(function(a, b) { return a + b; }, 0) / period;
  result.push(ema);
  for (var i = period; i < data.length; i++) { ema = data[i] * k + ema * (1 - k); result.push(r2(ema)); }
  return result;
};

window.APEX.SignalEngine.prototype.calcRSI = function(closes, period) {
  period = period || 14;
  var r2 = this.r2;
  if (closes.length < period + 1) return closes.map(function() { return null; });
  var deltas = closes.slice(1).map(function(c, i) { return c - closes[i]; });
  var aG = deltas.slice(0, period).filter(function(d) { return d > 0; }).reduce(function(a, b) { return a + b; }, 0) / period;
  var aL = Math.abs(deltas.slice(0, period).filter(function(d) { return d < 0; }).reduce(function(a, b) { return a + b; }, 0)) / period;
  var r = Array(period).fill(null);
  var rs = aL === 0 ? 100 : aG / aL;
  r.push(r2(100 - 100 / (1 + rs)));
  for (var i = period; i < deltas.length; i++) {
    var g = deltas[i] > 0 ? deltas[i] : 0, l = deltas[i] < 0 ? -deltas[i] : 0;
    aG = (aG * (period - 1) + g) / period; aL = (aL * (period - 1) + l) / period;
    r.push(r2(100 - 100 / (1 + (aL === 0 ? 100 : aG / aL))));
  }
  return r;
};

window.APEX.SignalEngine.prototype.calcMACD = function(closes, fast, slow, signal) {
  fast = fast || 12; slow = slow || 26; signal = signal || 9;
  var eF = this.calcEMA(closes, fast), eS = this.calcEMA(closes, slow), r2 = this.r2;
  var ml = eF.map(function(f, i) { return f !== null && eS[i] !== null ? r2(f - eS[i]) : null; });
  var vm = ml.filter(function(x) { return x !== null; });
  var sr = this.calcEMA(vm, signal);
  var pad = ml.length - vm.length;
  var sf = Array(pad).fill(null).concat(sr);
  var hist = ml.map(function(m, i) { return m !== null && sf[i] !== null ? r2(m - sf[i]) : null; });
  return { macdLine: ml, signalLine: sf, histogram: hist };
};

window.APEX.SignalEngine.prototype.calcATR = function(candles, period) {
  period = period || 14;
  var r2 = this.r2;
  if (candles.length < 2) return candles.map(function() { return 0; });
  var trs = candles.slice(1).map(function(c, i) { return Math.max(c.h - c.l, Math.abs(c.h - candles[i].c), Math.abs(c.l - candles[i].c)); });
  if (trs.length < period) return candles.map(function() { return 0; });
  var result = [0];
  var atr = trs.slice(0, period).reduce(function(a, b) { return a + b; }, 0) / period;
  result.push.apply(result, Array(period - 1).fill(0));
  result.push(r2(atr));
  for (var i = period; i < trs.length; i++) { atr = (atr * (period - 1) + trs[i]) / period; result.push(r2(atr)); }
  return result;
};

window.APEX.SignalEngine.prototype.calcBB = function(closes, period, sd) {
  period = period || 20; sd = sd || 2; var r2 = this.r2;
  var sma = closes.map(function(_, i) {
    if (i < period - 1) return null;
    return closes.slice(i - period + 1, i + 1).reduce(function(a, b) { return a + b; }, 0) / period;
  });
  var variance = function(sl, m) { return sl.reduce(function(a, b) { return a + (b - m) * (b - m); }, 0) / period; };
  var upper = sma.map(function(m, i) { if (m === null) return null; return r2(m + sd * Math.sqrt(variance(closes.slice(i - period + 1, i + 1), m))); });
  var lower = sma.map(function(m, i) { if (m === null) return null; return r2(m - sd * Math.sqrt(variance(closes.slice(i - period + 1, i + 1), m))); });
  return { upper: upper, middle: sma, lower: lower };
};

// Score a single candle set. Returns weighted score 0-100 + breakdown
window.APEX.SignalEngine.prototype.scoreCandles = function(candles, mode) {
  mode = mode || "Balanced";
  var r2 = this.r2;
  if (!candles || candles.length < 35) return { action: "HOLD", total: 0, scores: {} };
  var closes = candles.map(function(c) { return c.c; });
  var rsiArr = this.calcRSI(closes);
  var macdResult = this.calcMACD(closes);
  var ema12 = this.calcEMA(closes, 12), ema26 = this.calcEMA(closes, 26);
  var atr = this.calcATR(candles);
  var vols = candles.map(function(c) { return c.v; });
  var volAvg = vols.slice(-20).reduce(function(a, b) { return a + b; }, 0) / 20;
  var volRatio = vols[vols.length - 1] / (volAvg || 1);
  var rsi = rsiArr[rsiArr.length - 1] != null ? rsiArr[rsiArr.length - 1] : 50;
  var macdVal = macdResult.macdLine[macdResult.macdLine.length - 1] != null ? macdResult.macdLine[macdResult.macdLine.length - 1] : 0;
  var sig = macdResult.signalLine[macdResult.signalLine.length - 1] != null ? macdResult.signalLine[macdResult.signalLine.length - 1] : 0;
  var hist = macdResult.histogram[macdResult.histogram.length - 1] != null ? macdResult.histogram[macdResult.histogram.length - 1] : 0;
  var e12 = ema12[ema12.length - 1] != null ? ema12[ema12.length - 1] : closes[closes.length - 1];
  var e26 = ema26[ema26.length - 1] != null ? ema26[ema26.length - 1] : closes[closes.length - 1];
  var atrV = atr[atr.length - 1] != null ? atr[atr.length - 1] : 0;
  var price = closes[closes.length - 1];

  // Trend (0-25): EMA alignment
  var trend = 0;
  if (price > e12 && e12 > e26) trend = 25;
  else if (price > e12) trend = 16;
  else if (price > e26) trend = 10;
  else trend = 3;

  // MACD (0-20): MACD vs signal + histogram direction
  var macdScore = 0;
  if (hist > 0 && macdVal > sig) macdScore = 20;
  else if (macdVal > sig) macdScore = 14;
  else if (hist > 0) macdScore = 8;
  else macdScore = 3;

  // RSI (0-20): Optimal zone
  var rsiScore = 0;
  if (rsi >= 45 && rsi <= 60) rsiScore = 20;
  else if (rsi > 60 && rsi <= 70) rsiScore = 14;
  else if (rsi >= 35 && rsi < 45) rsiScore = 12;
  else if (rsi > 70) rsiScore = 5;
  else rsiScore = 6;

  // Volume (0-15): vs average
  var volScore = 0;
  if (volRatio >= 2) volScore = 15;
  else if (volRatio >= 1.5) volScore = 12;
  else if (volRatio >= 1.2) volScore = 9;
  else if (volRatio >= 0.8) volScore = 6;
  else volScore = 3;

  // ATR (0-10): Optimal volatility zone
  var atrScore = 0;
  var atrPct = price > 0 ? (atrV / price) * 100 : 0;
  if (atrPct >= 1.5 && atrPct <= 3.5) atrScore = 10;
  else if (atrPct >= 0.8) atrScore = 7;
  else atrScore = 4;

  // Momentum (0-10): Recent return
  var momScore = 0;
  var rr = (closes[closes.length - 1] - closes[closes.length - 6]) / closes[closes.length - 6] * 100;
  if (rr > 1.5) momScore = 10;
  else if (rr > 0.5) momScore = 7;
  else if (rr > 0) momScore = 4;
  else momScore = 1;

  var total = trend + macdScore + rsiScore + volScore + atrScore + momScore;
  var thresholds = { Conservative: 80, Balanced: 70, Aggressive: 60 };
  var threshold = thresholds[mode] || 70;
  return {
    action: total >= threshold ? "BUY" : total >= threshold - 12 ? "WATCH" : "HOLD",
    total: total, threshold: threshold,
    rsi: rsi, macd: r2(macdVal), atr: r2(atrV), volRatio: r2(volRatio),
    scores: { trend: trend, macdScore: macdScore, rsiScore: rsiScore, volScore: volScore, atrScore: atrScore, momScore: momScore }
  };
};

// Generate signals for all symbols
window.APEX.SignalEngine.prototype.generateSignals = function(symbols, mode, candles, prices) {
  var self = this, md = window.APEX.marketData;
  return symbols.map(function(sym) {
    var c = candles[sym] || md.generateCandles(500 + (sym.charCodeAt(0) * 17 + sym.charCodeAt(1) * 7) % 4000, 80);
    var sig = self.scoreCandles(c, mode);
    var realPrice = prices[sym] ? prices[sym].price : c[c.length - 1].c;
    return Object.assign({ symbol: sym, price: realPrice, time: new Date().toLocaleTimeString() }, sig);
  }).sort(function(a, b) { return b.total - a.total; });
};

window.APEX.signalEngine = new window.APEX.SignalEngine();

// v6 compatibility aliases — used by Charts.js and other components
window.APEX.calcBB = function(closes, period, sd) {
  return window.APEX.signalEngine.calcBB(closes, period, sd);
};
window.APEX.calcRSI = function(closes, period) {
  return window.APEX.signalEngine.calcRSI(closes, period);
};
window.APEX.calcEMA = function(data, period) {
  return window.APEX.signalEngine.calcEMA(data, period);
};
window.APEX.calcMACD = function(closes) {
  return window.APEX.signalEngine.calcMACD(closes);
};
