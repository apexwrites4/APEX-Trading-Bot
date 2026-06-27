// Chart components for APEX Trading Bot
window.APEX = window.APEX || {};
window.APEX.Sparkline = function (props) {
  var data = props.data,
    color = props.color || window.APEX.COLORS.green,
    h = props.height || 40,
    w = props.width || 100;
  if (!data || data.length < 2) return React.createElement("svg", {
    width: w,
    height: h
  });
  var vals = data.map(function (d) {
    return typeof d === "object" ? d.close != null ? d.close : d.equity : d;
  });
  var min = Math.min.apply(null, vals),
    max = Math.max.apply(null, vals),
    range = max - min || 1;
  var pts = vals.map(function (v, i) {
    return i / (vals.length - 1) * w + "," + (h - (v - min) / range * h);
  }).join(" ");
  return React.createElement("svg", {
    width: w,
    height: h,
    style: {
      display: "block"
    }
  }, React.createElement("polyline", {
    points: pts,
    fill: "none",
    stroke: color,
    strokeWidth: "1.5"
  }));
};
window.APEX.CandleChart = function (props) {
  var candles = props.candles,
    width = props.width || 600,
    height = props.height || 200,
    showBB = props.showBB !== false;
  if (!candles || candles.length < 10) return React.createElement("div", {
    style: {
      color: window.APEX.COLORS.text2,
      padding: 20,
      textAlign: "center"
    }
  }, "Loading…");
  var recent = candles.slice(-60),
    closes = recent.map(function (c) {
      return c.c;
    });
  var bb = showBB ? window.APEX.calcBB(closes) : null;
  var allVals = recent.map(function (c) {
    return [c.h, c.l];
  }).reduce(function (a, b) {
    return a.concat(b);
  }, []);
  if (bb) {
    bb.upper.forEach(function (v) {
      if (v) allVals.push(v);
    });
    bb.lower.forEach(function (v) {
      if (v) allVals.push(v);
    });
  }
  var minV = Math.min.apply(null, allVals),
    maxV = Math.max.apply(null, allVals),
    range = maxV - minV || 1;
  var padL = 52,
    padR = 12,
    padT = 12,
    padB = 28;
  var W = width - padL - padR,
    H = height - padT - padB;
  var toY = function (v) {
    return padT + H - (v - minV) / range * H;
  };
  var cw = Math.max(2, W / recent.length - 1.5);
  var gridLines = [0, 0.25, 0.5, 0.75, 1].map(function (t) {
    var y = padT + H * t,
      val = maxV - t * range;
    return React.createElement("g", {
      key: t
    }, React.createElement("line", {
      x1: padL,
      x2: width - padR,
      y1: y,
      y2: y,
      stroke: window.APEX.COLORS.border,
      strokeWidth: "0.5",
      strokeDasharray: "3,3"
    }), React.createElement("text", {
      x: padL - 4,
      y: y + 4,
      fontSize: "9",
      fill: window.APEX.COLORS.text2,
      textAnchor: "end"
    }, val >= 1000 ? (val / 1000).toFixed(1) + "k" : val.toFixed(0)));
  });
  var bbLines = showBB && bb ? React.createElement(React.Fragment, null, React.createElement("polyline", {
    points: recent.map(function (_, i) {
      return bb.upper[i] != null ? padL + i / recent.length * W + cw / 2 + "," + toY(bb.upper[i]) : "";
    }).filter(Boolean).join(" "),
    fill: "none",
    stroke: "rgba(77,159,255,0.4)",
    strokeWidth: "1"
  }), React.createElement("polyline", {
    points: recent.map(function (_, i) {
      return bb.lower[i] != null ? padL + i / recent.length * W + cw / 2 + "," + toY(bb.lower[i]) : "";
    }).filter(Boolean).join(" "),
    fill: "none",
    stroke: "rgba(77,159,255,0.4)",
    strokeWidth: "1"
  }), React.createElement("polyline", {
    points: recent.map(function (_, i) {
      return bb.middle[i] != null ? padL + i / recent.length * W + cw / 2 + "," + toY(bb.middle[i]) : "";
    }).filter(Boolean).join(" "),
    fill: "none",
    stroke: "rgba(77,159,255,0.25)",
    strokeWidth: "0.8",
    strokeDasharray: "3,2"
  })) : null;
  var candleRects = recent.map(function (c, i) {
    var x = padL + i / recent.length * W,
      isUp = c.c >= c.o,
      col = isUp ? window.APEX.COLORS.green : window.APEX.COLORS.red;
    var bt = toY(Math.max(c.o, c.c)),
      bb2 = toY(Math.min(c.o, c.c));
    return React.createElement("g", {
      key: i
    }, React.createElement("line", {
      x1: x + cw / 2,
      x2: x + cw / 2,
      y1: toY(c.h),
      y2: toY(c.l),
      stroke: col,
      strokeWidth: "0.8"
    }), React.createElement("rect", {
      x: x + 0.5,
      y: bt,
      width: Math.max(1, cw - 1),
      height: Math.max(1, bb2 - bt),
      fill: col,
      rx: "0.5",
      fillOpacity: isUp ? "0.9" : "0.85"
    }));
  });
  return React.createElement("svg", {
    width: "100%",
    viewBox: "0 0 " + width + " " + height,
    style: {
      display: "block"
    }
  }, gridLines, bbLines, candleRects);
};
window.APEX.RSIChart = function (props) {
  var candles = props.candles,
    width = props.width || 600,
    height = props.height || 80;
  if (!candles || candles.length < 20) return null;
  var recent = candles.slice(-60),
    closes = recent.map(function (c) {
      return c.c;
    });
  var rsi = window.APEX.calcRSI(closes);
  var padL = 52,
    padR = 12,
    padT = 8,
    padB = 18;
  var W = width - padL - padR,
    H = height - padT - padB;
  var pts = rsi.map(function (v, i) {
    return v != null ? padL + i / recent.length * W + "," + (padT + H - v / 100 * H) : "";
  }).filter(Boolean).join(" ");
  var levels = [30, 50, 70].map(function (level) {
    return React.createElement("g", {
      key: level
    }, React.createElement("line", {
      x1: padL,
      x2: width - padR,
      y1: padT + H - level / 100 * H,
      y2: padT + H - level / 100 * H,
      stroke: level === 50 ? window.APEX.COLORS.text2 : level === 30 ? window.APEX.COLORS.green + "60" : window.APEX.COLORS.red + "60",
      strokeWidth: "0.6",
      strokeDasharray: "2,2"
    }), React.createElement("text", {
      x: padL - 4,
      y: padT + H - level / 100 * H + 3,
      fontSize: "8",
      fill: window.APEX.COLORS.text2,
      textAnchor: "end"
    }, level));
  });
  return React.createElement("svg", {
    width: "100%",
    viewBox: "0 0 " + width + " " + height
  }, levels, React.createElement("text", {
    x: padL - 4,
    y: padT + 8,
    fontSize: "8",
    fill: window.APEX.COLORS.text1,
    textAnchor: "end"
  }, "RSI"), React.createElement("polyline", {
    points: pts,
    fill: "none",
    stroke: window.APEX.COLORS.purple,
    strokeWidth: "1.2"
  }));
};
window.APEX.EquityCurveChart = function (props) {
  var data = props.data,
    width = props.width || 600,
    height = props.height || 160;
  if (!data || data.length < 2) return null;
  var vals = data.map(function (d) {
    return d.equity;
  });
  var min = Math.min.apply(null, vals) * 0.999,
    max = Math.max.apply(null, vals) * 1.001,
    range = max - min || 1;
  var padL = 60,
    padR = 12,
    padT = 12,
    padB = 28;
  var W = width - padL - padR,
    H = height - padT - padB;
  var toY = function (v) {
    return padT + H - (v - min) / range * H;
  };
  var pts = data.map(function (d, i) {
    return padL + i / (data.length - 1) * W + "," + toY(d.equity);
  }).join(" ");
  var fillPts = padL + "," + (padT + H) + " " + pts + " " + (padL + W) + "," + (padT + H);
  var gridLines = [0, 0.5, 1].map(function (t) {
    var y = padT + H * t;
    return React.createElement("g", {
      key: t
    }, React.createElement("line", {
      x1: padL,
      x2: width - padR,
      y1: y,
      y2: y,
      stroke: window.APEX.COLORS.border,
      strokeWidth: "0.5"
    }), React.createElement("text", {
      x: padL - 4,
      y: y + 4,
      fontSize: "9",
      fill: window.APEX.COLORS.text2,
      textAnchor: "end"
    }, window.APEX.formatINR(max - t * range)));
  });
  return React.createElement("svg", {
    width: "100%",
    viewBox: "0 0 " + width + " " + height
  }, gridLines, React.createElement("defs", null, React.createElement("linearGradient", {
    id: "eqGrad",
    x1: "0",
    y1: "0",
    x2: "0",
    y2: "1"
  }, React.createElement("stop", {
    offset: "0%",
    stopColor: window.APEX.COLORS.green,
    stopOpacity: "0.25"
  }), React.createElement("stop", {
    offset: "100%",
    stopColor: window.APEX.COLORS.green,
    stopOpacity: "0.02"
  }))), React.createElement("polygon", {
    points: fillPts,
    fill: "url(#eqGrad)"
  }), React.createElement("polyline", {
    points: pts,
    fill: "none",
    stroke: window.APEX.COLORS.green,
    strokeWidth: "1.8",
    strokeLinejoin: "round"
  }));
};
window.APEX.ScoreGauge = function (props) {
  var score = props.score,
    max = props.max || 100,
    size = props.size || 90;
  var pct = Math.min(score / max, 1),
    angle = pct * 180,
    r = size * 0.4;
  var cx = size / 2,
    cy = size * 0.55,
    toRad = function (d) {
      return d * Math.PI / 180;
    };
  var x1 = cx + r * Math.cos(toRad(-180)),
    y1 = cy + r * Math.sin(toRad(-180));
  var x2 = cx + r * Math.cos(toRad(-180 + angle)),
    y2 = cy + r * Math.sin(toRad(-180 + angle));
  var color = score >= 80 ? window.APEX.COLORS.green : score >= 65 ? window.APEX.COLORS.yellow : score >= 50 ? window.APEX.COLORS.blue : window.APEX.COLORS.red;
  return React.createElement("svg", {
    width: size,
    height: size * 0.6,
    viewBox: "0 0 " + size + " " + size * 0.6
  }, React.createElement("path", {
    d: "M " + (cx - r) + " " + cy + " A " + r + " " + r + " 0 0 1 " + (cx + r) + " " + cy,
    fill: "none",
    stroke: window.APEX.COLORS.border,
    strokeWidth: "6",
    strokeLinecap: "round"
  }), score > 0 && React.createElement("path", {
    d: "M " + x1 + " " + y1 + " A " + r + " " + r + " 0 " + (angle > 180 ? 1 : 0) + " 1 " + x2 + " " + y2,
    fill: "none",
    stroke: color,
    strokeWidth: "6",
    strokeLinecap: "round"
  }), React.createElement("text", {
    x: cx,
    y: cy - 4,
    fontSize: "15",
    fontWeight: "700",
    fill: color,
    textAnchor: "middle"
  }, score), React.createElement("text", {
    x: cx,
    y: cy + 8,
    fontSize: "7",
    fill: window.APEX.COLORS.text2,
    textAnchor: "middle"
  }, "/ " + max));
};