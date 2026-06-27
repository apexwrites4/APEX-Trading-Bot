// Watchlist tab
window.APEX = window.APEX || {};
window.APEX.WatchlistTab = function (props) {
  var watchlistKey = props.watchlistKey,
    setWatchlistKey = props.setWatchlistKey;
  var prices = props.prices,
    candles = props.candles;
  var setSelectedSymbol = props.setSelectedSymbol,
    setTab = props.setTab;
  var list = watchlistKey === "Nifty 50" ? window.APEX.NIFTY50 : window.APEX.BANKNIFTY;
  return React.createElement("div", {
    style: {
      display: "grid",
      gap: 16
    }
  }, React.createElement("div", {
    style: {
      display: "flex",
      gap: 8
    }
  }, ["Nifty 50", "Bank Nifty"].map(function (wl) {
    return React.createElement("button", {
      key: wl,
      onClick: function () {
        setWatchlistKey(wl);
      },
      style: {
        padding: "7px 16px",
        borderRadius: 8,
        border: "1px solid " + (watchlistKey === wl ? window.APEX.COLORS.accent : window.APEX.COLORS.border),
        background: watchlistKey === wl ? window.APEX.COLORS.accent + "22" : "transparent",
        color: watchlistKey === wl ? window.APEX.COLORS.accent : window.APEX.COLORS.text1,
        fontSize: 12,
        fontWeight: 600,
        cursor: "pointer"
      }
    }, wl);
  })), React.createElement("div", {
    style: {
      background: window.APEX.COLORS.card,
      borderRadius: 12,
      border: "1px solid " + window.APEX.COLORS.border,
      padding: 16
    }
  }, React.createElement(window.APEX.Table, {
    headers: [{
      label: "Symbol"
    }, {
      label: "Price",
      right: true
    }, {
      label: "Change",
      right: true
    }, {
      label: "% Chg",
      right: true
    }, {
      label: "Volume",
      right: true
    }, {
      label: "Trend"
    }, {
      label: "7D Chart"
    }],
    rows: (Array.isArray(list) ? list : []).map(function (sym) {
      var p = prices[sym];
      var base = 500 + (sym.charCodeAt(0) * 17 + sym.charCodeAt(1) * 7) % 4000;
      var c = candles[sym] || window.APEX.generateCandles(base, 20);
      var up = p && p.changePct >= 0;
      return [React.createElement("span", {
        style: {
          fontWeight: 700,
          cursor: "pointer",
          color: window.APEX.COLORS.accent
        },
        onClick: function () {
          setSelectedSymbol(sym);
          setTab("Dashboard");
        }
      }, sym), React.createElement("span", {
        style: {
          fontFamily: "monospace",
          fontWeight: 600
        }
      }, "₹" + (p ? p.price : base).toFixed(2)), React.createElement("span", {
        style: {
          color: up ? window.APEX.COLORS.green : window.APEX.COLORS.red
        }
      }, p ? (up ? "+" : "") + p.change.toFixed(2) : "—"), React.createElement("span", {
        style: {
          color: up ? window.APEX.COLORS.green : window.APEX.COLORS.red,
          fontWeight: 700
        }
      }, p ? window.APEX.formatPct(p.changePct) : "—"), React.createElement("span", {
        style: {
          color: window.APEX.COLORS.text1
        }
      }, p && p.volume ? (p.volume / 100000).toFixed(1) + "L" : "—"), React.createElement(window.APEX.Badge, {
        label: up ? "▲ UP" : "▼ DOWN",
        color: up ? window.APEX.COLORS.green : window.APEX.COLORS.red
      }), React.createElement(window.APEX.Sparkline, {
        data: c.slice(-20),
        color: up ? window.APEX.COLORS.green : window.APEX.COLORS.red,
        width: 80,
        height: 32
      })];
    })
  })));
};