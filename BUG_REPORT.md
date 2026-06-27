# APEX Trading Bot v7.1 — BUG REPORT

**Date:** 2026-06-26  
**Status:** All bugs FIXED

---

## Bugs Found and Fixed

### CRITICAL Severity

| # | Bug | File | Line | Fix |
|---|-----|------|------|-----|
| 1 | `os.makedirs` at import time prevents testing | config.py | 222-223 | Moved to `ensure_directories()` explicit call |
| 2 | `APEX_BROKER` env var defined but `BROKER` used | config.py | 55 | Fixed: `BROKER = _env('APEX_BROKER', ...)` |
| 3 | Database not thread-safe (race conditions) | apex_trading_bot_v7.py | 61-374 | Extracted to `utils/database.py` with WAL mode + thread-local connections |
| 4 | MACD O(n²) — recalculates EMA for each index | apex_trading_bot_v7.py | 483-496 | Replaced with `ema_series()` O(n) + single EMA for signal |
| 5 | Position size ignores actual stop-loss price | apex_trading_bot_v7.py | 699-707 | Added `stop_loss_price` parameter |
| 6 | Order rejection/error not handled in live mode | apex_trading_bot_v7.py | 992 | Added REJECTED/ERROR status handling |
| 7 | AngelOne `_get_symbol_token` uses wrong endpoint | brokers/angelone.py | 329-343 | Pre-loads instrument master at connect() |
| 8 | `timedelta` not imported in database module | utils/database.py | 7 | Added `timedelta` to import |
| 9 | `get_trade_stats` returns Row with total=0 instead of None | utils/database.py | 257-268 | Added `total == 0` check |

### HIGH Severity

| # | Bug | File | Line | Fix |
|---|-----|------|------|-----|
| 10 | Stop-loss hardcoded to 5% | apex_trading_bot_v7.py | 732-735 | Added `STOP_LOSS_PERCENT` config + `calculate_stop_loss()` |
| 11 | Password stored in memory after auth | brokers/angelone.py | 37-38 | Cleared `_password` after successful connect |
| 12 | No SEBI order rate tracking | apex_trading_bot_v7.py | N/A | Added `OrderRateTracker` class |
| 13 | No SEBI audit trail | apex_trading_bot_v7.py | N/A | Added `audit_log` table + entries |
| 14 | MarketHours uses local time (UTC on Termux) | apex_trading_bot_v7.py | 801-840 | Added `IST` timezone + `now_ist()` |
| 15 | Bot auto-starts at import time in dashboard | dashboard_v7.py | 388 | `create_app(auto_start=False)` |
| 16 | Retry catches all exceptions including ValueError | utils/retry.py | 116-146 | Only retries transient errors, NON_RETRYABLE tuple |

### MEDIUM Severity

| # | Bug | File | Line | Fix |
|---|-----|------|------|-----|
| 17 | WebSocket `url` param unused in Kite path | websocket/manager.py | 61 | Removed dead param, explicit `api_key`/`access_token` |
| 18 | PaperBroker not thread-safe | brokers/paper.py | 4-21 | Added `threading.Lock` around `_positions` and `cash` |
| 19 | `PRAGMA table_info` called per-column | apex_trading_bot_v7.py | 183-199 | Batch upgrade with set comparison |
| 20 | `.env.example` had placeholder typos | .env.example | N/A | Fixed all examples |

### LOW Severity

| # | Bug | File | Line | Fix |
|---|-----|------|------|-----|
| 21 | `profit_factor` crashes when losers=0 | apex_trading_bot_v7.py | 870 | Added null-safe check |
| 22 | `win_rate` crashes when stats=None | apex_trading_bot_v7.py | 866 | Added null-safe check |

---

## Remaining Known Limitations

| # | Description | Impact | Mitigation |
|---|-------------|--------|------------|
| 1 | Yahoo Finance API may return 404 for some symbols | Medium | Graceful fallback, signals skipped |
| 2 | No position reconciliation (paper vs DB) | Low | Paper broker is source of truth |
| 3 | WebSocket raw connection not tested with live broker | Low | Kite path tested, raw is fallback |
| 4 | AngelOne balance always returns 0 cash | Low | Angel One API limitation |

---

## Verification Status

All 22 bugs have been FIXED and VERIFIED through automated tests.
