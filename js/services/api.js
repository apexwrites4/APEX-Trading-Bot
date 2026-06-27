// API service layer
window.APEX = window.APEX || {};

window.APEX.apiCall = function(endpoint, options) {
  options = options || {};
  return fetch(endpoint, Object.assign({ headers: { 'Content-Type': 'application/json' } }, options))
    .then(function(r) { return r.json(); })
    .catch(function(e) { return { success: false, error: e.message }; });
};

window.APEX.api = {
  fetchData: function() { return window.APEX.apiCall('/api/data'); },
  startBot: function() { return window.APEX.apiCall('/api/start', { method: 'POST' }); },
  stopBot: function() { return window.APEX.apiCall('/api/stop', { method: 'POST' }); },
  triggerScan: function() { return window.APEX.apiCall('/api/scan', { method: 'POST' }); },
  getSettings: function() { return window.APEX.apiCall('/api/settings'); },
  saveSettings: function(s) { return window.APEX.apiCall('/api/settings', { method: 'POST', body: JSON.stringify(s) }); },
  getJournal: function() { return window.APEX.apiCall('/api/journal'); },
  addJournal: function(e) { return window.APEX.apiCall('/api/journal', { method: 'POST', body: JSON.stringify(e) }); },
  getMarketStatus: function() { return window.APEX.apiCall('/api/market-status'); },
  getWatchlists: function() { return window.APEX.apiCall('/api/watchlists'); },
  saveWatchlist: function(n, s) { return window.APEX.apiCall('/api/watchlists', { method: 'POST', body: JSON.stringify({ name: n, symbols: s }) }); },
  switchWatchlist: function(n) { return window.APEX.apiCall('/api/watchlists/switch', { method: 'POST', body: JSON.stringify({ name: n }) }); },
};
