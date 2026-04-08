# Frontend to Nanobot Integration Plan

**Date:** 2026-04-08
**Project:** DSPy Office Frontend → Nanobot Backend Integration

---

## Executive Summary

This plan outlines the integration strategy for connecting the existing React frontend (`frontend/`) to the nanobot backend API. The frontend currently uses a mock/placeholder API service and needs to connect to nanobot's OpenAI-compatible HTTP API server.

---

## Current State Analysis

### Frontend Architecture

**Technology Stack:**
- React 19.2.4 with TypeScript
- Rsbuild build system
- Tailwind CSS 4.2.2
- AI SDK (@ai-sdk/openai, ai)

**Key Components:**
- `App.tsx`: Main dashboard with tool panel, memory panel, scratchpad
- `useAgentRunner`: Core execution hook managing agent state machine
- `services/llm.ts`: Currently expects SSE endpoint at `/api/chat/stream`
- Supports real-time streaming updates via EventSource

**Current API Contract:**
```typescript
POST /api/chat/stream
{
  "message": string,
  "context": string
}

SSE Events:
- event: thinking
- event: tool_start
- event: tool_end
- event: response
- event: error
- event: done
```

### Backend Architecture

**Nanobot API Server:**
- Location: `nanobot/api/server.py`
- Framework: aiohttp (NOT FastAPI/Starlette)
- Endpoints:
  - `POST /v1/chat/completions` - OpenAI-compatible chat completions
  - `GET /v1/models` - List available models
  - `GET /health` - Health check

**Current Limitations:**
- ❌ No SSE/streaming support
- ❌ Single message per request (no conversation history)
- ❌ No tool call events exposed
- ❌ Session management via `session_id` query param

**Backend Data Flow:**
```
Request → AgentLoop.process_direct() → Response
```

---

## Gap Analysis

| Feature | Frontend Expects | Backend Provides | Gap |
|---------|------------------|------------------|-----|
| **Protocol** | SSE streaming | HTTP JSON response | HIGH |
| **Endpoint** | `/api/chat/stream` | `/v1/chat/completions` | MEDIUM |
| **Events** | Tool calls, thinking steps | Final response only | HIGH |
| **Format** | Custom SSE events | OpenAI format | MEDIUM |
| **Session** | Built-in context | Manual session_id | LOW |

---

## Integration Strategy

### Option A: Add SSE Streaming to Backend (Recommended)

**Rationale:** 
- Matches frontend expectations
- Real-time feedback for better UX
- Aligns with modern AI API patterns

**Implementation Steps:**

#### Phase 1: Backend SSE Support

1. **Create SSE Response Helper**
   ```python
   # nanobot/api/sse.py
   async def sse_response(generator):
       async def stream():
           async for event in generator:
               yield f"event: {event['type']}\n"
               yield f"data: {json.dumps(event['data'])}\n\n"
       return web.Response(body=stream(), content_type='text/event-stream')
   ```

2. **Modify AgentLoop for Event Emission**
   ```python
   # nanobot/agent/loop.py
   async def process_streaming(self, content, callbacks):
       callbacks.on_thinking("Processing request...")
       async for step in self._run_agent(content):
           if step.type == 'tool_call':
               callbacks.on_tool_start(step.tool, step.args)
               result = await self._execute_tool(step)
               callbacks.on_tool_end(step.tool, result)
           elif step.type == 'thinking':
               callbacks.on_thinking(step.content)
       callbacks.on_response(final_response)
   ```

3. **Add Streaming Endpoint**
   ```python
   # nanobot/api/server.py
   @router.post('/api/chat/stream')
   async def handle_chat_stream(request):
       async def event_generator():
           # Emit events during processing
           yield {'type': 'thinking', 'data': {'content': 'Analyzing request...'}}
           # ... agent execution ...
           yield {'type': 'tool_start', 'data': {'tool': 'bash', 'args': {...}}}
           yield {'type': 'tool_end', 'data': {'tool': 'bash', 'result': '...'}}
           yield {'type': 'response', 'data': {'content': final_response}}
           yield {'type': 'done', 'data': {}}
       
       return sse_response(event_generator())
   ```

