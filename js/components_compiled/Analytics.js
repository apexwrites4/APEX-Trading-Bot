// Analytics tab
window.APEX = window.APEX || {};
window.APEX.AnalyticsTab = function (props) {
  var portfolio = props.portfolio,
    equity = props.equity,
    totalPnl = props.totalPnl,
    totalPnlPct = props.totalPnlPct;
  var drawdown = props.drawdown,
    signals = props.signals;
  return React.createElement("div", {
    style: {
      display: "grid",
      gap: 16
    }
  }, React.createElement("div", {
    style: {
      display: "grid",
      gridTemplateColumns: "repeat(auto-fit, minmax(140px,1fr))",
      gap: 10
    }
  }, React.createElement(window.APEX.StatCard, {
    label: "Capital",
    value: window.APEX.formatINR(portfolio.capital),
    icon: "💼"
  }), React.createElement(window.APEX.StatCard, {
    label: "Peak Equity",
    value: window.APEX.formatINR(portfolio.peakEquity),
    color: window.APEX.COLORS.green,
    icon: "🏆"
  }), React.createElement(window.APEX.StatCard, {
    label: "Max Drawdown",
    value: drawdown + "%",
    color: drawdown > 5 ? window.APEX.COLORS.red : window.APEX.COLORS.green,
    icon: "📉"
  }), React.createElement(window.APEX.StatCard, {
    label: "Total Return",
    value: window.APEX.formatPct(totalPnlPct),
    color: totalPnl >= 0 ? window.APEX.COLORS.green : window.APEX.COLORS.red,
    icon: "💹"
  })), React.createElement("div", {
    style: {
      background: window.APEX.COLORS.card,
      borderRadius: 12,
      border: "1px solid " + window.APEX.COLORS.border,
      padding: 16
    }
  }, React.createElement("div", {
    style: {
      fontWeight: 700,
      marginBottom: 12,
      color: window.APEX.COLORS.text1,
      fontSize: 12
    }
  }, "Equity Curve"), React.createElement(window.APEX.EquityCurveChart, {
    data: portfolio.equityCurve,
    height: 200
  })), React.createElement("div", {
    style: {
      background: window.APEX.COLORS.card,
      borderRadius: 12,
      border: "1px solid " + window.APEX.COLORS.border,
      padding: 16
    }
  }, React.createElement("div", {
    style: {
      fontWeight: 700,
      marginBottom: 12,
      color: window.APEX.COLORS.text1,
      fontSize: 12
    }
  }, "Signal Score Distribution"), React.createElement("div", {
    style: {
      display: "grid",
      gridTemplateColumns: "repeat(5,1fr)",
      gap: 8
    }
  }, [{
    l: "90-100",
    c: window.APEX.COLORS.green,
    n: signals.filter(function (s) {
      return s.total >= 90;
    }).length
  }, {
    l: "75-89",
    c: window.APEX.COLORS.green + "88",
    n: signals.filter(function (s) {
      return s.total >= 75 && s.total < 90;
    }).length
  }, {
    l: "60-74",
    c: window.APEX.COLORS.yellow,
    n: signals.filter(function (s) {
      return s.total >= 60 && s.total < 75;
    }).length
  }, {
    l: "45-59",
    c: window.APEX.COLORS.red + "88",
    n: signals.filter(function (s) {
      return s.total >= 45 && s.total < 60;
    }).length
  }, {
    l: "0-44",
    c: window.APEX.COLORS.red,
    n: signals.filter(function (s) {
      return s.total < 45;
    }).length
  }].map(function (b) {
    return React.createElement("div", {
      key: b.l,
      style: {
        textAlign: "center",
        background: window.APEX.COLORS.bg3,
        borderRadius: 8,
        padding: 12
      }
    }, React.createElement("div", {
      style: {
        fontSize: 22,
        fontWeight: 800,
        color: b.c
      }
    }, b.n), React.createElement("div", {
      style: {
        fontSize: 10,
        color: window.APEX.COLORS.text2,
        marginTop: 4
      }
    }, b.l));
  }))), React.createElement("div", {
    style: {
      background: window.APEX.COLORS.card,
      borderRadius: 12,
      border: "1px solid " + window.APEX.COLORS.border,
      padding: 16
    }
  }, React.createElement("div", {
    style: {
      fontWeight: 700,
      marginBottom: 12,
      color: window.APEX.COLORS.text1,
      fontSize: 12
    }
  }, "Risk Controls"), [{
    l: "Daily Drawdown",
    v: Math.abs(portfolio.dailyPnl) / portfolio.capital * 100,
    lim: 5,
    u: "%"
  }, {
    l: "Open Positions",
    v: Object.keys(portfolio.positions).length,
    lim: 3,
    u: ""
  }, {
    l: "Trades Today",
    v: portfolio.tradesCount,
    lim: 5,
    u: ""
  }].map(function (m) {
    return React.createElement("div", {
      key: m.l,
      style: {
        marginBottom: 12
      }
    }, React.createElement("div", {
      style: {
        display: "flex",
        justifyContent: "space-between",
        marginBottom: 4
      }
    }, React.createElement("span", {
      style: {
        fontSize: 12,
        color: window.APEX.COLORS.text1
      }
    }, m.l), React.createElement("span", {
      style: {
        fontSize: 12,
        color: m.lim > 0 && m.v / m.lim > 0.8 ? window.APEX.COLORS.red : window.APEX.COLORS.green
      }
    }, m.v.toFixed(1) + m.u + " / " + m.lim + m.u)), React.createElement(window.APEX.ProgressBar, {
      value: m.v,
      max: m.lim || 1,
      color: m.lim > 0 && m.v / m.lim > 0.8 ? window.APEX.COLORS.red : window.APEX.COLORS.green,
      showPct: false
    }));
  })));
};