// Settings tab
window.APEX = window.APEX || {};
window.APEX.SettingsTab = function (props) {
  var mode = props.mode,
    setMode = props.setMode;
  return React.createElement("div", {
    style: {
      display: "grid",
      gap: 16
    }
  }, React.createElement("div", {
    style: {
      background: window.APEX.COLORS.card,
      borderRadius: 12,
      border: "1px solid " + window.APEX.COLORS.border,
      padding: 20
    }
  }, React.createElement("div", {
    style: {
      fontWeight: 700,
      marginBottom: 16,
      fontSize: 14
    }
  }, "⚙️ Bot Configuration"), [{
    l: "Capital (Virtual)",
    v: "₹1,00,00,000",
    s: "Paper trading only"
  }, {
    l: "Risk Per Trade",
    v: "2%",
    s: "₹2,00,000 per trade"
  }, {
    l: "Max Trades/Day",
    v: "5",
    s: "Configurable"
  }, {
    l: "Max Open Positions",
    v: "3",
    s: "Active cap"
  }, {
    l: "Daily Drawdown Limit",
    v: "5%",
    s: "Auto-pause at 5%"
  }, {
    l: "Scan Interval",
    v: "5 min",
    s: "Market hours"
  }, {
    l: "Min R:R Ratio",
    v: "1:1.5",
    s: "Reward:Risk"
  }, {
    l: "Market Hours",
    v: "09:15 – 15:30 IST",
    s: "NSE / BSE"
  }].map(function (i) {
    return React.createElement("div", {
      key: i.l,
      style: {
        display: "flex",
        justifyContent: "space-between",
        padding: "10px 0",
        borderBottom: "1px solid " + window.APEX.COLORS.border
      }
    }, React.createElement("div", null, React.createElement("div", {
      style: {
        fontSize: 13,
        color: window.APEX.COLORS.text0
      }
    }, i.l), React.createElement("div", {
      style: {
        fontSize: 11,
        color: window.APEX.COLORS.text2
      }
    }, i.s)), React.createElement("div", {
      style: {
        fontSize: 13,
        fontWeight: 700,
        color: window.APEX.COLORS.accent,
        fontFamily: "monospace"
      }
    }, i.v));
  })), React.createElement("div", {
    style: {
      background: window.APEX.COLORS.card,
      borderRadius: 12,
      border: "1px solid " + window.APEX.COLORS.border,
      padding: 20
    }
  }, React.createElement("div", {
    style: {
      fontWeight: 700,
      marginBottom: 16,
      fontSize: 14
    }
  }, "🤖 Strategy Mode"), [{
    id: "Conservative",
    d: "Score ≥80 | Risk×0.7",
    i: "🛡️"
  }, {
    id: "Balanced",
    d: "Score ≥75 | Risk×1.0",
    i: "⚖️"
  }, {
    id: "Aggressive",
    d: "Score ≥65 | Risk×1.3",
    i: "⚡"
  }].map(function (m) {
    return React.createElement("div", {
      key: m.id,
      onClick: function () {
        setMode(m.id);
      },
      style: {
        padding: 14,
        borderRadius: 10,
        border: "1px solid " + (mode === m.id ? window.APEX.COLORS.accent : window.APEX.COLORS.border),
        background: mode === m.id ? window.APEX.COLORS.accent + "18" : window.APEX.COLORS.bg3,
        cursor: "pointer",
        marginBottom: 10
      }
    }, React.createElement("div", {
      style: {
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center"
      }
    }, React.createElement("div", null, React.createElement("span", {
      style: {
        fontSize: 16,
        marginRight: 8
      }
    }, m.i), React.createElement("span", {
      style: {
        fontWeight: 700,
        color: mode === m.id ? window.APEX.COLORS.accent : window.APEX.COLORS.text0
      }
    }, m.id)), mode === m.id && React.createElement(window.APEX.Badge, {
      label: "ACTIVE",
      color: window.APEX.COLORS.green
    })), React.createElement("div", {
      style: {
        fontSize: 11,
        color: window.APEX.COLORS.text2,
        marginTop: 6,
        paddingLeft: 26
      }
    }, m.d));
  })), React.createElement("div", {
    style: {
      background: window.APEX.COLORS.card,
      borderRadius: 12,
      border: "1px solid " + window.APEX.COLORS.border,
      padding: 20
    }
  }, React.createElement("div", {
    style: {
      fontWeight: 700,
      marginBottom: 16,
      fontSize: 14
    }
  }, "🔗 Integration"), [{
    l: "Yahoo Finance (Free)",
    s: "Active ✓",
    c: window.APEX.COLORS.green
  }, {
    l: "MCX Commodity Feed",
    s: "Simulated",
    c: window.APEX.COLORS.yellow
  }, {
    l: "NSE Real-Time Feed",
    s: "Simulated",
    c: window.APEX.COLORS.yellow
  }, {
    l: "Zerodha Kite Connect",
    s: "Not Configured",
    c: window.APEX.COLORS.text2
  }, {
    l: "Telegram Alerts",
    s: "Not Configured",
    c: window.APEX.COLORS.text2
  }].map(function (i) {
    return React.createElement("div", {
      key: i.l,
      style: {
        display: "flex",
        justifyContent: "space-between",
        padding: "8px 0",
        borderBottom: "1px solid " + window.APEX.COLORS.border
      }
    }, React.createElement("span", {
      style: {
        fontSize: 12,
        color: window.APEX.COLORS.text1
      }
    }, i.l), React.createElement(window.APEX.Badge, {
      label: i.s,
      color: i.c
    }));
  })), React.createElement("div", {
    style: {
      background: window.APEX.COLORS.redDim,
      borderRadius: 12,
      border: "1px solid " + window.APEX.COLORS.red + "44",
      padding: 16
    }
  }, React.createElement("div", {
    style: {
      fontWeight: 700,
      color: window.APEX.COLORS.red,
      marginBottom: 8
    }
  }, "⚠️ Disclaimer"), React.createElement("div", {
    style: {
      fontSize: 12,
      color: window.APEX.COLORS.text1,
      lineHeight: 1.6
    }
  }, "APEX Trading Bot v6.0 is a ", React.createElement("strong", null, "paper trading simulator"), ". All orders are virtual. Market data is for educational demonstration only. Not SEBI-registered.")));
};