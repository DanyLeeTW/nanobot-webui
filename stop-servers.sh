#!/bin/bash

# Stop all nanobot servers

echo "🛑 Stopping Nanobot Servers..."
echo "================================"

# Kill backend
echo "📡 Stopping backend..."
lsof -ti:8000 | xargs kill -9 2>/dev/null && echo "   ✅ Backend stopped" || echo "   ℹ️  Backend not running"

# Kill frontend
echo "🎨 Stopping frontend..."
lsof -ti:3000,3001,3002 | xargs kill -9 2>/dev/null && echo "   ✅ Frontend stopped" || echo "   ℹ️  Frontend not running"

# Kill any remaining nanobot/rsbuild processes
pkill -f "nanobot serve" 2>/dev/null && echo "   ✅ Killed nanobot serve processes"
pkill -f "rsbuild dev" 2>/dev/null && echo "   ✅ Killed rsbuild dev processes"

echo ""
echo "✅ All servers stopped!"
