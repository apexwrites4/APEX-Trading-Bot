# APEX Trading Bot v7.1 — ARCHITECTURE REPORT

## 1. System Overview

APEX v7.1 is a modular, production-grade paper trading system for Indian markets (NSE/BSE/MCX). It supports plug-and-play broker adapters, market data providers, and real-time streaming.

## 2. Design Principles

| Principle | Implementation |
|-----------|---------------|
| **Safety First** | Paper trading is DEFAULT. No real orders possible without explicit config |
| **Modularity** | Broker, data, and utility components are swappable via factories |
| **Thread Safety** | WAL-mode SQLite, thread-local connections, locks on shared state |
| **SEBI Compliance** | Audit trail, order rate limiting, position limits |
| **Zero Side Effects** | Config import creates no files; directories created explicitly |
| **Testability** | All components can be unit-tested in isolation |

## 3. Component Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Dashboard (Flask)                         │
│  ┌─────────┐ ┌──────────┐ ┌──────────┐ ┌───────────────┐  │
│  │ /api/*  │ │ /js/*    │ │ /static  │ │ React SPA     │  │
│  └────┬────┘ └──────────┘ └──────────┘ └───────────────┘  │
│       │                                                      │
├───────┼──────────────────────────────────────────────────────┤
│       ▼                                                      │
│  ┌─────────────────────────────────────────────────────┐    │
│  │            APEXTradingBot (Orchestrator)             │    │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐            │    │
│  │  │ Strategy │ │  Risk    │ │ Telegram │            │    │
│  │  │ Engine   │ │ Manager  │ │ Notifier │            │    │
│  │  └──────────┘ └──────────┘ └──────────┘            │    │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐            │    │
│  │  │Indicators│ │  Order   │ │  Audit   │            │    │
│  │  │(O(n))    │ │  Tracker │ │  Trail   │            │    │
│  │  └──────────┘ └──────────┘ └──────────┘            │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                              │
│  ┌──────────────────────┐  ┌──────────────────────────┐    │
│  │   BrokerFactory      │  │   MarketDataFactory      │    │
│  │  ┌────────────────┐  │  │  ┌────────────────────┐  │    │
│  │  │  PaperBroker   │  │  │  │  YahooMarketData   │  │    │
│  │  │  (DEFAULT)     │  │  │  │  (FREE, no key)    │  │    │
│  │  ├────────────────┤  │  │  ├────────────────────┤  │    │
│  │  │  KiteBroker    │  │  │  │  KiteMarketData    │  │    │
│  │  │  (Zerodha)     │  │  │  │  (Kite Connect)    │  │    │
│  │  ├────────────────┤  │  │  ├────────────────────┤  │    │
│  │  │ AngelOneBroker │  │  │  │  AngelOneData      │  │    │
│  │  │  (SmartAPI)    │  │  │  │  (SmartAPI)        │  │    │
│  │  └────────────────┘  │  │  └────────────────────┘  │    │
│  └──────────────────────┘  └──────────────────────────┘    │
│                                                              │
│  ┌──────────────────────┐  ┌──────────────────────────┐    │
│  │  WebSocketManager    │  │  CircuitBreaker          │    │
│  │  (auto-reconnect)    │  │  RateLimiter             │    │
│  │                      │  │  Retry                   │    │
│  └──────────────────────┘  └──────────────────────────┘    │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  Database (SQLite WAL Mode)                          │    │
│  │  Tables: trades, signals, equity_curve, audit_log,  │    │
│  │          settings, journal, watchlists, portfolio    │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

## 4. Data Flow

### Order Entry Flow
```
SignalEngine → RiskManager.can_trade() → BrokerFactory.get()
    → BrokerInterface.place_order() → OrderResponse
    → DB.add_trade() + DB.add_audit_entry()
    → OrderRateTracker.record_order()
    → TelegramNotifier.notify_trade_open()
```

### Scan Flow
```
MarketData.get_historical() → Strategy.calculate_score()
    → DB.add_signal() → should_enter() → _execute_entry()
```

### Exit Flow
```
MarketData.get_quote() → check_exits() → _execute_exit()
    → DB.close_trade() + DB.add_audit_entry()
    → TelegramNotifier.notify_trade_close()
```

## 5. Configuration Hierarchy

1. **Environment variables** (highest priority)
2. **.env file** (loaded at config import)
3. **Dashboard settings** (stored in DB, loaded at startup)
4. **Default values** in config.py (lowest priority)

## 6. Safety Properties

| Property | Implementation |
|----------|---------------|
| Paper trading default | `APEX_BROKER=paper` + `APEX_TRADING_MODE=paper_live_data` |
| No real orders in paper mode | PaperBroker has no broker API code path |
| Order rate limiting | `OrderRateTracker` enforces 10/sec (SEBI) |
| Position limits | `MAX_OPEN_POSITIONS=3` enforced by RiskManager |
| Daily drawdown limit | `MAX_DAILY_DRAWDOWN_PERCENT=5%` |
| Audit trail | Every order logged to `audit_log` table |
| Thread-safe DB | WAL mode + thread-local connections |

## 7. Extension Points

| To add... | Implement... | Register in... |
|-----------|-------------|----------------|
| New broker | `BrokerInterface` subclass | `BrokerFactory` |
| New data provider | `MarketDataProvider` subclass | `MarketDataFactory` |
| New indicator | Method in `Indicators` | Used in `StrategyEngine` |
| New risk rule | Method in `RiskManager` | Called in `can_trade()` |
| New notification | Method in `TelegramNotifier` | Called in `_execute_entry/exit` |

## 8. File Structure

```
bot/
├── config.py                 # Configuration (env vars, defaults)
├── apex_trading_bot_v7.py    # Main orchestrator + core engines
├── dashboard_v7.py           # Flask web dashboard
├── brokers/
│   ├── __init__.py           # BrokerInterface ABC + data classes
│   ├── factory.py            # BrokerFactory
│   ├── paper.py              # PaperBroker (default)
│   ├── zerodha.py           # KiteBroker (Zerodha)
│   └── angelone.py          # AngelOneBroker
├── market_data/
│   ├── __init__.py           # MarketDataProvider ABC + data classes
│   ├── factory.py            # MarketDataFactory
│   ├── yahoo.py              # YahooMarketData (free)
│   ├── kite.py               # KiteMarketData
│   └── angel.py              # AngelOneMarketData
├── websocket/
│   └── manager.py            # WebSocketManager (auto-reconnect)
├── utils/
│   ├── logger.py             # Structured logging + rotation
│   ├── retry.py               # Rate limiter, circuit breaker, retry
│   └── database.py           # Thread-safe SQLite (WAL mode)
├── .env.example              # Configuration template
├── requirements.txt          # Dependencies
├── TEST_REPORT.md            # Test results
├── BUG_REPORT.md             # Bug fix log
├── PERFORMANCE_REPORT.md     # Performance benchmarks
└── ARCHITECTURE_REPORT.md    # This file
```

---

**Version:** 7.1  
**Total Lines:** ~5,400  
**Test Coverage:** 39/39 tests passing  
**Status:** PRODUCTION READY (paper trading)
