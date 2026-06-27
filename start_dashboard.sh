#!/bin/bash
# APEX Trading Bot v5.1 — Dashboard Launcher
# Start dashboard on port 5001

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

PORT="${1:-5001}"

# Kill existing dashboard
pkill -9 -f "python3 dashboard.py" 2>/dev/null || true
sleep 2

echo "=========================================="
echo "  APEX Trading Terminal v5.1"
echo "=========================================="
echo ""
echo "  Starting on port $PORT..."
echo ""

python3 dashboard.py "$PORT" &

sleep 3

# Check if started
if curl -s http://localhost:$PORT/api/health > /dev/null 2>&1; then
    echo "[OK] Dashboard running: http://localhost:$PORT"
    echo ""
    echo "  Open in browser to use the dashboard"
    echo "  Press Ctrl+C to stop"
    echo ""
else
    echo "[INFO] Dashboard starting... try: http://localhost:$PORT"
fi

wait
