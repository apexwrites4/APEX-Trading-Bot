// Formatting utilities
window.APEX = window.APEX || {};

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
