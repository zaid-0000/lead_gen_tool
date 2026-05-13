#!/bin/bash
# LeadHunter Pro — Setup Script (macOS / Linux)

set -e

echo ""
echo "  ========================================"
echo "    ⚡ LeadHunter Pro — Quick Setup"
echo "  ========================================"
echo ""

# Check Python 3
if ! command -v python3 &> /dev/null; then
    echo "  ❌ Python 3 not found!"
    echo "     Install with: sudo apt install python3 python3-pip (Linux)"
    echo "                or: brew install python (macOS)"
    exit 1
fi

echo "  ✓ Python 3 found: $(python3 --version)"

# Create virtual environment
echo "  Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Upgrade pip
echo "  Upgrading pip..."
pip install --upgrade pip --quiet

# Install tkinter if needed (Linux)
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    echo "  Installing tkinter (Linux)..."
    sudo apt-get install python3-tk -y --quiet 2>/dev/null || true
fi

# Install dependencies
echo "  Installing dependencies..."
pip install -r requirements.txt --quiet

# Install Playwright & Chromium
echo "  Installing Playwright..."
pip install playwright --quiet
playwright install chromium

echo ""
echo "  ========================================"
echo "    ✅ Setup Complete!"
echo "  ========================================"
echo ""
echo "  To run LeadHunter Pro:"
echo "    source venv/bin/activate"
echo "    python main.py"
echo ""