**Estimated Effort:** 2-3 days

#### Phase 2: Frontend Configuration

1. **Environment Configuration**
   ```typescript
   // frontend/.env.local
   VITE_API_BASE_URL=http://localhost:8000
   ```

2. **Proxy Configuration (Development)**
   ```typescript
   // frontend/rsbuild.config.ts
   export default defineConfig({
     server: {
       proxy: {
         '/api': 'http://localhost:8000'
       }
     }
   });
   ```

3. **No Frontend Code Changes Needed** ✅
   - Current `services/llm.ts` already expects the right format

**Estimated Effort:** 2-4 hours

---

### Option B: Adapt Frontend to Backend (Fallback)

**Rationale:**
- Quicker initial integration
- No backend changes needed
- Less real-time feedback

**Implementation:**

1. **Create OpenAI-Compatible Service**
   ```typescript
   // frontend/src/services/nanobot.ts
   export async function runAgent(goal, callbacks, memoryContext, signal) {
     const response = await fetch(`${baseUrl}/v1/chat/completions`, {
       method: 'POST',
       headers: { 'Content-Type': 'application/json' },
       body: JSON.stringify({
         model: 'nanobot',
         messages: [{ role: 'user', content: goal }],
         session_id: generateSessionId()
       }),
       signal
     });
     
     const data = await response.json();
     callbacks.onStep({
       id: generateStepId('result'),
       type: 'result',
       content: data.choices[0].message.content,
       status: 'complete'
     });
     callbacks.onComplete();
   }
   ```

2. **Mock Tool Call Events**
   - Show "Processing..." as thinking step
   - No real-time tool feedback
   - Degraded UX but functional

**Estimated Effort:** 4-6 hours

**Drawbacks:**
- ❌ No real-time feedback
- ❌ Poor UX for long-running operations
- ❌ Can't show tool execution progress

---

### Option C: WebSocket Hybrid (Advanced)

**Rationale:**
- Bidirectional communication
- Better for long-running tasks
- More complex implementation

**Implementation:**

1. **Add WebSocket Endpoint to Backend**
   ```python
   # nanobot/api/websocket.py
   async def websocket_handler(request):
       ws = web.WebSocketResponse()
       await ws.prepare(request)
       
       async for msg in ws:
           if msg.type == aiohttp.WSMsgType.TEXT:
               data = json.loads(msg.data)
               async for event in process_agent_stream(data):
                   await ws.send_json(event)
       
       return ws
   ```

2. **Frontend WebSocket Client**
   ```typescript
   // frontend/src/services/websocket.ts
   export class AgentWebSocket {
     private ws: WebSocket;
     
     connect(url: string) {
       this.ws = new WebSocket(url);
       this.ws.onmessage = (event) => {
         const data = JSON.parse(event.data);
         this.handleEvent(data);
       };
     }
   }
   ```

**Estimated Effort:** 4-5 days

---

## Recommended Approach: Option A (SSE Streaming)

**Why:**
- ✅ Matches frontend expectations exactly
- ✅ Minimal frontend changes
- ✅ Better UX with real-time feedback
- ✅ Industry-standard pattern (OpenAI, Anthropic use SSE)
- ✅ Reasonable implementation effort

---

## Implementation Roadmap

### Week 1: Backend SSE Infrastructure

**Day 1-2: Core SSE Framework**
- [ ] Create `nanobot/api/sse.py` with SSE helpers
- [ ] Add streaming response types
- [ ] Test SSE connection with curl

**Day 2-3: AgentLoop Integration**
- [ ] Add `process_streaming()` method to AgentLoop
- [ ] Implement event emission hooks
- [ ] Add tool call tracking

**Day 4-5: API Endpoint**
- [ ] Implement `/api/chat/stream` endpoint
- [ ] Add session management
- [ ] Error handling and timeouts
- [ ] Unit tests

### Week 2: Integration & Testing

**Day 1: Frontend Configuration**
- [ ] Set up environment variables
- [ ] Configure development proxy
- [ ] Test connectivity

**Day 2-3: End-to-End Testing**
- [ ] Test streaming events
- [ ] Verify tool call display
- [ ] Memory context passing
- [ ] Error handling

