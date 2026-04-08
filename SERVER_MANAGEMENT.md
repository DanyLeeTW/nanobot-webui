# Server Management Scripts

**Created:** 2026-04-08

---

## Quick Start

### Start All Servers
```bash
./start-servers.sh
```

This will:
- ✅ Kill any existing servers
- ✅ Start backend on port 8000
- ✅ Start frontend on port 3000 (or next available)
- ✅ Wait for servers to be ready
- ✅ Show all URLs and PIDs

### Stop All Servers
```bash
./stop-servers.sh
```

This will:
- ✅ Kill backend (port 8000)
- ✅ Kill frontend (ports 3000-3002)
- ✅ Clean up all processes

---

## What `start-servers.sh` Does

### 1. Cleanup
- Checks for existing servers
- Kills processes on ports 8000, 3000, 3001, 3002

### 2. Backend Startup
- Starts `nanobot serve --port 8000`
- Waits 3 seconds for initialization
- Verifies backend is running (health check)
- Logs to `/tmp/nanobot-backend.log`

### 3. Frontend Startup
- Starts `npm run dev` in `frontend/` directory
- Waits 5 seconds for build
- Detects actual port (in case 3000 is busy)
- Logs to `/tmp/nanobot-frontend.log`

### 4. Status Display
Shows:
- ✅ Backend URL and endpoints
- ✅ Frontend URL
- ✅ Process PIDs
- ✅ Log file locations
- ✅ Stop command

---

## Output Example

```bash
$ ./start-servers.sh

🚀 Starting Nanobot Servers...
================================

🔍 Checking for existing servers...
🔪 Killing process on port 8000...
🔪 Killing process on port 3000...

📡 Starting Backend API Server...
   Port: 8000
   Endpoint: http://localhost:8000
   Docs: http://localhost:8000/health
   PID: 12345
   Logs: /tmp/nanobot-backend.log

⏳ Waiting for backend to start...
✅ Backend started successfully!

🎨 Starting Frontend Dev Server...
   Port: 3000 (or next available)
   PID: 12346
   Logs: /tmp/nanobot-frontend.log

⏳ Waiting for frontend to start...

================================
✅ All servers started successfully!

📡 Backend:
   URL: http://localhost:8000
   API: http://localhost:8000/api/chat/stream
   Health: http://localhost:8000/health
   Tools: http://localhost:8000/api/tools

🎨 Frontend:
   URL: http://localhost:3000

📋 Server PIDs:
   Backend: 12345
   Frontend: 12346

📝 Logs:
   Backend: /tmp/nanobot-backend.log
   Frontend: /tmp/nanobot-frontend.log

🛑 To stop servers:
   kill 12345 12346
   OR: ./stop-servers.sh

🌐 Open in browser: http://localhost:3000
```

---

## Troubleshooting

### Backend Won't Start

**Check logs:**
```bash
cat /tmp/nanobot-backend.log
```

**Common issues:**
- Missing configuration: Run `nanobot onboard`
- Missing API key: Edit `~/.nanobot/config.json`
- Port in use: Run `./stop-servers.sh` first

### Frontend Won't Start

**Check logs:**
```bash
cat /tmp/nanobot-frontend.log
```

**Common issues:**
- Missing dependencies: Run `cd frontend && npm install`
- Port in use: Script will try next available port
- Build errors: Check console output

### Can't Connect to Backend

**Verify backend is running:**
```bash
curl http://localhost:8000/health
```

**Should return:**
```json
{"status": "ok"}
```

### Can't Connect to Frontend

**Check if frontend built successfully:**
```bash
grep "built in" /tmp/nanobot-frontend.log
```

**Should show:**
```
ready   built in 0.12 s
```

---

## Manual Server Management

### Start Backend Only
```bash
nanobot serve --port 8000
```

### Start Frontend Only
```bash
cd frontend
npm run dev
```

### Check Server Status
```bash
# Check backend
curl http://localhost:8000/health

# Check frontend
curl http://localhost:3000

# Check processes
ps aux | grep -E "(nanobot|rsbuild)"
```

### View Logs
```bash
# Backend logs
tail -f /tmp/nanobot-backend.log

# Frontend logs
tail -f /tmp/nanobot-frontend.log
```

### Kill by PID
```bash
# Get PIDs
ps aux | grep -E "(nanobot|rsbuild)"

# Kill specific process
kill -9 <PID>
```

---

## Environment Variables

The scripts use these defaults:

```bash
BACKEND_PORT=8000
FRONTEND_PORT=3000
PROJECT_ROOT=/Volumes/Work/Project/---Agent/nanobot
```

To customize, edit the script or set environment variables before running.

---

## Features

### ✅ Automatic Port Detection
- Frontend will use next available port if 3000 is busy
- Script shows the actual port being used

### ✅ Health Checks
- Backend verified before starting frontend
- Clear error messages if startup fails

### ✅ Clean Startup
- Kills existing servers automatically
- No port conflicts

### ✅ Detailed Logging
- All output saved to log files
- Easy debugging

### ✅ PID Tracking
- Shows process IDs
- Easy to kill manually if needed

---

## Integration with Development Workflow

### Recommended Workflow

```bash
# 1. Start servers
./start-servers.sh

# 2. Open browser
open http://localhost:3000

# 3. Make code changes
# Frontend hot-reloads automatically
# Backend requires restart

# 4. Stop servers when done
./stop-servers.sh
```

### Restart Backend After Code Changes

```bash
# Kill backend only
lsof -ti:8000 | xargs kill -9

# Restart backend
nanobot serve --port 8000 &

# Frontend keeps running
```

---

## Security Notes

⚠️ **Development Only**

These scripts are for local development. For production:

1. Use process managers (systemd, pm2)
2. Add authentication
3. Use HTTPS
4. Set up proper logging
5. Configure firewalls

---

## Files

```
nanobot/
├── start-servers.sh      # Start both servers
├── stop-servers.sh       # Stop both servers
└── SERVER_MANAGEMENT.md  # This file
```

---

## Quick Reference

| Command | Action |
|---------|--------|
| `./start-servers.sh` | Start backend + frontend |
| `./stop-servers.sh` | Stop all servers |
| `curl localhost:8000/health` | Check backend |
| `open localhost:3000` | Open frontend |
| `tail -f /tmp/nanobot-*.log` | View logs |

---

## Support

**Backend issues:**
- Check `~/.nanobot/config.json`
- Run `nanobot onboard`
- View logs: `/tmp/nanobot-backend.log`

**Frontend issues:**
- Check `frontend/package.json`
- Run `cd frontend && npm install`
- View logs: `/tmp/nanobot-frontend.log`

**Integration issues:**
- Verify both servers are running
- Check backend health: `curl localhost:8000/health`
- Check API endpoint: `curl localhost:8000/api/tools`
- View both logs for errors
