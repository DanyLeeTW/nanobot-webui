# Frontend Integration Quick Start Guide

This guide explains how to test the frontend-nanobot integration.

## Prerequisites

1. **Backend dependencies installed**
   ```bash
   pip install -e .
   ```

2. **Frontend dependencies installed**
   ```bash
   cd frontend
   npm install
   ```

3. **Nanobot configured**
   ```bash
   nanobot onboard
   # Configure your API key in ~/.nanobot/config.json
   ```

## Quick Test

### 1. Start the Backend API Server

```bash
# Terminal 1
nanobot api --port 8000
```

The API server will start at http://localhost:8000

**Available Endpoints:**
- `POST /api/chat/stream` - SSE streaming endpoint (for frontend)
- `POST /v1/chat/completions` - OpenAI-compatible endpoint
- `GET /v1/models` - List available models
- `GET /health` - Health check

### 2. Start the Frontend Dev Server

```bash
# Terminal 2
cd frontend
npm run dev
```

The frontend will start at http://localhost:3000

The dev server automatically proxies `/api/*` and `/v1/*` requests to the backend at `http://localhost:8000`.

### 3. Test the Integration

1. Open http://localhost:3000 in your browser
2. Enter a goal in the input field (e.g., "List files in the current directory")
3. Click "Run" or press Enter
4. Watch the streaming events appear in real-time:
   - **Thinking**: Agent processing your request
   - **Tool calls**: Tool execution in progress
   - **Result**: Final response

### 4. Test SSE Endpoint Directly (Optional)

You can test the SSE endpoint using curl:

```bash
curl -X POST http://localhost:8000/api/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "What is 2+2?"}' \
  --no-buffer
```

You should see SSE events stream by:
```
event: thinking
data: {"content": "Processing your request..."}

event: response
data: {"content": "4", "memory_context": ""}

event: done
data: {}
```

## Troubleshooting

### "Connection refused" Error

**Problem:** Frontend can't connect to backend

**Solution:**
1. Ensure backend is running: `curl http://localhost:8000/health`
2. Check `.env.local` has correct URL: `VITE_API_BASE_URL=http://localhost:8000`
3. Restart frontend dev server

### "CORS Error" in Browser Console

**Problem:** CORS policy blocking requests

**Solution:**
- The backend doesn't have CORS enabled by default
- For production, add CORS middleware (see `frontend-integration-plan.md`)
- For development, the proxy in `rsbuild.config.ts` handles CORS

### No Streaming Events

**Problem:** Frontend shows loading but no events appear

**Solution:**
1. Check browser console for errors
2. Verify SSE endpoint returns events: `curl --no-buffer http://localhost:8000/api/chat/stream ...`
3. Check backend logs for errors

### Timeout Errors

**Problem:** Requests timeout after 120 seconds

**Solution:**
- Increase timeout in backend: `nanobot api --port 8000 --timeout 300`
- Or optimize your agent to respond faster

## Testing Checklist

- [ ] Backend starts without errors
- [ ] Frontend starts without errors
- [ ] Health check returns OK: `curl http://localhost:8000/health`
- [ ] SSE endpoint streams events: `curl --no-buffer ...`
- [ ] Frontend shows thinking step
- [ ] Frontend shows final result
- [ ] Error handling works (test with invalid input)

## Architecture

```
┌─────────────────┐         ┌─────────────────┐
│   Frontend      │         │    Backend      │
│   (React)       │         │  (aiohttp)      │
│                 │         │                 │
│  localhost:3000 │─proxy──▶│  localhost:8000 │
│                 │         │                 │
│  /api/*         │         │  /api/chat/     │
│  /v1/*          │         │    stream       │
└─────────────────┘         └─────────────────┘
                                    │
                                    ▼
                            ┌─────────────────┐
                            │  AgentLoop      │
                            │  (nanobot)      │
                            └─────────────────┘
```

## Next Steps

1. **Add real-time tool tracking** - Modify `AgentLoop` to emit tool call events
2. **Add conversation history** - Store and pass context between requests
3. **Add authentication** - Secure the API with API keys
4. **Deploy to production** - See deployment guide in `frontend-integration-plan.md`

## Support

- Backend issues: Check `nanobot api --help`
- Frontend issues: Check browser console and `frontend/` directory
- Integration plan: See `frontend-integration-plan.md` for detailed specs
