// Technical Indicators Module (legacy - now in engine/signal.js)
window.APEX = window.APEX || {};
window.APEX.generateCandles = function(base, count, vol) {
  return window.APEX.marketData.generateCandles(base, count, vol);
};
