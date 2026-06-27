#!/bin/bash
# APEX Trading Bot v5.1 — One-Click Installer
# Run: chmod +x install_apex.sh && ./install_apex.sh

set -e

echo "=========================================="
echo "  APEX Trading Bot v5.1 — Installer"
echo "=========================================="
echo ""

# Check if running in Termux
if [ -d "/data/data/com.termux" ]; then
    echo "[OK] Termux detected"
    # Install dependencies
    echo "[...] Installing dependencies..."
    pkg install -y python3 2>/dev/null || true
    pip3 install flask 2>/dev/null || pip install flask
    echo "[OK] Dependencies installed"
else
    echo "[OK] Linux detected"
    pip3 install flask 2>/dev/null || pip install flask
    echo "[OK] Flask installed"
fi

# Create directories
mkdir -p data logs static templates

# Make scripts executable
chmod +x start_dashboard.sh 2>/dev/null || true

echo ""
echo "[OK] APEX Trading Bot v5.1 installed!"
echo ""
echo "To start:"
echo "  cd $(pwd)"
echo "  ./start_dashboard.sh"
echo ""
echo "  Or: python3 dashboard.py"
echo ""
echo "Dashboard: http://localhost:5001"
echo "PWA Install: Open in Chrome -> Add to Home Screen"
echo ""
echo "=========================================="
