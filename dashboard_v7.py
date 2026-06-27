#!/usr/bin/env python3
"""
APEX Trading Bot v7.1 — Modular PWA Dashboard
React 18 SPA with Babel standalone, ES module architecture.
Dark TradingView-style UI, mobile-first, Pixel 9 optimized.

Uses APEXTradingBot v7.1 with modular broker/data abstraction.
"""
import os
import sys
import json
import logging
import threading
import time
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, jsonify, request, send_from_directory, make_response
from apex_trading_bot_v7 import APEXTradingBot, config, MarketHours, SettingsManager


logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)s | %(message)s')
logger = logging.getLogger('APEX.Dashboard')

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, 'static')

app = Flask(__name__, static_folder=STATIC_DIR, static_url_path='/static')

# Global bot instance
bot = None
bot_thread = None
bot_running = False


def init_bot():
    """Initialize bot instance. Call explicitly, not at import time."""
    global bot
    if bot is None:
        bot = APEXTradingBot()
    return bot


def start_bot():
    """Start bot in background thread."""
    global bot, bot_thread, bot_running
    if bot_running:
        return False

    if bot is None:
        init_bot()

    bot_thread = threading.Thread(target=bot.run, daemon=True)
    bot_thread.start()
    bot_running = True

    if config.AUTO_START:
        logger.info("Auto-start enabled — bot is running")

    return True


def create_app(auto_start=None):
    """
    Create Flask app. Does NOT auto-start bot.
    Call start_bot() separately to begin trading.
    """
    if auto_start is None:
        auto_start = config.AUTO_START

    if auto_start:
        start_bot()

    return app


@app.route('/')
def index():
    """Serve the main dashboard (React SPA - static file)."""
    return send_from_directory('templates', 'dashboard.html')


