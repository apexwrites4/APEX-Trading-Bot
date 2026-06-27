// Main App component - APEX Trading Bot v6.0
// Orchestrates engine modules: MarketData, Signal, Risk, Execution, Portfolio, Performance, Journal
window.APEX = window.APEX || {};
window.APEX.APEXTradingBot = function () {
  var useState = React.useState,
    useEffect = React.useEffect,
    useCallback = React.useCallback,
    useRef = React.useRef;
  var [tab, setTab] = useState("Dashboard");
  var [mode, setMode] = useState("Balanced");
  var [running, setRunning] = useState(true);
  var [portfolio, setPortfolio] = useState(function () {
    return window.APEX.portfolioEngine ? window.APEX.portfolioEngine.init() : { capital: 10000000, cash: 10000000, cumulativePnl: 0, peakEquity: 10000000, positions: {}, trades: [], equityCurve: [{ t: 0, equity: 10000000, drawdown: 0 }], dailyPnl: 0, weeklyPnl: 0, monthlyPnl: 0, tradesCount: 0, winCount: 0, lossCount: 0, scanCount: 0 };
  });
  var [watchlistKey, setWatchlistKey] = useState("Nifty 50");
  var [prices, setPrices] = useState({});
  var [signals, setSignals] = useState([]);
  var [commodityPrices, setCommodityPrices] = useState({});
  var [globalPrices, setGlobalPrices] = useState([].concat(window.APEX.GLOBAL));
  var [selectedSymbol, setSelectedSymbol] = useState("RELIANCE");
  var [candles, setCandles] = useState({});
  var [scanCountdown, setScanCountdown] = useState(300);
  var [notification, setNotification] = useState(null);
  var [tick, setTick] = useState(0);
  var intervalRef = useRef(null);
  var scanRef = useRef(null);
  var notifTimerRef = useRef(null);

  // Initialize candles and commodity prices
  useEffect(function () {
    if (window.APEX.marketData) {
      setCandles(window.APEX.marketData.initCandles(window.APEX.NIFTY50.concat(window.APEX.BANKNIFTY)));
      setCommodityPrices(window.APEX.marketData.initCommodityPrices(window.APEX.COMMODITIES));
    }
  }, []);

  // Refs to avoid stale closures
  var stateRef = useRef({});
  stateRef.current = {
    prices: prices,
    mode: mode,
    running: running,
    portfolio: portfolio
  };

  // Tick function: update market data
  var tickFn = useCallback(function () {
    var md = window.APEX.marketData;
    if (!md) return;
    var symbols = watchlistKey === "Nifty 50" ? window.APEX.NIFTY50 : window.APEX.BANKNIFTY;
    setTick(function (t) {
      return t + 1;
    });
    setPrices(function (prev) {
      return md.tick(prev, symbols);
    });
    setCommodityPrices(function (prev) {
      return md.tickCommodities(prev);
    });
    setGlobalPrices(function (prev) {
      return md.tickGlobal(prev);
    });
    setScanCountdown(function (c) {
      return Math.max(0, c - 5);
    });
  }, [watchlistKey]);

  // Scan function: full trading cycle
  var doScan = useCallback(function () {
    if (!stateRef.current.running) return;
    setScanCountdown(300);
    var st = stateRef.current;
    if (!window.APEX.portfolioEngine) return;
    var result = window.APEX.portfolioEngine.scan(st.portfolio, st.prices, st.mode);
    setPortfolio(result.portfolio);
    setSignals(window.APEX.signalEngine.generateSignals(window.APEX.NIFTY50, st.mode, {}, st.prices));
    // Handle notifications
    if (result.notifications && result.notifications.length > 0) {
      setNotification(result.notifications[0]);
      if (notifTimerRef.current) clearTimeout(notifTimerRef.current);
      notifTimerRef.current = setTimeout(function () {
        setNotification(null);
      }, 4000);
    }
  }, []);

  // Notification cleanup
  useEffect(function () {
    return function () {
      if (notifTimerRef.current) clearTimeout(notifTimerRef.current);
    };
  }, []);

  // Tick interval
  useEffect(function () {
    intervalRef.current = setInterval(tickFn, 5000);
    return function () {
      clearInterval(intervalRef.current);
    };
  }, [tickFn]);

  // Scan interval
  useEffect(function () {
    scanRef.current = setInterval(doScan, 60000);
    doScan();
    return function () {
      clearInterval(scanRef.current);
    };
  }, [doScan]);

  // Compute derived state
  var pm = window.APEX.positionManager;
  var perf = window.APEX.performanceEngine;
  var equity = pm.getEquity(portfolio, prices);
  var totalPnl = window.APEX.r2(equity - portfolio.capital);
  var totalPnlPct = window.APEX.r2(totalPnl / portfolio.capital * 100);
  var unrealizedPnl = pm.getTotalUnrealizedPnl(portfolio, prices);
  var winRate = perf.getWinRate(portfolio);
  var profitFactor = perf.getProfitFactor(portfolio);
  var maxDrawdown = perf.getMaxDrawdown(portfolio.equityCurve);

  // Market status
  var [isMarketOpen, setIsMarketOpen] = useState(false);
  useEffect(function () {
    function check() {
      var n = new Date(),
        m = n.getHours() * 60 + n.getMinutes();
      setIsMarketOpen(m >= 555 && m <= 915 && n.getDay() !== 0 && n.getDay() !== 6);
    }
    check();
    var t = setInterval(check, 60000);
    return function () {
      clearInterval(t);
    };
  }, []);
  var tabContent = {
    "Dashboard": React.createElement(window.APEX.DashboardTab, {
      portfolio: portfolio,
      prices: prices,
      signals: signals,
      candles: candles,
      equity: equity,
      totalPnl: totalPnl,
      totalPnlPct: totalPnlPct,
      drawdown: maxDrawdown,
      winRate: winRate,
      scanCountdown: scanCountdown,
      isMarketOpen: isMarketOpen,
      mode: mode,
      setMode: setMode,
      selectedSymbol: selectedSymbol,
      setSelectedSymbol: setSelectedSymbol
    }),
    "Watchlist": React.createElement(window.APEX.WatchlistTab, {
      watchlistKey: watchlistKey,
      setWatchlistKey: setWatchlistKey,
      prices: prices,
      candles: candles,
      setSelectedSymbol: setSelectedSymbol,
      setTab: setTab
    }),
    "Signals": React.createElement(window.APEX.SignalsTab, {
      signals: signals,
      prices: prices,
      mode: mode
    }),
    "Trades": React.createElement(window.APEX.TradesTab, {
      portfolio: portfolio,
      prices: prices,
      winRate: winRate
    }),
    "Gold & Commodities": React.createElement(window.APEX.CommoditiesTab, {
      commodityPrices: commodityPrices,
      globalPrices: globalPrices
    }),
    "Analytics": React.createElement(window.APEX.AnalyticsTab, {
      portfolio: portfolio,
      equity: equity,
      totalPnl: totalPnl,
      totalPnlPct: totalPnlPct,
      drawdown: maxDrawdown,
      signals: signals,
      profitFactor: profitFactor
    }),
    "Settings": React.createElement(window.APEX.SettingsTab, {
      mode: mode,
      setMode: setMode
    })
  };
  return React.createElement("div", {
    style: {
      background: window.APEX.COLORS.bg0,
      minHeight: "100vh",
      color: window.APEX.COLORS.text0,
      fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"
    }
  }, notification && React.createElement("div", {
    style: {
      position: "fixed",
      top: 70,
      right: 16,
      zIndex: 1000,
      background: notification.type === "buy" ? window.APEX.COLORS.greenDim : window.APEX.COLORS.redDim,
      border: "1px solid " + (notification.type === "buy" ? window.APEX.COLORS.green : window.APEX.COLORS.red),
      borderRadius: 10,
      padding: "10px 16px",
      fontSize: 13,
      fontWeight: 600,
      color: notification.type === "buy" ? window.APEX.COLORS.green : window.APEX.COLORS.red,
      boxShadow: "0 4px 20px " + (notification.type === "buy" ? window.APEX.COLORS.green : window.APEX.COLORS.red) + "33"
    }
  }, notification.msg), React.createElement("div", {
    style: {
      background: window.APEX.COLORS.bg1,
      borderBottom: "1px solid " + window.APEX.COLORS.border,
      padding: "0 16px",
      position: "sticky",
      top: 0,
      zIndex: 100
    }
  }, React.createElement("div", {
    style: {
      display: "flex",
      justifyContent: "space-between",
      alignItems: "center",
      height: 52,
      maxWidth: 1440,
      margin: "0 auto"
    }
  }, React.createElement("div", {
    style: {
      display: "flex",
      alignItems: "center",
      gap: 10
    }
  }, React.createElement("div", {
    style: {
      width: 34,
      height: 34,
      borderRadius: 8,
      background: "linear-gradient(135deg, " + window.APEX.COLORS.accent + " 0%, " + window.APEX.COLORS.green + " 100%)",
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
      fontWeight: 900,
      fontSize: 14,
      color: "#000"
    }
  }, "AX"), React.createElement("div", null, React.createElement("div", {
    style: {
      fontWeight: 800,
      fontSize: 15,
      letterSpacing: "-0.02em",
      lineHeight: 1
    }
  }, "APEX"), React.createElement("div", {
    style: {
      fontSize: 9,
      color: window.APEX.COLORS.text2,
      fontWeight: 600,
      letterSpacing: "0.12em"
    }
  }, "TRADING v6.0"))), React.createElement("div", {
    style: {
      display: "flex",
      gap: 20
    }
  }, [{
    n: "NIFTY 50",
    v: 22847.30 + tick % 10 * 2.3
  }, {
    n: "BANKNIFTY",
    v: 49234.15 - tick % 8 * 1.8
  }, {
    n: "SENSEX",
    v: 75842.60 + tick % 6 * 5.2
  }].map(function (i) {
    return React.createElement("div", {
      key: i.n,
      style: {
        display: "flex",
        gap: 6,
        alignItems: "center",
        fontSize: 12
      }
    }, React.createElement("span", {
      style: {
        color: window.APEX.COLORS.text2,
        fontWeight: 600
      }
    }, i.n), React.createElement("span", {
      style: {
        fontFamily: "monospace",
        fontWeight: 700
      }
    }, i.v.toFixed(2)), React.createElement("span", {
      style: {
        fontSize: 11,
        color: window.APEX.COLORS.green
      }
    }, "▲ +0." + (tick % 9 + 1) * 7 + "%"));
  })), React.createElement("div", {
    style: {
      display: "flex",
      gap: 8,
      alignItems: "center"
    }
  }, React.createElement("div", {
    style: {
      display: "flex",
      alignItems: "center",
      gap: 6
    }
  }, React.createElement("div", {
    style: {
      width: 7,
      height: 7,
      borderRadius: "50%",
      background: running ? window.APEX.COLORS.green : window.APEX.COLORS.red,
      boxShadow: "0 0 5px " + (running ? window.APEX.COLORS.green : window.APEX.COLORS.red)
    }
  }), React.createElement("span", {
    style: {
      fontSize: 11,
      color: window.APEX.COLORS.text2
    }
  }, running ? "LIVE" : "PAUSED")), React.createElement("button", {
    onClick: function () {
      setRunning(function (r) {
        return !r;
      });
    },
    style: {
      padding: "5px 12px",
      borderRadius: 7,
      fontSize: 11,
      fontWeight: 700,
      cursor: "pointer",
      background: running ? window.APEX.COLORS.redDim : window.APEX.COLORS.greenDim,
      border: "1px solid " + (running ? window.APEX.COLORS.red : window.APEX.COLORS.green),
      color: running ? window.APEX.COLORS.red : window.APEX.COLORS.green
    }
  }, running ? "STOP" : "START"), React.createElement("button", {
    onClick: doScan,
    style: {
      padding: "5px 12px",
      borderRadius: 7,
      fontSize: 11,
      fontWeight: 700,
      cursor: "pointer",
      background: window.APEX.COLORS.blueDim,
      border: "1px solid " + window.APEX.COLORS.blue,
      color: window.APEX.COLORS.blue
    }
  }, "SCAN"))), React.createElement("div", {
    style: {
      display: "flex",
      gap: 0,
      maxWidth: 1440,
      margin: "0 auto",
      overflowX: "auto"
    }
  }, window.APEX.TABS.map(function (t) {
    return React.createElement("button", {
      key: t,
      onClick: function () {
        setTab(t);
      },
      style: {
        padding: "10px 16px",
        fontSize: 12,
        fontWeight: 600,
        cursor: "pointer",
        background: "transparent",
        border: "none",
        color: tab === t ? window.APEX.COLORS.text0 : window.APEX.COLORS.text2,
        borderBottom: "2px solid " + (tab === t ? window.APEX.COLORS.accent : "transparent"),
        whiteSpace: "nowrap",
        transition: "all 0.15s"
      }
    }, t === "Gold & Commodities" ? "GOLD " : "", t);
  }))), React.createElement("div", {
    style: {
      maxWidth: 1440,
      margin: "0 auto",
      padding: "16px 16px 32px"
    }
  }, tabContent[tab]), React.createElement("style", null, "@keyframes slideIn{from{transform:translateX(20px);opacity:0}to{transform:translateX(0);opacity:1}}::-webkit-scrollbar{width:5px;height:5px}::-webkit-scrollbar-track{background:" + window.APEX.COLORS.bg1 + "}::-webkit-scrollbar-thumb{background:" + window.APEX.COLORS.border + ";border-radius:3px}*{-webkit-font-smoothing:antialiased}"));
};