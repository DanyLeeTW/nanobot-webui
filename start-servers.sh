#!/bin/bash

# Start all servers for nanobot frontend integration
# This script starts both the backend API server and frontend dev server

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_PORT=8000
FRONTEND_PORT=3000

echo "🚀 Starting Nanobot Servers..."
echo "================================"
echo ""

# Function to check if a port is in use
check_port() {
    if lsof -Pi :$1 -sTCP:LISTEN -t >/dev/null 2>&1 ; then
        echo "⚠️  Port $1 is already in use"
        return 1
    fi
    return 0
}

# Function to kill process on port
kill_port() {
    if lsof -ti:$1 >/dev/null 2>&1 ; then
        echo "🔪 Killing process on port $1..."
        lsof -ti:$1 | xargs kill -9 2>/dev/null || true
        sleep 1
    fi
}

# Check and kill existing servers
echo "🔍 Checking for existing servers..."
kill_port $BACKEND_PORT
kill_port $FRONTEND_PORT
kill_port 3001
kill_port 3002

# Start backend server
echo ""
echo "📡 Starting Backend API Server..."
echo "   Port: $BACKEND_PORT"
echo "   Endpoint: http://localhost:$BACKEND_PORT"
echo "   Docs: http://localhost:$BACKEND_PORT/health"

cd "$PROJECT_ROOT"

# Start backend in background
nohup nanobot serve --port $BACKEND_PORT > /tmp/nanobot-backend.log 2>&1 &
BACKEND_PID=$!
echo "   PID: $BACKEND_PID"
echo "   Logs: /tmp/nanobot-backend.log"

# Wait for backend to start
echo ""
echo "⏳ Waiting for backend to start..."
sleep 3

# Check if backend is running
if curl -s http://localhost:$BACKEND_PORT/health > /dev/null 2>&1 ; then
    echo "✅ Backend started successfully!"
else
    echo "❌ Backend failed to start. Check logs: /tmp/nanobot-backend.log"
    exit 1
fi

# Start frontend server
echo ""
echo "🎨 Starting Frontend Dev Server..."
echo "   Port: $FRONTEND_PORT (or next available)"

cd "$PROJECT_ROOT/frontend"

# Start frontend in background
nohup npm run dev > /tmp/nanobot-frontend.log 2>&1 &
FRONTEND_PID=$!
echo "   PID: $FRONTEND_PID"
echo "   Logs: /tmp/nanobot-frontend.log"

# Wait for frontend to start
echo ""
echo "⏳ Waiting for frontend to start..."
sleep 5

# Extract actual port from logs
ACTUAL_PORT=$(grep -o "http://localhost:[0-9]*" /tmp/nanobot-frontend.log 2>/dev/null | head -1 | grep -o "[0-9]*$" || echo "$FRONTEND_PORT")

echo ""
echo "================================"
echo "✅ All servers started successfully!"
echo ""
echo "📡 Backend:"
echo "   URL: http://localhost:$BACKEND_PORT"
echo "   API: http://localhost:$BACKEND_PORT/api/chat/stream"
echo "   Health: http://localhost:$BACKEND_PORT/health"
echo "   Tools: http://localhost:$BACKEND_PORT/api/tools"
echo ""
echo "🎨 Frontend:"
echo "   URL: http://localhost:$ACTUAL_PORT"
echo ""
echo "📋 Server PIDs:"
echo "   Backend: $BACKEND_PID"
echo "   Frontend: $FRONTEND_PID"
echo ""
echo "📝 Logs:"
echo "   Backend: /tmp/nanobot-backend.log"
echo "   Frontend: /tmp/nanobot-frontend.log"
echo ""
echo "🛑 To stop servers:"
echo "   kill $BACKEND_PID $FRONTEND_PID"
echo "   OR: ./stop-servers.sh"
echo ""
echo "🌐 Open in browser: http://localhost:$ACTUAL_PORT"
echo ""