**Day 4-5: Polish & Documentation**
- [ ] Add loading states
- [ ] Error boundary handling
- [ ] Update API documentation
- [ ] Create integration guide

---

## Technical Specifications

### Backend Changes

**File: `nanobot/api/sse.py`** (New)
```python
from typing import AsyncGenerator, Any
import json
from aiohttp import web

async def sse_response(
    generator: AsyncGenerator[dict[str, Any], None]
) -> web.Response:
    """Create SSE response from async generator."""
    async def stream():
        async for event in generator:
            yield f"event: {event['type']}\n"
            yield f"data: {json.dumps(event['data'])}\n\n"
    
    return web.Response(
        body=stream(),
        content_type='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
        }
    )

def create_event(event_type: str, data: dict) -> dict:
    """Helper to create SSE event dict."""
    return {'type': event_type, 'data': data}
```

**File: `nanobot/api/server.py`** (Modify)
```python
from nanobot.api.sse import sse_response, create_event

@router.post('/api/chat/stream')
async def handle_chat_stream(request: web.Request) -> web.Response:
    """SSE streaming chat endpoint for frontend."""
    try:
        body = await request.json()
        message = body.get('message', '')
        context = body.get('context', '')
        session_id = body.get('session_id', 'default')
    except Exception:
        return _error_json(400, "Invalid JSON body")
    
    agent_loop = request.app["agent_loop"]
    session_key = f"api:{session_id}"
    
    async def event_generator():
        try:
            # Emit thinking event
            yield create_event('thinking', {
                'content': 'Processing your request...'
            })
            
            # Execute agent with streaming callbacks
            async for event in agent_loop.process_streaming(
                content=message,
                session_key=session_key,
                context=context,
            ):
                yield event
            
            # Emit done event
            yield create_event('done', {})
            
        except Exception as e:
            logger.exception("Error in streaming")
            yield create_event('error', {
                'message': str(e)
            })
    
    return await sse_response(event_generator())
```

**File: `nanobot/agent/loop.py`** (Modify)
```python
async def process_streaming(
    self,
    content: str,
    session_key: str,
    context: str = "",
):
    """Process request with SSE event emission."""
    from nanobot.api.sse import create_event
    
    # Initialize session
    # ... setup code ...
    
    # Run agent loop with event emission
    async for step in self._run_iteration(content, session_key):
        if step['type'] == 'thinking':
            yield create_event('thinking', {
                'content': step['content']
            })
        
        elif step['type'] == 'tool_start':
            yield create_event('tool_start', {
                'tool': step['tool'],
                'args': step['args']
            })
        
        elif step['type'] == 'tool_end':
            yield create_event('tool_end', {
                'tool': step['tool'],
                'result': step['result']
            })
        
        elif step['type'] == 'response':
            yield create_event('response', {
                'content': step['content'],
                'memory_context': step.get('memory_context', '')
            })
```

### Frontend Changes

**File: `frontend/.env.local`** (Create)
```bash
VITE_API_BASE_URL=http://localhost:8000
```

**File: `frontend/rsbuild.config.ts`** (Modify)
```typescript
import { defineConfig } from '@rsbuild/core';
import { pluginReact } from '@rsbuild/plugin-react';

export default defineConfig({
  plugins: [pluginReact()],
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/v1': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
});
```

**No changes needed to:**
- ✅ `frontend/src/services/llm.ts` (already correct)
- ✅ `frontend/src/hooks/useAgentRunner.ts` (already correct)
- ✅ `frontend/src/App.tsx` (already correct)

---

## Testing Strategy

### Unit Tests

**Backend:**
```python
# tests/api/test_sse.py
async def test_sse_streaming():
    app = create_test_app()
    client = await aiohttp_client(app)
    
    async with client.post('/api/chat/stream', json={
        'message': 'Test message'
    }) as resp:
        assert resp.status == 200
        assert resp.content_type == 'text/event-stream'
        
        events = []
        async for line in resp.content:
            events.append(line.decode())
        
        assert 'event: thinking' in events
        assert 'event: done' in events
```