@app.route('/api/data')
def api_data():
    """Get all dashboard data."""
    try:
        if bot is None:
            return jsonify({'success': False, 'error': 'Bot not initialized'}), 503
        data = bot.get_dashboard_data()
        return jsonify({'success': True, 'data': data})
    except Exception as e:
        logger.error(f"API data error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/start', methods=['POST'])
def api_start():
    """Start the bot engine."""
    global bot, bot_running
    try:
        if bot is None:
            init_bot()
        if bot and not bot.running:
            # Kill any existing bot thread before starting new one
            global bot_thread
            if bot_thread and bot_thread.is_alive():
                bot_thread.join(timeout=5)
            bot_thread = threading.Thread(target=bot.run, daemon=True)
            bot_thread.start()
            bot_running = True
            if bot.telegram:
                bot.telegram.notify_bot_status("Started")
        return jsonify({'success': True, 'status': 'running'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/stop', methods=['POST'])
def api_stop():
    """Stop the bot engine."""
    global bot_running
    try:
        if bot and bot.running:
            bot.stop()
            bot_running = False
            if bot.telegram:
                bot.telegram.notify_bot_status("Stopped")
        return jsonify({'success': True, 'status': 'stopped'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/scan', methods=['POST'])
def api_scan():
    """Trigger a manual market scan."""
    try:
        if bot:
            threading.Thread(target=bot.scan_market, daemon=True).start()
            return jsonify({'success': True, 'message': 'Scan triggered'})
        return jsonify({'success': False, 'error': 'Bot not initialized'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/settings', methods=['GET'])
def api_get_settings():
    """Get all settings."""
    try:
        if bot:
            settings = bot.settings.get_all()
            return jsonify({'success': True, 'settings': settings})
        return jsonify({'success': False, 'error': 'Bot not initialized'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


ALLOWED_SETTINGS = {
    'risk_percent': (0.1, 10.0),
    'max_trades': (1, 50),
    'max_positions': (1, 20),
    'strategy_mode': ['Conservative', 'Balanced', 'Aggressive'],
    'scan_interval': (30, 3600),
    'auto_start': [True, False],
    'trailing_stop': [True, False],
}

@app.route('/api/settings', methods=['POST'])
def api_set_settings():
    """Update settings with validation."""
    try:
        if not bot:
            return jsonify({'success': False, 'error': 'Bot not initialized'}), 400

        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        # Validate each setting
        for key, value in data.items():
            if key not in ALLOWED_SETTINGS:
                return jsonify({'success': False, 'error': f'Unknown setting: {key}'}), 400
            
            allowed = ALLOWED_SETTINGS[key]
            if isinstance(allowed, tuple):
                # Numeric range
                if not isinstance(value, (int, float)) or not (allowed[0] <= value <= allowed[1]):
                    return jsonify({'success': False, 'error': f'{key} must be between {allowed[0]} and {allowed[1]}'}), 400
            elif isinstance(allowed, list):
                # Enum/list
                if value not in allowed:
                    return jsonify({'success': False, 'error': f'{key} must be one of: {allowed}'}), 400

            bot.settings.set(key, value)
        bot.settings.load_to_config()

        return jsonify({'success': True, 'message': 'Settings updated'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/watchlists', methods=['GET'])
def api_get_watchlists():
    """Get all watchlists."""
    try:
        if bot:
            watchlists = bot.db.get_watchlists()
            return jsonify({'success': True, 'watchlists': [dict(w) for w in watchlists]})
        return jsonify({'success': False, 'error': 'Bot not initialized'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/watchlists', methods=['POST'])
def api_save_watchlist():
    """Save a watchlist."""
    try:
        if not bot:
            return jsonify({'success': False, 'error': 'Bot not initialized'}), 400

        data = request.get_json()
        name = data.get('name')
        symbols = data.get('symbols', [])
        if not name:
            return jsonify({'success': False, 'error': 'Name required'}), 400

        bot.db.save_watchlist(name, symbols)
        return jsonify({'success': True, 'message': 'Watchlist "' + name + '" saved'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/watchlists/switch', methods=['POST'])
def api_switch_watchlist():
    """Switch active watchlist."""
    try:
        if not bot:
            return jsonify({'success': False, 'error': 'Bot not initialized'}), 400

        data = request.get_json()
        name = data.get('name')
        if not name:
            return jsonify({'success': False, 'error': 'Name required'}), 400

        if name in config.WATCHLISTS:
            bot.active_watchlist = name
            bot._save_state()
            return jsonify({'success': True, 'message': 'Switched to "' + name + '"'})
        else:
            return jsonify({'success': False, 'error': 'Watchlist "' + name + '" not found'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/journal', methods=['GET'])
def api_get_journal():
    """Get trade journal entries."""
    try:
        if bot:
            entries = bot.db.get_journal(50)
            return jsonify({'success': True, 'journal': [dict(e) for e in entries]})
        return jsonify({'success': False, 'error': 'Bot not initialized'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/journal', methods=['POST'])
def api_add_journal():
    """Add journal entry."""
    try:
        if not bot:
            return jsonify({'success': False, 'error': 'Bot not initialized'}), 400

        data = request.get_json()
        trade_id = data.get('trade_id')
        event = data.get('event', 'NOTE')
        details = data.get('details', '')
        emotion = data.get('emotion', '')
        lesson = data.get('lesson', '')

        entry_id = bot.db.add_journal_entry(trade_id, event, details, emotion, lesson)
        return jsonify({'success': True, 'id': entry_id})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/market-status')
def api_market_status():
    """Get market status."""
    try:
        watchlist = request.args.get('watchlist', config.DEFAULT_WATCHLIST)
        is_open = MarketHours.is_market_open(watchlist)
        next_open = MarketHours.next_market_open().strftime("%Y-%m-%d %H:%M")
        time_to_open = MarketHours.time_to_open()

        return jsonify({
            'success': True,
            'market_open': is_open,
            'next_open': next_open,
            'minutes_to_open': time_to_open,
            'watchlist': watchlist
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/minimal')
def minimal_test():
    return send_from_directory('templates', 'minimal_test.html')

@app.route('/standalone')
def standalone():
    return send_from_directory('templates', 'standalone.html')

@app.route('/api/pwa-status')
def api_pwa_status():
    """Get PWA metadata."""
    return jsonify({
        'success': True,
        'pwa': True,
        'version': config.VERSION,
        'bot_running': bot_running if bot else False,
        'name': 'APEX Trading Terminal',
        'short_name': 'APEX',
        'theme_color': '#07090f',
        'background_color': '#07090f',
        'display': 'standalone',
        'orientation': 'any'
    })


@app.route('/js/<path:filename>')
def serve_js(filename):
    """Serve JavaScript modules."""
    return send_from_directory('js', filename)


@app.route('/static/manifest.json')
def manifest():
    """PWA manifest."""
    manifest_data = {
        'name': 'APEX Trading Terminal',
        'short_name': 'APEX',
        'description': 'Autonomous Paper Trading System',
        'start_url': '/',
        'display': 'standalone',
        'orientation': 'any',
        'theme_color': '#0a0e17',
        'background_color': '#0a0e17',
        'categories': ['finance', 'productivity'],
        'icons': [
            {'src': '/static/icons/icon.svg', 'sizes': 'any', 'type': 'image/svg+xml', 'purpose': 'any'},
            {'src': '/static/icons/icon-72x72.png', 'sizes': '72x72', 'type': 'image/png', 'purpose': 'any maskable'},
            {'src': '/static/icons/icon-96x96.png', 'sizes': '96x96', 'type': 'image/png', 'purpose': 'any maskable'},
            {'src': '/static/icons/icon-128x128.png', 'sizes': '128x128', 'type': 'image/png', 'purpose': 'any maskable'},
            {'src': '/static/icons/icon-144x144.png', 'sizes': '144x144', 'type': 'image/png', 'purpose': 'any maskable'},
            {'src': '/static/icons/icon-152x152.png', 'sizes': '152x152', 'type': 'image/png', 'purpose': 'any maskable'},
            {'src': '/static/icons/icon-192x192.png', 'sizes': '192x192', 'type': 'image/png', 'purpose': 'any maskable'},
            {'src': '/static/icons/icon-384x384.png', 'sizes': '384x384', 'type': 'image/png', 'purpose': 'any maskable'},
            {'src': '/static/icons/icon-512x512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any maskable'}
        ]
    }
    return jsonify(manifest_data)


@app.route('/static/sw.js')
def service_worker():
    """Service Worker."""
    sw_js = "const CACHE_NAME = 'apex-v7.2';\n"
    sw_js += "const urlsToCache = ['/static/manifest.json', '/static/icons/icon.svg', '/static/icons/icon-192x192.png', '/static/icons/icon-512x512.png', '/static/vendor/react.production.min.js', '/static/vendor/react-dom.production.min.js', '/static/vendor/babel.min.js'];\n"
    sw_js += "\n"
    sw_js += "self.addEventListener('install', e => {\n"
    sw_js += "  e.waitUntil(caches.open(CACHE_NAME).then(cache => cache.addAll(urlsToCache)));\n"
    sw_js += "  self.skipWaiting();\n"
    sw_js += "});\n"
    sw_js += "\n"
    sw_js += "self.addEventListener('activate', e => {\n"
    sw_js += "  e.waitUntil(self.clients.claim());\n"
    sw_js += "});\n"
    sw_js += "\n"
    sw_js += "self.addEventListener('fetch', e => {\n"
    sw_js += "  if (e.request.url.includes('/api/') || e.request.url === location.origin + '/') {\n"
    sw_js += "    e.respondWith(fetch(e.request).catch(() => caches.match(e.request)));\n"
    sw_js += "  } else {\n"
    sw_js += "    e.respondWith(caches.match(e.request).then(response => response || fetch(e.request)));\n"
    sw_js += "  }\n"
    sw_js += "});\n"

    response = make_response(sw_js, 200)
    response.headers['Content-Type'] = 'application/javascript'
    response.headers['Service-Worker-Allowed'] = '/'
    return response


@app.errorhandler(404)
def not_found(e):
    return jsonify({'success': False, 'error': 'Not found'}), 404


@app.errorhandler(500)
def server_error(e):
    return jsonify({'success': False, 'error': 'Internal server error'}), 500


def start_dashboard(host=None, port=None, debug=False):
    """Start the Flask dashboard."""
    host = host or config.DASHBOARD_HOST
    port = port or config.DASHBOARD_PORT

    banner = f"""
=======================================================
  APEX TRADING TERMINAL v{config.VERSION} — MODULAR
=======================================================

  Dashboard:  http://localhost:{port}
  Network:    http://{host}:{port}
  PWA Install: Open in Chrome -> 'Add to Home Screen'

  Architecture:
  [OK] Broker abstraction (paper/zerodha/angelone)
  [OK] Market data abstraction (yahoo/kite/angelone)
  [OK] WebSocket manager (auto-reconnect)
  [OK] Retry + circuit breaker + rate limiter
  [OK] Environment variable config
  [OK] Structured logging with rotation
  [OK] SEBI audit trail
  [OK] IST-aware market hours
  [OK] Thread-safe database (WAL mode)
  [OK] Paper trading (DEFAULT — SAFE)

  Broker: {bot.broker.name if bot else 'N/A'}
  Data: {bot.market_data.name if bot else 'N/A'}
  Mode: {config.TRADING_MODE}

  Press Ctrl+C to stop

=======================================================
"""
    print(banner)

    app.run(host=host, port=port, debug=debug, use_reloader=False)


# Create app but do NOT auto-start bot
app = create_app(auto_start=False)

if __name__ == '__main__':
    start_dashboard()
