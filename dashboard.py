#!/usr/bin/env python3
"""
APEX Trading Bot v6.0 — Modular PWA Dashboard
React 18 SPA with Babel standalone, ES module architecture
Dark TradingView-style UI, mobile-first, Pixel 9 optimized

ARCHITECTURE:
- js/utils/      → indicators, format, constants
- js/engine/     → portfolio state, scanning, tick engine
- js/risk/       → position limits, drawdown, exits
- js/broker/     → paper trading, Kite Connect ready
- js/services/   → Flask API client
- js/components/ → Charts, UI, Dashboard, Watchlist, Signals, Trades, Commodities, Analytics, Settings

NEW IN v6.0:
- Modular architecture (14 files, none > 500 lines)
- Separated concerns: engine, risk, broker, services, utils, components
"""

import os
import sys
import json
import logging
import threading
import time
from datetime import datetime, timedelta

# Add bot directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, render_template, jsonify, request, send_from_directory, make_response
from apex_trading_bot import APEXTradingBot, Config, logger, MarketHours, SettingsManager

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, 'static')

app = Flask(__name__, static_folder=STATIC_DIR, static_url_path='/static')

# Global bot instance
bot = None
bot_thread = None
bot_running = False
bot_paused = False
scan_thread = None


def create_app():
    global bot, bot_thread, bot_running

    bot = APEXTradingBot()
    bot_thread = threading.Thread(target=bot.run, daemon=True)
    bot_thread.start()
    bot_running = True

    # Auto-start bot if configured
    if Config.AUTO_START:
        logger.info("Auto-start enabled — bot is running")

    return app


@app.route('/')
def index():
    """Serve the main dashboard (React SPA - static file)"""
    return send_from_directory('templates', 'dashboard.html')


@app.route('/api/data')
def api_data():
    """Get all dashboard data"""
    try:
        data = bot.get_dashboard_data() if bot else {}
        return jsonify({'success': True, 'data': data})
    except Exception as e:
        logger.error(f"API data error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/start', methods=['POST'])
def api_start():
    """Start the bot engine"""
    global bot_running
    try:
        if bot and not bot.running:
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
    """Stop the bot engine"""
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
    """Trigger a manual market scan"""
    try:
        if bot:
            threading.Thread(target=bot.scan_market, daemon=True).start()
            return jsonify({'success': True, 'message': 'Scan triggered'})
        return jsonify({'success': False, 'error': 'Bot not initialized'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/settings', methods=['GET'])
def api_get_settings():
    """Get all settings"""
    try:
        if bot:
            settings = bot.settings.get_all()
            return jsonify({'success': True, 'settings': settings})
        return jsonify({'success': False, 'error': 'Bot not initialized'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/settings', methods=['POST'])
def api_set_settings():
    """Update settings"""
    try:
        if not bot:
            return jsonify({'success': False, 'error': 'Bot not initialized'}), 400

        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        for key, value in data.items():
            bot.settings.set(key, value)

        # Reload settings to config
        bot.settings.load_to_config()

        return jsonify({'success': True, 'message': 'Settings updated'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/watchlists', methods=['GET'])
def api_get_watchlists():
    """Get all watchlists"""
    try:
        if bot:
            watchlists = bot.db.get_watchlists()
            return jsonify({'success': True, 'watchlists': [dict(w) for w in watchlists]})
        return jsonify({'success': False, 'error': 'Bot not initialized'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/watchlists', methods=['POST'])
def api_save_watchlist():
    """Save a watchlist"""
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
    """Switch active watchlist"""
    try:
        if not bot:
            return jsonify({'success': False, 'error': 'Bot not initialized'}), 400

        data = request.get_json()
        name = data.get('name')
        if not name:
            return jsonify({'success': False, 'error': 'Name required'}), 400

        if name in Config.WATCHLISTS:
            bot.active_watchlist = name
            bot._save_state()
            return jsonify({'success': True, 'message': 'Switched to "' + name + '"'})
        else:
            return jsonify({'success': False, 'error': 'Watchlist "' + name + '" not found'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/journal', methods=['GET'])
def api_get_journal():
    """Get trade journal entries"""
    try:
        if bot:
            entries = bot.db.get_journal(50)
            return jsonify({'success': True, 'journal': [dict(e) for e in entries]})
        return jsonify({'success': False, 'error': 'Bot not initialized'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/journal', methods=['POST'])
def api_add_journal():
    """Add journal entry"""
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
    """Get market status"""
    try:
        watchlist = request.args.get('watchlist', Config.DEFAULT_WATCHLIST)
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


@app.route('/api/pwa-status')
def api_pwa_status():
    """Get PWA metadata"""
    return jsonify({
        'success': True,
        'pwa': True,
        'version': Config.VERSION,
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
    """Serve JavaScript modules"""
    return send_from_directory('js', filename)

@app.route('/static/manifest.json')
def manifest():
    """PWA manifest"""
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
    """Service Worker"""
    sw_js = "const CACHE_NAME = 'apex-v6.1';\n"
    sw_js += "const urlsToCache = ['/', '/static/manifest.json', '/static/icons/icon.svg', '/static/icons/icon-192x192.png', '/static/icons/icon-512x512.png'];\n"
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
    sw_js += "  if (e.request.url.includes('/api/')) {\n"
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
    """Start the Flask dashboard"""
    host = host or Config.DASHBOARD_HOST
    port = port or Config.DASHBOARD_PORT

    banner = f"""
=======================================================
  APEX TRADING TERMINAL v{Config.VERSION} - PWA
=======================================================

  Dashboard:  http://localhost:{port}
  Network:    http://{host}:{port}
  PWA Install: Open in Chrome -> 'Add to Home Screen'

  Features:
  [OK] Installable PWA (offline capable)
  [OK] Auto-refresh every 5 seconds
  [OK] Dark TradingView-style UI
  [OK] Mobile-first responsive design
  [OK] START/STOP bot controls
  [OK] Settings page (risk, mode, Telegram)
  [OK] Multiple watchlists
  [OK] Live scan countdown
  [OK] Top 10 opportunities with scores
  [OK] Equity curve + drawdown
  [OK] Trade journal
  [OK] Paper trading (virtual only)

  Press Ctrl+C to stop

=======================================================
"""
    print(banner)

    app.run(host=host, port=port, debug=debug, use_reloader=False)


# Create app instance
app = create_app()

if __name__ == '__main__':
    start_dashboard()
