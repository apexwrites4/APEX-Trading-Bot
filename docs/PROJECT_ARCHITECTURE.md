# APEX Trading Bot v7.1 — Complete Project Architecture

> Generated: 2026-06-27
> Project: `/data/data/com.termux/files/home/projects/trading/bot/`
> Version: 7.1 (paper trading default)

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [File Tree](#2-file-tree)
3. [Startup Sequence](#3-startup-sequence)
4. [Backend: Python Modules](#4-backend-python-modules)
5. [Database Schema](#5-database-schema)
6. [Broker Interface](#6-broker-interface)
7. [Market Data Providers](#7-market-data-providers)
8. [Trading Engine / Strategy](#8-trading-engine--strategy)
9. [Risk Management](#9-risk-management)
10. [API Endpoints (Flask)](#10-api-endpoints-flask)
11. [Frontend: React SPA](#11-frontend-react-spa)
12. [JS Module Dependency Graph](#12-js-module-dependency-graph)
13. [Configuration](#13-configuration)
14. [Resilience Layer](#14-resilience-layer)
15. [Static Assets & PWA](#15-static-assets--pwa)

---

## 1. System Overview

APEX is an autonomous intraday paper trading system for Indian markets (NSE/BSE/MCX).
It uses a **scoring strategy** (not ML) to rank stocks, a **factory pattern** for broker/data abstraction,
and a **React 18 SPA** served via Flask over HTTPS (Android-compatible).

```
                   ┌─────────────────────────────────────────┐
                   │           React 18 SPA (PWA)            │
                   │  Babel standalone | Dark TradingView UI  │
                   └────────────────┬────────────────────────┘
                                    │ fetch /api/*
                   ┌────────────────┴────────────────────────┐
                   │        Flask Dashboard (port 5001)      │
                   │  index() | /api/data | /api/settings    │
                   └────────────────┬────────────────────────┘
                                    │ orchestrates
                   ┌────────────────┴────────────────────────┐
                   │       APEXTradingBot (orchestrator)     │
                   │  scan_market() → check_exits() loop     │
                   └──┬──────────┬──────────┬───────────┬────┘
                      │          │          │           │
           ┌──────────┴───┐  ┌──┴───┐  ┌──┴───────┐  ┌┴──────────┐
           │ BrokerFactory │  │Market│  │ Strategy  │  │  Risk     │
           │ (paper/zerodha│  │Data  │  │ Engine   │  │ Manager   │
           │  /angelone)   │  │Factor│  │ (scoring) │  │           │
           └──────┬────────┘  └──┬───┘  └───────────┘  └───────────┘
                  │              │
        ┌─────────┴─────────┐   │
        │  Yahoo / Kite /   │   │
        │  AngelOne APIs    │   │
        └───────────────────┘   │
                                │
           ┌────────────────────┴────────────────────────────┐
           │         SQLite (WAL mode, thread-local)        │
           │  trades | signals | equity_curve | audit_log    │
           │  portfolio_snapshots | pnl_history | journal   │
           └─────────────────────────────────────────────────┘
```

---

## 2. File Tree

```
bot/
├── apex_trading_bot_v7.py      # Main orchestrator + all strategy/risk/market logic
├── dashboard_v7.py              # Flask API server (PWA-enabled)
├── dashboard.py                 # Legacy dashboard (v6, not started)
├── config.py                    # All configuration (env-driven)
├── install_apex.sh              # One-click setup script
├── start_dashboard.sh           # Server launcher
├── generate_icons.py            # PWA icon generator
├── package.json                 # jsdom (dev only)
├── requirements.txt             # Python deps
├── .env.example                 # Configuration template
├── .dashboard.pid              # Running process ID
│
├── brokers/
│   ├── __init__.py              # BrokerInterface ABC + data classes
│   ├── factory.py               # BrokerFactory (singleton for paper)
│   ├── paper.py                 # PaperBroker (default, virtual fills)
│   ├── zerodha.py               # KiteBroker (Kite Connect API)
│   └── angelone.py              # AngelOneBroker (Angel SmartAPI)
│
├── market_data/
│   ├── __init__.py              # MarketDataProvider ABC + Quote/Candle dataclasses
│   ├── factory.py               # MarketDataFactory (singleton)
│   ├── yahoo.py                 # YahooMarketData (free, default)
│   ├── kite.py                  # KiteMarketData (WebSocket streaming)
│   └── angel.py                 # AngelOneMarketData
│
├── utils/
│   ├── database.py              # Thread-safe SQLite (WAL, auto-upgrade)
│   ├── logger.py                # Rotating file + console logging
│   └── retry.py                 # RateLimiter, CircuitBreaker, @retry decorator
│
├── websocket/
│   └── manager.py               # WebSocketManager (KiteTicker/raw WS, auto-reconnect)
│
├── js/
│   ├── loader.js                # Module loader (window.APEX = {})
│   ├── build_components.js      # Node.js JSX transpiler (Babel standalone)
│   ├── components/              # React JSX sources (ES module imports)
│   │   ├── App.jsx
│   │   ├── Dashboard.jsx
│   │   ├── Watchlist.jsx
│   │   ├── Signals.jsx
│   │   ├── Trades.jsx
│   │   ├── Charts.jsx
│   │   ├── Settings.jsx
│   │   ├── Analytics.jsx
│   │   ├── Commodities.jsx
│   │   └── UI.jsx
│   ├── components_compiled/     # Babel-transpiled JS (served to browser)
│   ├── engine/                  # Trading engine modules (vanilla JS)
│   │   ├── signal.js            # SignalEngine (EMA, RSI, MACD, BB, ATR, scoring)
│   │   ├── execution.js         # ExecutionEngine (entry/exit lifecycle)
│   │   ├── risk.js              # RiskManager (position sizing, limits)
│   │   ├── portfolio.js         # PortfolioEngine (scan orchestration)
│   │   ├── position.js          # PositionManager (P&L, equity calculation)
│   │   ├── order.js             # OrderManager (create, validate, track)
│   │   ├── journal.js           # TradeJournal (trade event logging)
│   │   ├── performance.js       # PerformanceEngine (Sharpe, win rate, PF)
│   │   └── marketData.js        # MarketDataEngine (candle/price simulation)
│   ├── services/
│   │   └── api.js               # API client (fetch wrapper for all endpoints)
│   ├── broker/
│   │   └── broker.js            # PaperBroker stub + KiteBroker interface (JS)
│   ├── risk/
│   │   └── risk.js              # Legacy risk functions (global scope)
│   └── utils/
│       ├── indicators.js        # Legacy indicator wrapper (delegates to engine)
│       ├── constants.js         # Colors, watchlist arrays, tab names
│       ├── helpers.js           # formatINR, formatPct, genPrice, r2
│       └── format.js            # formatINR, formatPct (duplicate of helpers)
│
├── templates/
│   ├── dashboard.html           # React SPA entry (loads all compiled JS)
│   ├── standalone.html          # Offline-capable React SPA
│   ├── minimal_test.html        # Minimal test page
│   └── test.html                # Development test page
│
├── static/
│   ├── manifest.json            # PWA manifest
│   ├── sw.js                    # Service Worker (v4.0, cache strategies)
│   ├── cert.pem                 # Self-signed HTTPS cert
│   ├── key.pem                  # HTTPS private key
│   ├── vendor/
│   │   ├── react.production.min.js
│   │   ├── react-dom.production.min.js
│   │   └── babel.min.js         # Babel standalone for in-browser JSX
│   └── icons/
│       ├── icon.svg
│       └── icon-{72,96,128,144,152,192,384,512}.png
│
├── data/
│   ├── apex_trading.db          # SQLite database
│   ├── apex_trading.db-shm      # WAL shared memory
│   └── apex_trading.db-wal      # WAL journal
│
├── logs/
│   ├── apex_trading.log         # Main application log
│   └── dashboard.log            # Flask access log
│
└── docs/
    └── PROJECT_ARCHITECTURE.md # This file
```

---

## 3. Startup Sequence

```
1. User runs: python3 dashboard_v7.py
   (or: ./start_dashboard.sh)

2. dashboard_v7.py executes:
   a. sys.path.insert(0, ...) — make importable
   b. from apex_trading_bot_v7 import APEXTradingBot, config
   c. app = create_app(auto_start=False) → Flask app created
   d. if __name__ == '__main__': start_dashboard()

3. start_dashboard() [dashboard_v7.py:401]:
   a. Prints banner
   b. app.run(host=0.0.0.0, port=5001, use_reloader=False)
      → Starts Flask dev server with threading

4. If auto_start=True (default via config), start_bot() runs:
   a. init_bot() → APEXTradingBot() constructed

5. APEXTradingBot.__init__() [apex_trading_bot_v7.py:607]:
   a. config.ensure_directories() → ensure logs/ and data/ exist
   b. self.db = Database() → connects SQLite WAL, runs _init_db()
      → Creates 9 tables + 5 indexes if not exist
      → Auto-upgrades missing columns via ALTER TABLE
   c. self.settings = SettingsManager(db)
   d. self.settings.load_to_config() → loads runtime settings from DB
   e. self.broker = BrokerFactory.create() → PaperBroker by default
   f. self.market_data = MarketDataFactory.create() → YahooMarketData
   g. self.strategy = StrategyEngine(config.STRATEGY_MODE)
   h. self.risk = RiskManager(db)
   i. self.telegram = TelegramNotifier()
   j. self.order_tracker = OrderRateTracker(max_per_second=10)
   k. self._load_state() → restores scan_count, total_pnl from .json

6. start_bot() launches thread:
   bot_thread = threading.Thread(target=bot.run, daemon=True)

7. bot.run() enters main loop:
   while self.running:
     if MarketHours.is_market_open():
       self.scan_market()     → score + signal + maybe enter
       self.check_exits()     → SL/TP/trailing/market-close
       sleep(SCAN_INTERVAL)   → 300s default
     else:
       wait for next market open
```

---

## 4. Backend: Python Modules

### 4.1 apex_trading_bot_v7.py (1037 lines) — Main Orchestrator

This single file contains the **entire backend trading engine**. It is imported by `dashboard_v7.py`.

**Key contents:**
| Component | Lines | Description |
|---|---|---|
| `Indicators` | 54-191 | Static methods: ema, sma, rsi, macd_fast, bollinger, atr, adx, volume_ratio |
| `SettingsManager` | 198-258 | DB-backed key-value settings, syncs to config module |
| `StrategyEngine` | 264-412 | Weighted scoring: trend(25)+macd(20)+rsi(20)+volume(15)+adx(10)+atr(10) |
| `RiskManager` | 419-474 | can_trade(), stop_loss, target, trailing_stop |
| `TelegramNotifier` | 481-521 | Sends notifications via Telegram Bot API |
| `MarketHours` | 528-567 | IST-aware NSE hours + Gold 24/7 |
| `OrderRateTracker` | 574-597 | SEBI compliance: 10 orders/sec limit |
| `APEXTradingBot` | 604-1037 | Main loop: scan → entry → exit → reconcile → equity |

### 4.2 config.py (237 lines) — Configuration

Environment-variable driven, loads `.env` on import, provides `_env()` helper.
Exports: `ensure_directories()`. Constants: `VERSION = '7.1'`.

### 4.3 dashboard_v7.py (445 lines) — Flask Application

Creates Flask app with API routes, serves templates, PWA manifest & service worker.

### 4.4 brokers/__init__.py — Abstract Interface

Defines: `OrderRequest`, `OrderResponse`, `Position`, `Holding`, `AccountBalance` dataclasses. `BrokerInterface` ABC with 8 abstract methods.

### 4.5 brokers/factory.py — BrokerFactory

Factory pattern. Caches PaperBroker as singleton. Creates based on `config.BROKER`.

### 4.6 brokers/paper.py — PaperBroker

In-memory paper trading with 0.1% slippage simulation. Tracks positions dict. Thread-safe via `threading.Lock`.

### 4.7 brokers/zerodha.py — KiteBroker

Full Kite Connect integration: connect, place_order, modify_order, cancel_order, get_positions, get_holdings, get_balance, get_order_status, get_instruments, get_quote, start_websocket (KiteTicker).

### 4.8 brokers/angelone.py — AngelOneBroker

Angel SmartAPI: TOTP auth (pyotp), JWT token, instrument master caching, position/holdings/balance/order APIs.

### 4.9 market_data/__init__.py — Abstract Interface

Defines: `Quote`, `Candle` dataclasses. `MarketDataProvider` ABC with 4 abstract methods.

### 4.10 market_data/factory.py — MarketDataFactory

Singleton pattern. Creates Yahoo/Kite/Angel one based on `config.DATA_PROVIDER`.

### 4.11 market_data/yahoo.py — YahooMarketData

Free Yahoo Finance v8 API. In-memory cache (TTL=300s). Retry + 429 rate limit handling. `.NS` suffix auto-detection. Health check via RELIANCE quote.

### 4.12 market_data/kite.py — KiteMarketData

(Not read but referenced — uses Kite Connect for historical/quotes.)

### 4.13 market_data/angel.py — AngelOneMarketData

(Not read but referenced — uses Angel SmartAPI for data.)

### 4.14 utils/database.py (387 lines) — Database Layer

Thread-local SQLite connections. WAL mode. Auto-upgrade via PRAGMA table_info check. Creates 9 tables + 5 indexes. Provides typed query methods.

### 4.15 utils/logger.py — Logging

`setup_logging(name)` creates rotating file handler (10MB, 5 backups) + console. `get_logger(name)` returns child logger under `APEX.*`.

### 4.16 utils/retry.py — Resilience

- `CircuitBreaker`: CLOSED → OPEN (after threshold) → HALF_OPEN → CLOSED
- `RateLimiter`: Token bucket algorithm
- `@retry()`: Exponential backoff decorator, only retries transient errors

### 4.17 websocket/manager.py (255 lines) — WebSocket

`WebSocketManager` abstracts KiteTicker and raw websocket-client. Auto-reconnect with exponential backoff. Ping/pong. Thread-safe callbacks.

---

## 5. Database Schema

SQLite database: `data/apex_trading.db` (WAL mode)

### Tables (9)

| Table | Purpose | Key Columns |
|---|---|---|
| `trades` | All trade records | symbol, action, quantity, entry_price, exit_price, stop_loss, take_profit, pnl, pnl_percent, status, signal, regime, score, mode, entry_time, exit_time, notes, journal |
| `signals` | Scanned signal snapshots | symbol, signal, price, rsi, macd, adx, atr, volume_ratio, trend_score, macd_score, rsi_score, volume_score, adx_score, atr_score, total_score, regime, timestamp |
| `portfolio_snapshots` | Portfolio state over time | timestamp, total_value, cash, invested, pnl, pnl_percent, open_positions, trades_today |
| `pnl_history` | P&L time series | timestamp, pnl, cumulative_pnl |
| `equity_curve` | Equity + drawdown tracking | timestamp, equity, drawdown, peak_equity |
| `settings` | Runtime key-value config | key (UNIQUE), value, updated_at |
| `watchlists` | User-defined watchlists | name (UNIQUE), symbols (JSON), created_at |
| `trade_journal` | SEBI trade journal | trade_id, timestamp, event, details, emotion, lesson |
| `audit_log` | SEBI compliance audit | timestamp, event_type, symbol, order_id, action, quantity, price, status, details, broker |

### Indexes (5)

```
idx_trades_status    → trades(status)
idx_pnl_time         → pnl_history(timestamp)
idx_signals_time     → signals(timestamp)
idx_equity_time      → equity_curve(timestamp)
idx_audit_time       → audit_log(timestamp)
```

---

## 6. Broker Interface

### Abstract Base (brokers/__init__.py)

```python
class BrokerInterface(ABC):
    connect() → bool
    disconnect()
    place_order(order: OrderRequest) → OrderResponse
    modify_order(order_id, qty, price) → bool
    cancel_order(order_id) → bool
    get_positions() → List[Position]
    get_holdings() → List[Holding]
    get_balance() → AccountBalance
    get_order_status(order_id) → Dict
```

### Factory

```
BrokerFactory.create(broker_type) → BrokerInterface
  ├── 'paper'      → PaperBroker(initial_cash)     [CACHED SINGLETON]
  ├── 'zerodha'    → KiteBroker(api_key, secret, token)
  └── 'angelone'   → AngelOneBroker(api_key, client_code, password, totp)
```

### Paper Broker (Default)

- In-memory: `self._positions = {}`, `self.cash`
- Thread-safe via `threading.Lock`
- Simulates 0.1% slippage on fills
- Rejects orders with insufficient cash/positions
- `get_positions()`, `get_balance()`, `get_trade_log()`, `reset()`

### Zerodha Kite Broker

- Uses `kiteconnect` Python SDK
- REST API: `https://api.kite.trade`
- WebSocket: `KiteTicker`
- Full order management (place/modify/cancel/status)
- Product mapping: MIS/CNC/NRML/BO/CO/AMO

### Angel One Broker

- Uses Angel SmartAPI REST: `https://apiconnect.angelone.in/rest/secure/angelbroking`
- Auth: Client code + password + TOTP (pyotp)
- JWT token-based sessions
- Instrument master cached in memory
- Password cleared from memory after auth

---

## 7. Market Data Providers

### Abstract Base (market_data/__init__.py)

```python
class MarketDataProvider(ABC):
    connect() → bool
    get_quote(symbol) → Optional[Quote]
    get_historical(symbol, interval, period) → List[Candle]
    get_multiple_quotes(symbols) → Dict[str, Quote]
    health_check() → bool
```

### Factory

```
MarketDataFactory.create(provider_type) → MarketDataProvider [SINGLETON]
  ├── 'yahoo'     → YahooMarketData(cache_ttl=300)
  ├── 'kite'      → KiteMarketData(api_key, access_token)
  └── 'angelone'  → AngelOneMarketData(...)
```

### Yahoo Finance (Default)

- Endpoint: `https://query1.finance.yahoo.com/v8/finance/chart`
- No API key required
- Rate limiter: 3 requests/second (token bucket)
- In-memory cache: 300s TTL
- Auto-suffixes `.NS` for NSE stocks
- Health check: test RELIANCE quote
- Retry: 2 attempts with backoff on 429

---

## 8. Trading Engine / Strategy

### Indicators (v7 Python backend)

| Indicator | Method | Period | Range |
|---|---|---|---|
| EMA | `ema(data, period)` | configurable | float[] |
| SMA | `sma(data, period)` | configurable | float |
| RSI | `rsi(closes, period)` | 14 | 0-100 |
| MACD | `macd_fast(closes, fast, slow, signal)` | 12,26,9 | (macd_line, signal_line, histogram) |
| Bollinger | `bollinger(closes, period, std_dev)` | 20, 2 | (lower, middle, upper) |
| ATR | `atr(candles, period)` | 14 | float |
| ADX | `adx(candles, period)` | 14 | 0-100 |
| Volume Ratio | `volume_ratio(volumes, period)` | 20 | float |

### Strategy Weighted Scoring

| Factor | Max Points |
|---|---|
| Trend (EMA12/EMA26/price alignment) | 25 |
| MACD (line vs signal + histogram) | 20 |
| RSI (zone-based) | 20 |
| Volume (vs MA ratio) | 15 |
| ADX (trend strength) | 10 |
| ATR (optimal volatility) | 10 |
| **Total** | **100** |

### Strategy Modes

| Mode | Entry Threshold | Risk Multiplier |
|---|---|---|
| Conservative | 80 | 0.7x |
| Balanced (default) | 70 | 1.0x |
| Aggressive | 65 | 1.3x |

### Position Sizing

```
risk_amount = capital × (risk_pct × mode_mult / 100)
stop_distance = entry_price - stop_loss_price
qty = floor(risk_amount / stop_distance)
```

### Order Entry Conditions

1. Score ≥ mode threshold (default 70)
2. `risk.can_trade()` passes (daily limit, open positions, drawdown)
3. `order_tracker.can_order()` (SEBI 10/sec)
4. Price > 0
5. Calculated quantity > 0

### Exit Conditions

1. Current price ≤ stop_loss
2. Current price ≥ take_profit
3. Trailing stop triggered (price drops 3% from entry for BUY)
4. Market closed (per MarketHours)

---

## 9. Risk Manager

**Limits checked per trade:**
- Max trades per day: 5 (configurable)
- Max open positions: 3
- Max single position: 20% of capital
- Max daily drawdown: 5%
- Max weekly drawdown: 10%

**Stop Loss:** `entry_price × (1 - STOP_LOSS_PERCENT/100)` = 5% default

**Take Profit:** `entry_price + (entry - SL) × MIN_REWARD_RISK_RATIO` = 1.5 R:R

**Trailing Stop:** Triggers at 3% below entry (configurable via `TRAILING_STOP_ENABLED`)

---

## 10. API Endpoints (Flask)

### Core Endpoints

| Route | Method | Description |
|---|---|---|
| `/` | GET | Serve React SPA (dashboard.html) |
| `/api/data` | GET | Full dashboard snapshot |
| `/api/start` | POST | Start bot engine |
| `/api/stop` | POST | Stop bot engine |
| `/api/scan` | POST | Trigger manual market scan |

### Settings

| Route | Method | Description |
|---|---|---|
| `/api/settings` | GET | Get all settings |
| `/api/settings` | POST | Update settings (validated) |

### Watchlists

| Route | Method | Description |
|---|---|---|
| `/api/watchlists` | GET | Get all watchlists |
| `/api/watchlists` | POST | Save a watchlist |
| `/api/watchlists/switch` | POST | Switch active watchlist |

### Journal

| Route | Method | Description |
|---|---|---|
| `/api/journal` | GET | Get journal entries |
| `/api/journal` | POST | Add journal entry |

### Market & PWA

| Route | Method | Description |
|---|---|---|
| `/api/market-status` | GET | Market open/close status |
| `/api/pwa-status` | GET | PWA metadata |
| `/static/manifest.json` | GET | Web app manifest |
| `/static/sw.js` | GET | Service Worker |
| `/js/<filename>` | GET | JS engine modules |
| `/minimal` | GET | Minimal test page |
| `/standalone` | GET | Offline standalone page |

### Validated Settings

| Key | Type | Range |
|---|---|---|
| risk_percent | float | 0.1 - 10.0 |
| max_trades | int | 1 - 50 |
| max_positions | int | 1 - 20 |
| strategy_mode | enum | Conservative/Balanced/Aggressive |
| scan_interval | int | 30 - 3600 |
| auto_start | bool | [True, False] |
| trailing_stop | bool | [True, False] |

---

## 11. Frontend: React SPA

### Architecture

- **Framework:** React 18 + Babel standalone (no build step at runtime)
- **Style:** Inline CSS (TradingView dark theme, `#07090f`)
- **State:** ES modules with `window.APEX` namespace
- **Build:** Node.js transpiles JSX → JS at dev time via `js/build_components.js`
- **Loading:** Browser loads compiled JS modules sequentially (no bundler)

### Components (React)

| Component | File | Tab/Purpose |
|---|---|---|
| App | App.jsx | Root container, tab navigation |
| Dashboard | Dashboard.jsx | Main view: equity curve, positions, stats |
| Watchlist | Watchlist.jsx | Live watchlist with prices & signals |
| Signals | Signals.jsx | Ranked signal scores |
| Trades | Trades.jsx | Open + closed trade history |
| Charts | Charts.jsx | Equity curve + P&L charts (Canvas) |
| Settings | Settings.jsx | Configurable parameters |
| Analytics | Analytics.jsx | Performance metrics visualization |
| Commodities | Commodities.jsx | Gold, silver, crude, MCX metals |
| UI | UI.jsx | Shared UI primitives |

### Browser Load Order

```
dashboard.html
  └── loads vendor:
        react.production.min.js
        react-dom.production.min.js
        babel.min.js
  └── loads compiled components (10 files):
        App.js → Dashboard.js → Watchlist.js → Signals.js → Trades.js
        Settings.js → Charts.js → Analytics.js → Commodities.js → UI.js
  └── loads engine modules:
        loader.js
        r2 (rounding) assigned from helpers.js
        SignalEngine (signal.js)
        RiskManager (risk.js)
        OrderManager (order.js)
        PositionManager (position.js)
        TradeJournal (journal.js)
        PerformanceEngine (performance.js)
        MarketDataEngine (marketData.js)
        PortfolioEngine (portfolio.js)
        ExecutionEngine (execution.js)
  └── loads broker + risk:
        broker.js (PaperBroker stub)
        risk.js (legacy global risk functions)
  └── loads utils:
        constants.js (NIFTY50, BANKNIFTY, COMMODITIES, COLORS)
        helpers.js (formatINR, r2, genPrice)
        format.js (duplicate formatINR/formatPct)
        indicators.js (legacy wrapper)
        api.js (fetch API client for /api/*)
```

### API Client (services/api.js)

```javascript
APEX.api = {
  fetchData()       → GET /api/data
  startBot()        → POST /api/start
  stopBot()         → POST /api/stop
  triggerScan()     → POST /api/scan
  getSettings()     → GET /api/settings
  saveSettings(s)   → POST /api/settings
  getJournal()      → GET /api/journal
  addJournal(e)     → POST /api/journal
  getMarketStatus() → GET /api/market-status
  getWatchlists()   → GET /api/watchlists
  saveWatchlist(n,s)→ POST /api/watchlists
  switchWatchlist(n)→ POST /api/watchlists/switch
}
```

---

## 12. JS Module Dependency Graph

```
window.APEX (namespace)
│
├── CORE ENGINES (vanilla JS, no React)
│   ├── SignalEngine         ← depends on: r2 (helpers.js)
│   │   ├── calcEMA
│   │   ├── calcRSI
│   │   ├── calcMACD         ← calls calcEMA
│   │   ├── calcATR
│   │   ├── calcBB           ← Bollinger
│   │   ├── scoreCandles     ← orchestrates all indicators + scoring
│   │   └── generateSignals   ← iterates symbols, calls scoreCandles
│   │
│   ├── ExecutionEngine      ← depends on: signalEngine, riskManager, orderManager
│   │   ├── processTick       ← generates signals, checks exits, processes entries
│   │   ├── _checkExits       ← SL/TP check per position
│   │   ├── _processEntries   ← picks best BUY, validates, sizes
│   │   └── applyToPortfolio  ← mutates portfolio state, logs trades
│   │
│   ├── RiskManager          ← standalone (config from constants)
│   │   ├── canOpenPosition
│   │   ├── checkDrawdown
│   │   ├── shouldExit
│   │   ├── calcPositionSize
│   │   └── validateTrade
│   │
│   ├── PortfolioEngine      ← depends on: signalEngine, executionEngine, positionManager
│   │   ├── init              ← creates initial portfolio state
│   │   ├── scan              ← full scan cycle: signal→execute→update equity
│   │   └── updateEquityCurve
│   │
│   ├── PositionManager      ← depends on: r2
│   │   ├── getOpenPositions
│   │   ├── getUnrealizedPnl
│   │   ├── getTotalUnrealizedPnl
│   │   ├── getEquity
│   │   └── getPositionSummary
│   │
│   ├── OrderManager         ← depends on: riskManager, r2
│   │   ├── _genId
│   │   ├── createOrder
│   │   ├── execute           ← validates via riskManager
│   │   └── createExitOrder
│   │
│   ├── TradeJournal         ← standalone
│   │   ├── addEntry
│   │   ├── getForTrade
│   │   ├── getByType
│   │   └── getSummary
│   │
│   ├── PerformanceEngine    ← standalone (operates on portfolio state)
│   │   ├── getWinRate
│   │   ├── getProfitFactor
│   │   ├── getSharpeRatio    ← annualized, sqrt(252)
│   │   ├── getMaxDrawdown
│   │   ├── getAvgWinLoss
│   │   └── getScoreDistribution
│   │
│   └── MarketDataEngine     ← depends on: r2, genPrice
│       ├── generateCandles   ← deterministic pseudo-random (sin/cos)
│       ├── initCandles
│       ├── tick              ← updates prices with small random walk
│       ├── tickCommodities
│       ├── tickGlobal
│       └── initCommodityPrices
│
├── BROKER LAYER
│   ├── PaperBroker           ← standalone
│   │   ├── placeOrder        ← instant fill, updates positions/cash
│   │   ├── getPositions
│   │   └── getBalance
│   ├── KiteBroker            ← stub (not yet connected)
│   └── createBroker()        ← factory function
│
├── RISK UTILITIES (legacy)
│   ├── canTrade()            ← delegates to positions count
│   ├── checkDrawdown()
│   ├── shouldExit()
│   ├── calcPositionSize()
│   ├── calcStopLoss()
│   └── calcTarget()
│
├── UTILITIES
│   ├── r2(n)                 ← Math.round(n * 100) / 100
│   ├── formatINR(n)          ← "₹X.XXCr" / "₹X.XXL" / "₹X.XXK"
│   ├── formatPct(n)          ← "+X.XX%"
│   ├── genPrice(base,seed)   ← deterministic pseudo-random
│   └── COLORS, NIFTY50, BANKNIFTY, COMMODITIES, TABS
│
└── API SERVICE
    └── apiCall(endpoint)     → fetch wrapper, JSON-only
        ├── fetchData()
        ├── startBot/stopBot/triggerScan()
        ├── getSettings/saveSettings()
        ├── getJournal/addJournal()
        ├── getMarketStatus()
        └── getWatchlists/saveWatchlist/switchWatchlist()
```

---

## 13. Configuration

### Environment Variables (.env.example → config.py)

| Variable | Default | Purpose |
|---|---|---|
| `APEX_TRADING_MODE` | `paper_live_data` | Trading mode identifier |
| `APEX_BROKER` | `paper` | Broker selection |
| `APEX_DATA_PROVIDER` | `yahoo` | Data source |
| `APEX_CAPITAL` | `10000000` | Virtual capital (₹1 Cr) |
| `APEX_RISK_PERCENT` | `2.0` | Risk per trade % |
| `APEX_MAX_TRADES_PER_DAY` | `5` | Daily trade limit |
| `APEX_MAX_OPEN_POSITIONS` | `3` | Concurrent positions |
| `APEX_MAX_DAILY_DRAWDOWN` | `5.0` | Max daily loss % |
| `APEX_STRATEGY_MODE` | `Balanced` | Conservative/Balanced/Aggressive |
| `APEX_SCAN_INTERVAL` | `300` | Seconds between scans |
| `APEX_STOP_LOSS_PERCENT` | `5.0` | SL distance |
| `APEX_TRADING_START` | `09:15` | NSE open (IST) |
| `APEX_TRADING_END` | `15:30` | NSE close (IST) |
| `APEX_SQUARE_OFF_TIME` | `15:15` | Position square-off |
| `APEX_DEFAULT_WATCHLIST` | `Nifty 50` | Active watchlist |
| `ZERODHA_API_KEY` | `` | Zerodha Kite API key |
| `ZERODHA_API_SECRET` | `` | Zerodha Kite secret |
| `ZERODHA_ACCESS_TOKEN` | `` | Zerodha session token |
| `ANGELONE_API_KEY` | `` | Angel One API key |
| `ANGELONE_CLIENT_CODE` | `` | Angel One client ID |
| `ANGELONE_PASSWORD` | `` | Angel One password |
| `ANGELONE_TOTP_SECRET` | `` | TOTP for Angel auth |
| `TELEGRAM_BOT_TOKEN` | `` | Telegram notification bot |
| `TELEGRAM_CHAT_ID` | `` | Telegram chat for alerts |
| `APEX_DASHBOARD_PORT` | `5001` | Flask server port |
| `APEX_LOG_LEVEL` | `INFO` | Logging level |
| `APEX_MAX_RETRIES` | `3` | Max API retry attempts |
| `APEX_RATE_LIMIT_PER_SEC` | `3` | API rate limit |
| `APEX_CB_THRESHOLD` | `5` | Circuit breaker threshold |
| `APEX_CB_TIMEOUT` | `60` | CB recovery timeout (sec) |
| `APEX_AUTO_START` | `true` | Auto-start bot on server boot |

### Watchlists (config.py)

| List Name | Symbols |
|---|---|
| Nifty 50 | 30 stocks (RELIANCE, TCS, HDFCBANK, INFY, ICICIBANK, etc.) |
| Bank Nifty | 14 banks (HDFCBANK, ICICIBANK, KOTAKBANK, AXISBANK, SBIN, etc.) |
| Gold & Commodities | XAUUSD=X, GC=F, SI=F, CL=F, NG=F, MCX variants |
| Custom | User-defined (saved to DB) |

### Index & Gold Symbols

```python
INDEX_SYMBOLS = ["NIFTY", "BANKNIFTY", "GOLD"]
GOLD_SYMBOLS = ["XAUUSD=X", "GC=F", "MCX_GOLD"]
```

---

## 14. Resilience Layer

### Circuit Breaker (utils/retry.py)

```
States: CLOSED → OPEN → HALF_OPEN → CLOSED
Threshold: 5 consecutive failures
Timeout: 60 seconds to HALF_OPEN
Thread-safe: threading.Lock
```

### Rate Limiter (utils/retry.py)

```
Algorithm: Token bucket
Default: 3 tokens/second (Yahoo Finance safe)
Refill: monotonic time-based
```

### @retry Decorator (utils/retry.py)

```
Transient errors retried: ConnectionError, TimeoutError, OSError
Non-retried: KeyboardInterrupt, ValueError, TypeError, AttributeError, KeyError
Backoff: exponential, base=1s, max=30s
```

### Database Resilience

```
WAL journaling mode (concurrent reads + single writer)
busy_timeout=5000 (5s wait before SQLITE_BUSY)
Thread-local connections (one per thread)
PRAGMA foreign_keys=ON (referential integrity)
Auto-upgrade: checks PRAGMA table_info, ALTERs missing columns
Atomic state writes: write temp + os.replace
```

### Crash Recovery

```
State file: data/apex_state.json (atomic write)
On startup: APEXTradingBot._load_state() restores scan_count, total_pnl, watchlist
On init: recover_orphaned_trades() finds OPEN trades in DB, logs to audit
```

---

## 15. Static Assets & PWA

### Manifest (static/manifest.json)

- Name: "APEX Trading Terminal"
- Short name: "APEX"
- Theme: `#0a0e17`
- Display: standalone
- Orientation: any
- Icons: 72px to 512px (PNG), SVG vector

### Service Worker (static/sw.js, v4.0)

| Strategy | Target |
|---|---|
| Network-first | /api/* calls |
| Cache-first | /static/* assets |
| Stale-while-revalidate | Main page (/, *.html) |
| Offline fallback | Custom offline page with retry button |

Precached: `/`, `/static/manifest.json`, `/static/sw.js`

### Dashboard SW (inline in dashboard_v7.py, v7.2)

Separate from static/sw.js — served dynamically via `/static/sw.js` route.
Caches: manifest, icons, React vendor files.

### HTTPS Certificate

```
static/cert.pem  — Self-signed X.509 (365 days)
static/key.pem   — RSA 2048-bit private key
```

### Build Pipeline (js/build_components.js)

```
Input:  js/components/*.jsx (React JSX + ES module imports)
Tool:   Node.js + Babel standalone (automatic runtime)
Output: js/components_compiled/*.js (browser-ready)
Transformations:
  1. Strip import statements
  2. Babel transform with automatic JSX runtime
  3. Remove ES module imports of react/jsx-runtime
  4. Replace _jsx(_jsxs,_jsxDEV) → window.React.createElement
```

---

## Summary: Architecture Principles

1. **Factory Pattern** — Brokers and data providers use factories with singleton caching
2. **Abstract Interfaces** — BrokerInterface and MarketDataProvider ABCs enforce contracts
3. **Default Safety** — Paper trading is the default; no accidental live orders
4. **Thread Safety** — All shared state uses threading.Lock; DB uses thread-local connections
5. **WAL Mode** — SQLite WAL for concurrent performance
6. **Atomic Writes** — State file uses write-temp-then-rename pattern
7. **Resilience** — Circuit breaker + rate limiter + retry + crash recovery
8. **Zero Network Dependency** — All JS/CSS/vendor served locally (no CDN)
9. **Mobile-First** — PWA, HTTPS, dark theme, responsive
10. **SEBI Compliant** — Audit trail, order rate limiting (10/sec), IST timezone
