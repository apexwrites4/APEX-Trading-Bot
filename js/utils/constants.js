// Constants
window.APEX = window.APEX || {};

window.APEX.COLORS = {
  bg0: "#07090f", bg1: "#0d1117", bg2: "#141922", bg3: "#1c2232",
  card: "#161b27", border: "#242a38", borderHover: "#3a4257",
  green: "#00d4aa", greenDim: "rgba(0,212,170,0.12)",
  red: "#ff4d6a", redDim: "rgba(255,77,106,0.12)",
  yellow: "#f0b429", yellowDim: "rgba(240,180,41,0.12)",
  blue: "#4d9fff", blueDim: "rgba(77,159,255,0.12)",
  gold: "#ffd700", goldDim: "rgba(255,215,0,0.12)",
  purple: "#b47aff", purpleDim: "rgba(180,122,255,0.12)",
  text0: "#e8ecf5", text1: "#8993a8", text2: "#4a5368", accent: "#4d9fff"
};

window.APEX.NIFTY50 = ["RELIANCE","TCS","HDFCBANK","INFY","ICICIBANK","HINDUNILVR","SBIN","ITC","BHARTIARTL","HCLTECH","KOTAKBANK","AXISBANK","MARUTI","SUNPHARMA","TATAMOTORS","WIPRO","NESTLEIND","TITAN","ADANIENT","NTPC","ONGC","TATASTEEL","COALINDIA","CIPLA","POWERGRID","ASIANPAINT","JSWSTEEL","ADANIPORTS","BAJFINANCE","ULTRACEMCO"];

window.APEX.BANKNIFTY = ["HDFCBANK","ICICIBANK","KOTAKBANK","AXISBANK","SBIN","BANKBARODA","INDUSINDBK","PNB","FEDERALBNK","RBLBANK","IDFCFIRSTB","BANDHANBNK"];

window.APEX.COMMODITIES = {
  metals: [{symbol:"GOLD",name:"Gold (MCX)",basePrice:72850,category:"Precious"},{symbol:"SILVER",name:"Silver (MCX)",basePrice:91200,category:"Precious"},{symbol:"COPPER",name:"Copper (MCX)",basePrice:817,category:"Base"},{symbol:"ALUMINIUM",name:"Aluminium",basePrice:207,category:"Base"},{symbol:"ZINC",name:"Zinc (MCX)",basePrice:244,category:"Base"}],
  energy: [{symbol:"CRUDEOIL",name:"Crude Oil (MCX)",basePrice:6724,category:"Energy"},{symbol:"NATURALGAS",name:"Natural Gas",basePrice:248,category:"Energy"}],
  agri: [{symbol:"COTTON",name:"Cotton (MCX)",basePrice:63200,category:"Agri"},{symbol:"MENTHAOIL",name:"Mentha Oil",basePrice:979,category:"Agri"}]
};

window.APEX.GLOBAL = [{symbol:"XAUUSD",name:"Gold Spot",price:2338.40,unit:"USD/oz"},{symbol:"XAGUSD",name:"Silver Spot",price:29.87,unit:"USD/oz"},{symbol:"USOIL",name:"WTI Crude",price:80.12,unit:"USD/bbl"},{symbol:"DXY",name:"Dollar Index",price:104.23,unit:"Index"},{symbol:"USDINR",name:"USD/INR",price:83.42,unit:"INR"}];

window.APEX.TABS = ["Dashboard","Watchlist","Signals","Trades","Gold & Commodities","Analytics","Settings"];
