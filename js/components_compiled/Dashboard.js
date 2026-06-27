// Dashboard tab
window.APEX = window.APEX || {};
window.APEX.DashboardTab = function (props) {
  var p = props.portfolio,
    prices = props.prices,
    signals = props.signals,
    candles = props.candles;
  var equity = props.equity,
    totalPnl = props.totalPnl,
    totalPnlPct = props.totalPnlPct;
  var drawdown = props.drawdown,
    winRate = props.winRate,
    scanCountdown = props.scanCountdown;
  var isMarketOpen = props.isMarketOpen,
    mode = props.mode,
    setMode = props.setMode;
  var selectedSymbol = props.selectedSymbol,
    setSelectedSymbol = props.setSelectedSymbol;
  var openPositions = Object.keys(p.positions).map(function (k) {
    return Object.assign({
      symbol: k
    }, p.positions[k]);
  });
  return React.createElement("div", {
    style: {
      display: "grid",
      gap: 16
    }
  },
  // Stats
  React.createElement("div", {
    style: {
      display: "grid",
      gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))",
      gap: 12
    }
  }, React.createElement(window.APEX.StatCard, {
    label: "Portfolio Value",
    value: window.APEX.formatINR(equity || p.capital),
    sub: window.APEX.formatPct(totalPnlPct),
    color: totalPnl >= 0 ? window.APEX.COLORS.green : window.APEX.COLORS.red,
    icon: "💼",
    glow: totalPnl >= 0 ? window.APEX.COLORS.green : window.APEX.COLORS.red
  }), React.createElement(window.APEX.StatCard, {
    label: "Daily P&L",
    value: window.APEX.formatINR(p.dailyPnl),
    color: p.dailyPnl >= 0 ? window.APEX.COLORS.green : window.APEX.COLORS.red,
    icon: "📈"
  }), React.createElement(window.APEX.StatCard, {
    label: "Cumulative P&L",
    value: window.APEX.formatINR(p.cumulativePnl),
    color: p.cumulativePnl >= 0 ? window.APEX.COLORS.green : window.APEX.COLORS.red,
    icon: "💰"
  }), React.createElement(window.APEX.StatCard, {
    label: "Free Cash",
    value: window.APEX.formatINR(p.cash),
    color: window.APEX.COLORS.blue,
    icon: "🏦"
  }), React.createElement(window.APEX.StatCard, {
    label: "Open Positions",
    value: Object.keys(p.positions).length,
    color: window.APEX.COLORS.yellow,
    icon: "⚖️"
  }), React.createElement(window.APEX.StatCard, {
    label: "Win Rate",
    value: winRate + "%",
    sub: p.winCount + "W/" + p.lossCount + "L",
    color: winRate >= 55 ? window.APEX.COLORS.green : window.APEX.COLORS.red,
    icon: "🎯"
  }), React.createElement(window.APEX.StatCard, {
    label: "Total Trades",
    value: p.tradesCount,
    sub: "Scans: " + p.scanCount,
    icon: "🔄"
  }), React.createElement(window.APEX.StatCard, {
    label: "Max Drawdown",
    value: drawdown + "%",
    color: drawdown > 5 ? window.APEX.COLORS.red : window.APEX.COLORS.green,
    icon: "📉"
  })),
  // Main chart + sidebar
  React.createElement("div", {
    style: {
      display: "grid",
      gridTemplateColumns: "1fr 320px",
      gap: 16
    }
  }, React.createElement("div", {
    style: {
      background: window.APEX.COLORS.card,
      borderRadius: 12,
      border: "1px solid " + window.APEX.COLORS.border,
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
      fontWeight: 700,
      fontSize: 14
    }
  }, selectedSymbol), prices[selectedSymbol] && React.createElement(React.Fragment, null, React.createElement("span", {
    style: {
      fontSize: 18,
      fontWeight: 700,
      fontFamily: "monospace"
    }
  }, "₹" + prices[selectedSymbol].price.toFixed(2)), React.createElement("span", {
    style: {
      fontSize: 12,
      color: prices[selectedSymbol].changePct >= 0 ? window.APEX.COLORS.green : window.APEX.COLORS.red
    }
  }, window.APEX.formatPct(prices[selectedSymbol].changePct)))), React.createElement("select", {
    value: selectedSymbol,
    onChange: function (e) {
      setSelectedSymbol(e.target.value);
    },
    style: {
      background: window.APEX.COLORS.bg3,
      border: "1px solid " + window.APEX.COLORS.border,
      color: window.APEX.COLORS.text0,
      padding: "5px 8px",
      borderRadius: 8,
      fontSize: 12
    }
  }, window.APEX.NIFTY50.map(function (s) {
    return React.createElement("option", {
      key: s
    }, s);
  }))), candles[selectedSymbol] && React.createElement(window.APEX.CandleChart, {
    candles: candles[selectedSymbol]
  }), candles[selectedSymbol] && React.createElement(window.APEX.RSIChart, {
    candles: candles[selectedSymbol]
  })), React.createElement("div", {
    style: {
      display: "flex",
      flexDirection: "column",
      gap: 12
    }
  },
  // Market Status
  React.createElement("div", {
    style: {
      background: window.APEX.COLORS.card,
      borderRadius: 12,
      border: "1px solid " + window.APEX.COLORS.border,
      padding: 14
    }
  }, React.createElement("div", {
    style: {
      fontSize: 11,
      color: window.APEX.COLORS.text2,
      fontWeight: 600,
      textTransform: "uppercase",
      letterSpacing: "0.06em",
      marginBottom: 10
    }
  }, "Market Status"), React.createElement("div", {
    style: {
      display: "flex",
      alignItems: "center",
      gap: 8,
      marginBottom: 8
    }
  }, React.createElement("div", {
    style: {
      width: 8,
      height: 8,
      borderRadius: "50%",
      background: isMarketOpen ? window.APEX.COLORS.green : window.APEX.COLORS.red,
      boxShadow: "0 0 6px " + (isMarketOpen ? window.APEX.COLORS.green : window.APEX.COLORS.red)
    }
  }), React.createElement("span", {
    style: {
      fontWeight: 700,
      color: isMarketOpen ? window.APEX.COLORS.green : window.APEX.COLORS.red
    }
  }, isMarketOpen ? "MARKET OPEN" : "MARKET CLOSED")), React.createElement("div", {
    style: {
      marginTop: 10,
      paddingTop: 10,
      borderTop: "1px solid " + window.APEX.COLORS.border
    }
  }, React.createElement("div", {
    style: {
      fontSize: 11,
      color: window.APEX.COLORS.text2,
      marginBottom: 6
    }
  }, "Next Scan"), React.createElement("div", {
    style: {
      fontSize: 22,
      fontWeight: 700,
      color: window.APEX.COLORS.yellow,
      fontFamily: "monospace"
    }
  }, Math.floor(scanCountdown / 60).toString().padStart(2, "0") + ":" + (scanCountdown % 60).toString().padStart(2, "0")), React.createElement(window.APEX.ProgressBar, {
    value: 300 - scanCountdown,
    max: 300,
    color: window.APEX.COLORS.yellow,
    showPct: false
  }))),
  // Strategy Mode
  React.createElement("div", {
    style: {
      background: window.APEX.COLORS.card,
      borderRadius: 12,
      border: "1px solid " + window.APEX.COLORS.border,
      padding: 14
    }
  }, React.createElement("div", {
    style: {
      fontSize: 11,
      color: window.APEX.COLORS.text2,
      fontWeight: 600,
      textTransform: "uppercase",
      letterSpacing: "0.06em",
      marginBottom: 10
    }
  }, "Strategy Mode"), ["Conservative", "Balanced", "Aggressive"].map(function (m) {
    return React.createElement("button", {
      key: m,
      onClick: function () {
        setMode(m);
      },
      style: {
        display: "block",
        width: "100%",
        padding: "8px 12px",
        marginBottom: 6,
        borderRadius: 8,
        border: "1px solid " + (mode === m ? window.APEX.COLORS.accent : window.APEX.COLORS.border),
        background: mode === m ? window.APEX.COLORS.accent + "22" : "transparent",
        color: mode === m ? window.APEX.COLORS.accent : window.APEX.COLORS.text1,
        fontSize: 12,
        fontWeight: 600,
        cursor: "pointer",
        textAlign: "left"
      }
    }, (m === "Conservative" ? "🛡️" : m === "Balanced" ? "⚖️" : "⚡") + " " + m + " ", React.createElement("span", {
      style: {
        float: "right",
        fontSize: 10,
        color: window.APEX.COLORS.text2
      }
    }, m === "Conservative" ? "≥80" : m === "Balanced" ? "≥70" : "≥60"));
  })),
  // Open Positions
  React.createElement("div", {
    style: {
      background: window.APEX.COLORS.card,
      borderRadius: 12,
      border: "1px solid " + window.APEX.COLORS.border,
      padding: 14,
      flex: 1
    }
  }, React.createElement("div", {
    style: {
      fontSize: 11,
      color: window.APEX.COLORS.text2,
      fontWeight: 600,
      textTransform: "uppercase",
      letterSpacing: "0.06em",
      marginBottom: 10
    }
  }, "Open Positions (" + Object.keys(p.positions).length + ")"), openPositions.length === 0 ? React.createElement("div", {
    style: {
      color: window.APEX.COLORS.text2,
      fontSize: 12,
      textAlign: "center",
      padding: 16
    }
  }, "No open positions") : openPositions.map(function (pos) {
    var cur = prices[pos.symbol] ? prices[pos.symbol].price : pos.entryPrice;
    var pnl = window.APEX.r2((cur - pos.entryPrice) * pos.qty);
    var pp = window.APEX.r2((cur - pos.entryPrice) / pos.entryPrice * 100);
    return React.createElement("div", {
      key: pos.symbol,
      style: {
        marginBottom: 10,
        padding: 10,
        background: window.APEX.COLORS.bg3,
        borderRadius: 8,
        border: "1px solid " + window.APEX.COLORS.border
      }
    }, React.createElement("div", {
      style: {
        display: "flex",
        justifyContent: "space-between"
      }
    }, React.createElement("span", {
      style: {
        fontWeight: 700,
        fontSize: 13
      }
    }, pos.symbol), React.createElement("span", {
      style: {
        color: pnl >= 0 ? window.APEX.COLORS.green : window.APEX.COLORS.red,
        fontWeight: 700,
        fontSize: 12
      }
    }, window.APEX.formatINR(pnl))), React.createElement("div", {
      style: {
        fontSize: 11,
        color: window.APEX.COLORS.text2,
        display: "flex",
        justifyContent: "space-between",
        marginTop: 4
      }
    }, React.createElement("span", null, pos.qty + " × ₹" + pos.entryPrice.toFixed(2)), React.createElement("span", {
      style: {
        color: pnl >= 0 ? window.APEX.COLORS.green : window.APEX.COLORS.red
      }
    }, window.APEX.formatPct(pp))), React.createElement(window.APEX.ProgressBar, {
      value: (cur - pos.stopLoss) / (pos.target - pos.stopLoss) * 100,
      max: 100,
      color: pnl >= 0 ? window.APEX.COLORS.green : window.APEX.COLORS.red,
      showPct: false
    }));
  })))),
  // Equity Curve
  React.createElement("div", {
    style: {
      background: window.APEX.COLORS.card,
      borderRadius: 12,
      border: "1px solid " + window.APEX.COLORS.border,
      padding: 16
    }
  }, React.createElement("div", {
    style: {
      fontSize: 12,
      fontWeight: 700,
      marginBottom: 12,
      color: window.APEX.COLORS.text1,
      textTransform: "uppercase",
      letterSpacing: "0.06em"
    }
  }, "Equity Curve"), React.createElement(window.APEX.EquityCurveChart, {
    data: p.equityCurve
  })),
  // Top Opportunities
  React.createElement("div", {
    style: {
      background: window.APEX.COLORS.card,
      borderRadius: 12,
      border: "1px solid " + window.APEX.COLORS.border,
      padding: 16
    }
  }, React.createElement("div", {
    style: {
      fontSize: 12,
      fontWeight: 700,
      marginBottom: 12,
      color: window.APEX.COLORS.text1,
      textTransform: "uppercase",
      letterSpacing: "0.06em"
    }
  }, "Top Opportunities"), React.createElement(window.APEX.Table, {
    headers: [{
      label: "Symbol"
    }, {
      label: "Signal"
    }, {
      label: "Price",
      right: true
    }, {
      label: "Score",
      right: true
    }, {
      label: "RSI",
      right: true
    }, {
      label: "Action"
    }],
    rows: (Array.isArray(signals) ? signals : []).slice(0, 8).map(function (s) {
      return [React.createElement("span", {
        style: {
          fontWeight: 700
        }
      }, s.symbol), React.createElement(window.APEX.ActionBadge, {
        action: s.action
      }), React.createElement("span", {
        style: {
          fontFamily: "monospace"
        }
      }, "₹" + ((prices[s.symbol] ? prices[s.symbol].price : s.price) || 0).toFixed(2)), React.createElement("div", {
        style: {
          display: "flex",
          alignItems: "center",
          gap: 6
        }
      }, React.createElement(window.APEX.ProgressBar, {
        value: s.total,
        max: 100,
        color: s.total >= 75 ? window.APEX.COLORS.green : s.total >= 60 ? window.APEX.COLORS.yellow : window.APEX.COLORS.red,
        showPct: false
      }), React.createElement("span", {
        style: {
          color: s.total >= 75 ? window.APEX.COLORS.green : s.total >= 60 ? window.APEX.COLORS.yellow : window.APEX.COLORS.red,
          fontWeight: 700,
          minWidth: 26
        }
      }, s.total)), React.createElement("span", {
        style: {
          color: s.rsi > 70 ? window.APEX.COLORS.red : s.rsi < 30 ? window.APEX.COLORS.green : window.APEX.COLORS.text0
        }
      }, s.rsi)];
    }),
    emptyMsg: "Running first scan…"
  })));
};