**Frontend:**
```typescript
// frontend/src/__tests__/services/llm.test.ts
describe('runAgent', () => {
  it('should handle SSE events correctly', async () => {
    const callbacks = {
      onStep: jest.fn(),
      onToolCall: jest.fn(),
      onComplete: jest.fn(),
      onError: jest.fn(),
    };
    
    await runAgent('Test goal', callbacks);
    
    expect(callbacks.onStep).toHaveBeenCalledWith(
      expect.objectContaining({ type: 'thinking' })
    );
    expect(callbacks.onComplete).toHaveBeenCalled();
  });
});
```

### Integration Tests

```typescript
// e2e/test/integration.test.ts
describe('Frontend-Backend Integration', () => {
  it('should stream agent execution in real-time', async () => {
    await page.goto('http://localhost:3000');
    await page.fill('input[placeholder="Enter your goal"]', 'List files');
    await page.click('button[type="submit"]');
    
    // Wait for streaming events
    await page.waitForSelector('[data-testid="step-thinking"]');
    await page.waitForSelector('[data-testid="step-result"]');
    
    const result = await page.textContent('[data-testid="step-result"]');
    expect(result).toBeTruthy();
  });
});
```

---

## Deployment Considerations

### Development

```bash
# Terminal 1: Start backend
nanobot api --port 8000

# Terminal 2: Start frontend
cd frontend
npm run dev
```

### Production

**Option 1: Separate Deployments**
```yaml
# docker-compose.yml
services:
  backend:
    build: .
    ports:
      - "8000:8000"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
  
  frontend:
    build: ./frontend
    ports:
      - "3000:80"
    environment:
      - VITE_API_BASE_URL=https://api.example.com
```

**Option 2: Unified Deployment**
```python
# nanobot/api/server.py
from aiohttp import web
import aiohttp.web as web

# Serve frontend static files
app.router.add_static('/static', 'frontend/dist')
app.router.add_get('/', lambda r: web.FileResponse('frontend/dist/index.html'))
```

### CORS Configuration

```python
# nanobot/api/server.py
import aiohttp_cors

def create_app(agent_loop):
    app = web.Application()
    # ... routes ...
    
    # Enable CORS for frontend
    cors = aiohttp_cors.setup(app, defaults={
        '*': aiohttp_cors.ResourceOptions(
            allow_credentials=True,
            expose_headers='*',
            allow_headers='*',
        )
    })
    
    for route in app.router.routes():
        cors.add(route)
    
    return app
```

---

## Security Considerations

### Authentication

**Current State:** No authentication

**Recommendation:** Add API key authentication

```python
# nanobot/api/middleware.py
@web.middleware
async def auth_middleware(request, handler):
    api_key = request.headers.get('Authorization', '').replace('Bearer ', '')
    
    if not api_key or api_key != request.app['api_key']:
        return web.json_response(
            {'error': 'Unauthorized'},
            status=401
        )
    
    return await handler(request)
```

```typescript
// frontend/src/services/llm.ts
const response = await fetch(`${baseUrl}/api/chat/stream`, {
  headers: {
    'Authorization': `Bearer ${API_KEY}`,
    'Content-Type': 'application/json',
  },
  // ...
});
```

### Rate Limiting

```python
from aiohttp import web
from collections import defaultdict
import time

@web.middleware
async def rate_limit_middleware(request, handler):
    client_id = request.remote
    requests = request.app['request_counts']
    
    # Reset counts every minute
    now = time.time()
    if now - request.app['last_reset'] > 60:
        requests.clear()
        request.app['last_reset'] = now
    
    if requests[client_id] > 60:  # 60 req/min
        return web.json_response(
            {'error': 'Rate limit exceeded'},
            status=429
        )
    
    requests[client_id] += 1
    return await handler(request)
```

---

## Performance Optimization

### Connection Pooling

```python
# nanobot/api/server.py
from aiohttp import web, ClientSession, TCPConnector

async def create_app(agent_loop):
    app = web.Application()
    
    # Connection pool for outgoing requests
    connector = TCPConnector(limit=100, limit_per_host=10)
    app['http_client'] = ClientSession(connector=connector)
    
    # Cleanup on shutdown
    async def cleanup(app):
        await app['http_client'].close()
    
    app.on_cleanup.append(cleanup)
    
    return app
```

