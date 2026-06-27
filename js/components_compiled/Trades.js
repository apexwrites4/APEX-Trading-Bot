// Trades tab
window.APEX = window.APEX || {};
window.APEX.TradesTab = function (props) {
  var portfolio = props.portfolio,
    prices = props.prices,
    winRate = props.winRate;
  var r2 = window.APEX.r2;
  var openPositions = Object.keys(portfolio.positions).map(function (k) {
    return Object.assign({
      symbol: k
    }, portfolio.positions[k]);
  });
  var closedTrades = portfolio.trades.filter(function (t) {
    return t.status === "CLOSED";
  }).slice(-20).reverse();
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
    label: "Total Trades",
    value: portfolio.tradesCount,
    icon: "📋"
  }), React.createElement(window.APEX.StatCard, {
    label: "Winning",
    value: portfolio.winCount,
    color: window.APEX.COLORS.green,
    icon: "✅"
  }), React.createElement(window.APEX.StatCard, {
    label: "Losing",
    value: portfolio.lossCount,
    color: window.APEX.COLORS.red,
    icon: "❌"
  }), React.createElement(window.APEX.StatCard, {
    label: "Win Rate",
    value: winRate + "%",
    color: winRate >= 55 ? window.APEX.COLORS.green : window.APEX.COLORS.red,
    icon: "🎯"
  }), React.createElement(window.APEX.StatCard, {
    label: "Cumul. P&L",
    value: window.APEX.formatINR(portfolio.cumulativePnl),
    color: portfolio.cumulativePnl >= 0 ? window.APEX.COLORS.green : window.APEX.COLORS.red,
    icon: "💰"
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
      marginBottom: 10,
      color: window.APEX.COLORS.green
    }
  }, "Open Positions (" + openPositions.length + ")"), React.createElement(window.APEX.Table, {
    headers: [{
      label: "Symbol"
    }, {
      label: "Qty"
    }, {
      label: "Entry",
      right: true
    }, {
      label: "Current",
      right: true
    }, {
      label: "P&L",
      right: true
    }, {
      label: "%",
      right: true
    }, {
      label: "Score"
    }, {
      label: "SL"
    }],
    rows: (Array.isArray(openPositions) ? openPositions : []).map(function (pos) {
      var cur = prices[pos.symbol] ? prices[pos.symbol].price : pos.entryPrice;
      var pnl = r2((cur - pos.entryPrice) * pos.qty);
      var pct = r2((cur - pos.entryPrice) / pos.entryPrice * 100);
      return [React.createElement("span", {
        style: {
          fontWeight: 700
        }
      }, pos.symbol), pos.qty, React.createElement("span", {
        style: {
          fontFamily: "monospace"
        }
      }, "₹" + pos.entryPrice.toFixed(2)), React.createElement("span", {
        style: {
          fontFamily: "monospace"
        }
      }, "₹" + cur.toFixed(2)), React.createElement("span", {
        style: {
          color: pnl >= 0 ? window.APEX.COLORS.green : window.APEX.COLORS.red,
          fontWeight: 700
        }
      }, window.APEX.formatINR(pnl)), React.createElement("span", {
        style: {
          color: pnl >= 0 ? window.APEX.COLORS.green : window.APEX.COLORS.red
        }
      }, window.APEX.formatPct(pct)), React.createElement(window.APEX.Badge, {
        label: pos.score,
        color: window.APEX.COLORS.blue
      }), React.createElement("span", {
        style: {
          color: window.APEX.COLORS.red,
          fontSize: 11
        }
      }, "₹" + (pos.stopLoss ? pos.stopLoss.toFixed(0) : ""))];
    }),
    emptyMsg: "No open positions"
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
      marginBottom: 10,
      color: window.APEX.COLORS.text1
    }
  }, "Trade History"), React.createElement(window.APEX.Table, {
    headers: [{
      label: "Symbol"
    }, {
      label: "Action"
    }, {
      label: "Qty"
    }, {
      label: "Entry",
      right: true
    }, {
      label: "Exit",
      right: true
    }, {
      label: "P&L",
      right: true
    }, {
      label: "Time"
    }],
    rows: (Array.isArray(closedTrades) ? closedTrades : []).map(function (t) {
      return [React.createElement("span", {
        style: {
          fontWeight: 700
        }
      }, t.symbol), React.createElement(window.APEX.ActionBadge, {
        action: t.action
      }), t.qty, React.createElement("span", {
        style: {
          fontFamily: "monospace"
        }
      }, "₹" + (t.entryPrice ? t.entryPrice.toFixed(2) : "")), React.createElement("span", {
        style: {
          fontFamily: "monospace"
        }
      }, "₹" + (t.exitPrice ? t.exitPrice.toFixed(2) : "—")), React.createElement("span", {
        style: {
          color: (t.pnl || 0) >= 0 ? window.APEX.COLORS.green : window.APEX.COLORS.red,
          fontWeight: 700
        }
      }, window.APEX.formatINR(t.pnl || 0)), React.createElement("span", {
        style: {
          color: window.APEX.COLORS.text2,
          fontSize: 11
        }
      }, t.exitTime)];
    }),
    emptyMsg: "No closed trades yet"
  })));
};