// Signals tab
window.APEX = window.APEX || {};
window.APEX.SignalsTab = function (props) {
  var signals = props.signals,
    prices = props.prices,
    mode = props.mode;
  return React.createElement("div", {
    style: {
      display: "grid",
      gap: 16
    }
  }, React.createElement("div", {
    style: {
      display: "grid",
      gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
      gap: 12
    }
  }, React.createElement(window.APEX.StatCard, {
    label: "BUY Signals",
    value: signals.filter(function (s) {
      return s.action === "BUY";
    }).length,
    color: window.APEX.COLORS.green,
    icon: "▲"
  }), React.createElement(window.APEX.StatCard, {
    label: "Top Score",
    value: signals.length ? signals[0].total : 0,
    color: window.APEX.COLORS.yellow,
    icon: "★"
  }), React.createElement(window.APEX.StatCard, {
    label: "HOLD",
    value: signals.filter(function (s) {
      return s.action === "HOLD";
    }).length,
    color: window.APEX.COLORS.text1,
    icon: "—"
  }), React.createElement(window.APEX.StatCard, {
    label: "Avg Score",
    value: signals.length ? Math.round(signals.reduce(function (a, s) {
      return a + s.total;
    }, 0) / signals.length) : 0,
    color: window.APEX.COLORS.blue,
    icon: "📊"
  })), (Array.isArray(signals) ? signals : []).slice(0, 5).map(function (s) {
    return React.createElement("div", {
      key: s.symbol,
      style: {
        background: window.APEX.COLORS.card,
        borderRadius: 12,
        border: "1px solid " + (s.action === "BUY" ? window.APEX.COLORS.green + "44" : window.APEX.COLORS.border),
        padding: 16
      }
    }, React.createElement("div", {
      style: {
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        marginBottom: 12
      }
    }, React.createElement("div", {
      style: {
        display: "flex",
        gap: 10,
        alignItems: "center"
      }
    }, React.createElement("span", {
      style: {
        fontWeight: 800,
        fontSize: 16
      }
    }, s.symbol), React.createElement(window.APEX.ActionBadge, {
      action: s.action
    }), React.createElement("span", {
      style: {
        fontFamily: "monospace",
        color: window.APEX.COLORS.text1
      }
    }, "₹" + ((prices[s.symbol] ? prices[s.symbol].price : s.price) || 0).toFixed(2))), React.createElement(window.APEX.ScoreGauge, {
      score: s.total
    })), React.createElement("div", {
      style: {
        display: "grid",
        gridTemplateColumns: "repeat(3,1fr)",
        gap: 8,
        marginBottom: 12
      }
    }, [{
      l: "RSI",
      v: s.rsi
    }, {
      l: "MACD",
      v: s.macd ? s.macd.toFixed(3) : null
    }, {
      l: "ATR",
      v: s.atr ? s.atr.toFixed(2) : null
    }, {
      l: "Vol Ratio",
      v: s.volRatio ? s.volRatio.toFixed(2) + "x" : null
    }, {
      l: "Threshold",
      v: s.threshold
    }, {
      l: "Mode",
      v: mode
    }].map(function (i) {
      return React.createElement("div", {
        key: i.l,
        style: {
          background: window.APEX.COLORS.bg3,
          borderRadius: 8,
          padding: "8px 10px"
        }
      }, React.createElement("div", {
        style: {
          fontSize: 10,
          color: window.APEX.COLORS.text2,
          fontWeight: 600
        }
      }, i.l), React.createElement("div", {
        style: {
          fontSize: 14,
          fontWeight: 700,
          color: window.APEX.COLORS.text0
        }
      }, i.v));
    })), s.scores && React.createElement("div", null, React.createElement("div", {
      style: {
        fontSize: 10,
        color: window.APEX.COLORS.text2,
        fontWeight: 600,
        marginBottom: 6
      }
    }, "SCORE BREAKDOWN"), [{
      l: "Trend (25)",
      v: s.scores.trend,
      m: 25
    }, {
      l: "MACD (20)",
      v: s.scores.macdScore,
      m: 20
    }, {
      l: "RSI (20)",
      v: s.scores.rsiScore,
      m: 20
    }, {
      l: "Volume (15)",
      v: s.scores.volScore,
      m: 15
    }, {
      l: "ATR (10)",
      v: s.scores.atrScore,
      m: 10
    }, {
      l: "Momentum (10)",
      v: s.scores.momScore,
      m: 10
    }].map(function (sc) {
      return React.createElement(window.APEX.ProgressBar, {
        key: sc.l,
        value: sc.v,
        max: sc.m,
        label: sc.l + ": " + sc.v + "/" + sc.m,
        color: sc.v >= sc.m * 0.8 ? window.APEX.COLORS.green : sc.v >= sc.m * 0.5 ? window.APEX.COLORS.yellow : window.APEX.COLORS.red
      });
    })));
  }));
};