### Event Batching

```python
async def event_generator():
    batch = []
    batch_size = 5
    batch_timeout = 0.1  # 100ms
    
    async def flush_batch():
        if batch:
            for event in batch:
                yield event
            batch.clear()
    
    async for event in process_agent_stream():
        batch.append(event)
        
        if len(batch) >= batch_size:
            async for e in flush_batch():
                yield e
        
        # Timeout flush
        await asyncio.sleep(batch_timeout)
        async for e in flush_batch():
            yield e
```

---

## Monitoring & Debugging

### Logging

```python
import structlog

logger = structlog.get_logger()

async def handle_chat_stream(request):
    log = logger.bind(
        session_id=request.get('session_id'),
        ip=request.remote
    )
    
    log.info("stream_started", message_length=len(message))
    
    async for event in event_generator():
        log.debug("event_emitted", type=event['type'])
        yield event
    
    log.info("stream_completed")
```

### Metrics

```python
from prometheus_client import Counter, Histogram
import prometheus_client

stream_requests = Counter(
    'nanobot_stream_requests_total',
    'Total streaming requests'
)

stream_duration = Histogram(
    'nanobot_stream_duration_seconds',
    'Streaming request duration'
)

async def handle_chat_stream(request):
    stream_requests.inc()
    
    with stream_duration.time():
        async for event in event_generator():
            yield event
```

---

## Risk Assessment

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| SSE connection drops | HIGH | MEDIUM | Auto-reconnect on frontend |
| Long-running requests timeout | MEDIUM | MEDIUM | Increase timeout, add progress events |
| Backend crashes mid-stream | HIGH | LOW | Graceful error events, frontend fallback |
| Memory leak in event generator | MEDIUM | LOW | Proper cleanup, testing |
| CORS issues in production | MEDIUM | MEDIUM | Test CORS configuration early |

---

## Success Criteria

### Week 1 Checkpoint
- [ ] Backend SSE endpoint responding correctly
- [ ] Tool call events emitted properly
- [ ] Unit tests passing

### Week 2 Checkpoint
- [ ] Frontend successfully receiving streams
- [ ] Real-time tool execution visible
- [ ] Error handling working end-to-end

### Final Acceptance
- [ ] Full integration test suite passing
- [ ] Performance benchmarks met (<500ms time-to-first-event)
- [ ] Documentation complete
- [ ] Deployed to staging environment

---

## Future Enhancements

1. **WebSocket Support** - For bidirectional communication
2. **Conversation History** - Maintain chat history across sessions
3. **Multi-session Management** - Dashboard for managing multiple agent sessions
4. **Real-time Metrics Dashboard** - Live performance monitoring
5. **Tool Customization UI** - Enable/disable tools from frontend
6. **Memory Browser** - Visualize memory context being used

---

## References

- [Server-Sent Events Specification](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events)
- [OpenAI Streaming API](https://platform.openai.com/docs/api-reference/streaming)
- [aiohttp SSE Documentation](https://docs.aiohttp.org/en/stable/web.html#server-sent-events)
- [React SSE Best Practices](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)

---

## Appendix: Event Flow Diagram

```
Frontend                  Backend                   AgentLoop
   │                         │                          │
   ├──── POST /api/chat/stream ──────────────────────>│
   │                         │                          │
   │                         │<───── Initialize session ─┤
   │                         │                          │
   │<── event: thinking ─────┼────── Process request ───┤
   │                         │                          │
   │<── event: tool_start ───┼────── Execute tool ──────┤
   │                         │                          │
   │<── event: tool_end ─────┼────── Tool result ───────┤
   │                         │                          │
   │<── event: response ─────┼────── Final response ────┤
   │                         │                          │
   │<── event: done ─────────┼────── Cleanup ───────────┤
   │                         │                          │
```

---

**End of Plan**

**Next Steps:**
1. Review and approve plan
2. Set up development environment
3. Begin Week 1 implementation
4. Daily standups to track progress
