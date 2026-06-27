// Utility functions shared across all modules
window.APEX = window.APEX || {};

window.APEX.r2 = function(n) { return Math.round(n * 100) / 100; };

window.APEX.formatINR = function(n, decimals) {
  decimals = decimals || 0;
  if (n === null || n === undefined) return "—";
  var abs = Math.abs(n), sign = n < 0 ? "-" : "", r2 = window.APEX.r2;
  if (abs >= 1e7) return sign + "₹" + r2(abs / 1e7) + "Cr";
  if (abs >= 1e5) return sign + "₹" + r2(abs / 1e5) + "L";
  if (abs >= 1e3) return sign + "₹" + (abs / 1e3).toFixed(1) + "K";
  return sign + "₹" + abs.toFixed(decimals);
};

window.APEX.formatPct = function(n) {
  if (n === null || n === undefined) return "—";
  return (n >= 0 ? "+" : "") + n.toFixed(2) + "%";
};

window.APEX.genPrice = function(base, seed, vol) {
  vol = vol || 0.02;
  var x = Math.sin(seed * 9301 + 49297) * 233280;
  var rand = (x - Math.floor(x)) * 2 - 1;
  return Math.max(base * 0.5, base * (1 + rand * vol));
};
