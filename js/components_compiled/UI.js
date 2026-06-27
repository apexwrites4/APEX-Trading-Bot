// Shared UI components
window.APEX = window.APEX || {};
window.APEX.Badge = function (props) {
  return React.createElement("span", {
    style: {
      display: "inline-flex",
      alignItems: "center",
      padding: "2px 8px",
      borderRadius: 20,
      fontSize: 10,
      fontWeight: 700,
      letterSpacing: "0.05em",
      color: props.color || window.APEX.COLORS.blue,
      background: props.bg || (props.color || window.APEX.COLORS.blue) + "22",
      border: "1px solid " + (props.color || window.APEX.COLORS.blue) + "44"
    }
  }, props.label);
};
window.APEX.ActionBadge = function (props) {
  var c = {
    BUY: {
      color: window.APEX.COLORS.green,
      label: "▲ BUY"
    },
    SELL: {
      color: window.APEX.COLORS.red,
      label: "▼ SELL"
    },
    WATCH: {
      color: window.APEX.COLORS.yellow,
      label: "◆ WATCH"
    },
    HOLD: {
      color: window.APEX.COLORS.text1,
      label: "— HOLD"
    }
  };
  var cfg = c[props.action] || c.HOLD;
  return React.createElement(window.APEX.Badge, {
    label: cfg.label,
    color: cfg.color
  });
};
window.APEX.ProgressBar = function (props) {
  var pct = Math.min(props.value / (props.max || 100) * 100, 100),
    color = props.color || window.APEX.COLORS.green;
  return React.createElement("div", {
    style: {
      marginBottom: 6
    }
  }, props.label && React.createElement("div", {
    style: {
      display: "flex",
      justifyContent: "space-between",
      marginBottom: 3
    }
  }, React.createElement("span", {
    style: {
      fontSize: 11,
      color: window.APEX.COLORS.text1
    }
  }, props.label), props.showPct !== false && React.createElement("span", {
    style: {
      fontSize: 11,
      color: color
    }
  }, Math.round(pct) + "%")), React.createElement("div", {
    style: {
      height: 5,
      background: window.APEX.COLORS.border,
      borderRadius: 4,
      overflow: "hidden"
    }
  }, React.createElement("div", {
    style: {
      height: "100%",
      width: pct + "%",
      background: color,
      borderRadius: 4,
      transition: "width 0.4s ease"
    }
  })));
};
window.APEX.StatCard = function (props) {
  return React.createElement("div", {
    onClick: props.onClick,
    style: {
      background: window.APEX.COLORS.card,
      border: "1px solid " + window.APEX.COLORS.border,
      borderRadius: 12,
      padding: "14px 16px",
      cursor: props.onClick ? "pointer" : "default",
      boxShadow: props.glow ? "0 0 18px " + props.glow + "33" : "none",
      transition: "border-color 0.2s, transform 0.15s"
    },
    onMouseEnter: function (e) {
      if (props.onClick) e.currentTarget.style.borderColor = window.APEX.COLORS.borderHover;
    },
    onMouseLeave: function (e) {
      if (props.onClick) e.currentTarget.style.borderColor = window.APEX.COLORS.border;
    }
  }, React.createElement("div", {
    style: {
      display: "flex",
      justifyContent: "space-between",
      alignItems: "flex-start"
    }
  }, React.createElement("div", {
    style: {
      fontSize: 11,
      color: window.APEX.COLORS.text2,
      fontWeight: 600,
      textTransform: "uppercase",
      letterSpacing: "0.06em"
    }
  }, props.label), props.icon && React.createElement("div", {
    style: {
      fontSize: 16,
      opacity: 0.7
    }
  }, props.icon)), React.createElement("div", {
    style: {
      fontSize: 22,
      fontWeight: 700,
      color: props.color || window.APEX.COLORS.text0,
      marginTop: 6,
      fontFamily: "'SF Mono','Fira Code',monospace",
      letterSpacing: "-0.02em"
    }
  }, props.value), props.sub && React.createElement("div", {
    style: {
      fontSize: 11,
      color: window.APEX.COLORS.text2,
      marginTop: 4
    }
  }, props.sub));
};
window.APEX.Table = function (props) {
  return React.createElement("div", {
    style: {
      overflowX: "auto"
    }
  }, React.createElement("table", {
    style: {
      width: "100%",
      borderCollapse: "collapse",
      fontSize: 12
    }
  }, React.createElement("thead", null, React.createElement("tr", null, (Array.isArray(props.headers) ? props.headers : []).map(function (h, i) {
    return React.createElement("th", {
      key: i,
      style: {
        padding: "8px 10px",
        textAlign: h.right ? "right" : "left",
        color: window.APEX.COLORS.text2,
        fontWeight: 600,
        fontSize: 10,
        textTransform: "uppercase",
        letterSpacing: "0.06em",
        borderBottom: "1px solid " + window.APEX.COLORS.border,
        whiteSpace: "nowrap"
      }
    }, h.label);
  }))), React.createElement("tbody", null, props.rows.length === 0 ? React.createElement("tr", null, React.createElement("td", {
    colSpan: props.headers.length,
    style: {
      padding: 24,
      textAlign: "center",
      color: window.APEX.COLORS.text2
    }
  }, props.emptyMsg || "No data yet")) : (Array.isArray(props.rows) ? props.rows : []).map(function (row, ri) {
    return React.createElement("tr", {
      key: ri,
      style: {
        borderBottom: "1px solid " + window.APEX.COLORS.border + "22"
      },
      onMouseEnter: function (e) {
        e.currentTarget.style.background = window.APEX.COLORS.bg3;
      },
      onMouseLeave: function (e) {
        e.currentTarget.style.background = "transparent";
      }
    }, row.map(function (cell, ci) {
      return React.createElement("td", {
        key: ci,
        style: {
          padding: "9px 10px",
          textAlign: props.headers[ci] && props.headers[ci].right ? "right" : "left",
          color: window.APEX.COLORS.text0,
          whiteSpace: "nowrap"
        }
      }, cell);
    }));
  }))));
};