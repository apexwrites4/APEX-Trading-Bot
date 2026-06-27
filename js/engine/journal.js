// Trade Journal - Records all trade events and observations
window.APEX = window.APEX || {};

window.APEX.TradeJournal = function() {
  this.r2 = function(n) { return Math.round(n * 100) / 100; };
};

// Add a journal entry
window.APEX.TradeJournal.prototype.addEntry = function(entries, tradeId, event, details, emotion, lesson) {
  var entry = {
    id: "JRN-" + Date.now().toString(36).toUpperCase(),
    tradeId: tradeId || null,
    timestamp: new Date().toISOString(),
    event: event || "NOTE",
    details: details || "",
    emotion: emotion || "",
    lesson: lesson || ""
  };
  return [entry].concat(entries).slice(0, 100); // Keep last 100
};

// Get entries for a specific trade
window.APEX.TradeJournal.prototype.getForTrade = function(entries, tradeId) {
  return entries.filter(function(e) { return e.tradeId === tradeId; });
};

// Get entries by event type
window.APEX.TradeJournal.prototype.getByType = function(entries, eventType) {
  return entries.filter(function(e) { return e.event === eventType; });
};

// Get summary stats
window.APEX.TradeJournal.prototype.getSummary = function(entries) {
  var types = {};
  entries.forEach(function(e) {
    types[e.event] = (types[e.event] || 0) + 1;
  });
  return { total: entries.length, byType: types };
};

window.APEX.tradeJournal = new window.APEX.TradeJournal();
