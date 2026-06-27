// Gold & Commodities tab
window.APEX = window.APEX || {};
window.APEX.CommoditiesTab = function (props) {
  var commodityPrices = props.commodityPrices,
    globalPrices = props.globalPrices;
  var all = window.APEX.COMMODITIES ? [].concat(window.APEX.COMMODITIES.metals, window.APEX.COMMODITIES.energy, window.APEX.COMMODITIES.agri) : [];
  var gold = commodityPrices["GOLD"],
    silver = commodityPrices["SILVER"],
    crude = commodityPrices["CRUDEOIL"];
  return React.createElement("div", {
    style: {
      display: "grid",
      gap: 16
    }
  },
  // Global Markets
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
  }, "🌍 Global Markets"), React.createElement("div", {
    style: {
      display: "flex",
      flexWrap: "wrap",
      gap: 12
    }
  }, (Array.isArray(globalPrices) ? globalPrices : []).map(function (g) {
    return React.createElement("div", {
      key: g.symbol,
      style: {
        background: window.APEX.COLORS.bg3,
        borderRadius: 8,
        padding: "8px 12px",
        minWidth: 120
      }
    }, React.createElement("div", {
      style: {
        fontSize: 10,
        color: window.APEX.COLORS.text2,
        fontWeight: 600
      }
    }, g.name), React.createElement("div", {
      style: {
        fontFamily: "monospace",
        fontWeight: 700,
        fontSize: 14,
        color: window.APEX.COLORS.text0
      }
    }, (g.symbol === "DXY" ? "" : "$") + g.price.toFixed(2)), React.createElement("div", {
      style: {
        fontSize: 10,
        color: window.APEX.COLORS.text2
      }
    }, g.unit));
  }))),

  globalPrices && globalPrices.length > 0
    ? null
    : React.createElement("div", { style: { color: window.APEX.COLORS.text2, fontSize: 12, padding: 16 } }, "No commodity data available"),
  // Hero Gold/Silver/Crude
  React.createElement("div", {
    style: {
      background: "linear-gradient(135deg,#1a1408," + window.APEX.COLORS.card + " 60%)",
      borderRadius: 12,
      border: "1px solid " + window.APEX.COLORS.gold + "44",
      padding: 20
    }
  }, React.createElement("div", {
    style: {
      display: "grid",
      gridTemplateColumns: "1fr 1fr 1fr",
      gap: 16
    }
  }, React.createElement("div", null, React.createElement("div", {
    style: {
      fontSize: 11,
      color: window.APEX.COLORS.gold,
      fontWeight: 700,
      textTransform: "uppercase",
      marginBottom: 6
    }
  }, "⚡ GOLD MCX"), React.createElement("div", {
    style: {
      fontSize: 28,
      fontWeight: 800,
      color: window.APEX.COLORS.gold,
      fontFamily: "monospace"
    }
  }, "₹" + (gold ? gold.price.toFixed(0) : "—")), React.createElement("div", {
    style: {
      fontSize: 12,
      color: gold && gold.changePct >= 0 ? window.APEX.COLORS.green : window.APEX.COLORS.red,
      marginTop: 4
    }
  }, window.APEX.formatPct(gold ? gold.changePct : 0))), React.createElement("div", null, React.createElement("div", {
    style: {
      fontSize: 11,
      color: "#c0c0c0",
      fontWeight: 700,
      textTransform: "uppercase",
      marginBottom: 6
    }
  }, "🥈 SILVER MCX"), React.createElement("div", {
    style: {
      fontSize: 28,
      fontWeight: 800,
      color: "#d0d0d0",
      fontFamily: "monospace"
    }
  }, "₹" + (silver ? silver.price.toFixed(0) : "—")), React.createElement("div", {
    style: {
      fontSize: 12,
      color: silver && silver.changePct >= 0 ? window.APEX.COLORS.green : window.APEX.COLORS.red,
      marginTop: 4
    }
  }, window.APEX.formatPct(silver ? silver.changePct : 0))), React.createElement("div", null, React.createElement("div", {
    style: {
      fontSize: 11,
      color: "#b06020",
      fontWeight: 700,
      textTransform: "uppercase",
      marginBottom: 6
    }
  }, "🛢️ CRUDE OIL MCX"), React.createElement("div", {
    style: {
      fontSize: 28,
      fontWeight: 800,
      color: "#e07830",
      fontFamily: "monospace"
    }
  }, "₹" + (crude ? crude.price.toFixed(0) : "—")), React.createElement("div", {
    style: {
      fontSize: 12,
      color: crude && crude.changePct >= 0 ? window.APEX.COLORS.green : window.APEX.COLORS.red,
      marginTop: 4
    }
  }, window.APEX.formatPct(crude ? crude.changePct : 0))))),
  // MCX Contract Details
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
      color: window.APEX.COLORS.text1
    }
  }, "📋 MCX Contract Details"), React.createElement(window.APEX.Table, {
    headers: [{
      label: "Commodity"
    }, {
      label: "Symbol"
    }, {
      label: "Lot Size"
    }, {
      label: "Tick Size"
    }, {
      label: "Margin %"
    }, {
      label: "Exchange"
    }],
    rows: [["Gold", "GOLD", "1 kg", "₹1", "4–5%", "MCX"], ["Silver", "SILVER", "30 kg", "₹1", "5–6%", "MCX"], ["Crude Oil", "CRUDEOIL", "100 bbl", "₹1", "7–8%", "MCX"], ["Natural Gas", "NATURALGAS", "1250 mmBtu", "₹0.10", "8–10%", "MCX"], ["Copper", "COPPER", "1000 kg", "₹0.05", "4–5%", "MCX"]].map(function (r) {
      return React.createElement(React.Fragment, null, r.map(function (c, i) {
        return i === 0 ? React.createElement("span", {
          style: {
            fontWeight: 700
          }
        }, c) : c;
      }));
    })
  })));
};