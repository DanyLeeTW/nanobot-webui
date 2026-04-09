#!/bin/bash
# MemPalace Integration - One Command Executor
# Run this script to complete the entire integration

cd /Volumes/Work/Project/---Agent/nanobot

echo "╔════════════════════════════════════════════════════════╗"
echo "║   MemPalace Integration - Starting...                 ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""

# Run the Python integration script
python3 EXECUTE_INTEGRATION.py

# Check exit code
if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Integration completed successfully!"
    echo ""
    echo "To verify, run:"
    echo "  python3 -c 'from nanobot.mempalace import __version__; print(__version__)'"
    echo ""
else
    echo ""
    echo "❌ Integration failed. Check errors above."
    echo ""
fi
