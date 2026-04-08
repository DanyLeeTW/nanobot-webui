# Real-Time Tool Tracking Implementation Guide

**Status:** 🔄 Architecture designed, implementation pending
**Priority:** Phase 2 Enhancement

---

## Overview

Real-time tool tracking will show which tools are being used during agent execution, updating the Tool Registry in real-time as tools are invoked.

---

## Current State

**What Works:**
- ✅ Tool Registry shows static list of tools
- ✅ SSE streaming works for thinking/response events
- ✅ Frontend can receive tool events

**What's Missing:**
- ❌ Tool execution events not emitted from agent loop
- ❌ No real-time tracking of tool invocations
- ❌ Usage counts stay at 0

---

## Architecture Design

### Backend Flow

```
User Request
     │
     ▼
AgentLoop._process_message()
     │
     ▼
AgentLoop._run_agent_loop()
     │
     ├─▶ Tool Call Detected
     │      │
     │      ▼
     │   Callback: on_tool_start(tool_name, args)
     │      │
     │      ▼
     │   Execute Tool
     │      │
     │      ▼
     │   Callback: on_tool_end(tool_name, result)
     │
     ▼
Final Response
```

### Frontend Flow

```
SSE Event: tool_start
     │
     ▼
Update Tool Registry
     │
     ├─▶ Set tool.status = 'active'
     ├─▶ Increment tool.usageCount
     └─▶ Visual feedback (pulse animation)
     
SSE Event: tool_end
     │
     ▼
Update Tool Registry
     │
     └─▶ Set tool.status = 'idle'
```

---

## Implementation Steps

### Step 1: Add Callbacks to AgentLoop

**File:** `nanobot/agent/loop.py`

Add new callback parameters to `_process_message()`:

```python
async def _process_message(
    self,
    msg: InboundMessage,
    session_key: str | None = None,
    on_progress: Callable[[str], Awaitable[None]] | None = None,
    on_stream: Callable[[str], Awaitable[None]] | None = None,
    on_stream_end: Callable[..., Awaitable[None]] | None = None,
    on_tool_start: Callable[[str, dict], Awaitable[None]] | None = None,  # NEW
    on_tool_end: Callable[[str, str], Awaitable[None]] | None = None,     # NEW
) -> OutboundMessage | None:
```

### Step 2: Instrument Tool Execution

**File:** `nanobot/agent/loop.py`

Find where tools are executed and add callbacks:

```python
# In _run_agent_loop or wherever tool calls are processed
async def execute_tool_call(tool_name: str, tool_args: dict):
    # Emit start event
    if on_tool_start:
        await on_tool_start(tool_name, tool_args)
    
    # Execute the tool
    result = await self.tools.execute(tool_name, tool_args)
    
    # Emit end event
    if on_tool_end:
        await on_tool_end(tool_name, result)
    
    return result
```

### Step 3: Wire Callbacks in API Server

**File:** `nanobot/api/server.py`

Pass callbacks to `process_direct()`:

```python
async def event_generator():
    tools_queue = asyncio.Queue()
    
    async def on_tool_start(tool_name: str, args: dict):
        await tools_queue.put(('tool_start', tool_name, args))
    
    async def on_tool_end(tool_name: str, result: str):
        await tools_queue.put(('tool_end', tool_name, result))
    
    # Start agent execution in background
    async def run_agent():
        response = await agent_loop.process_direct(
            content=message,
            session_key=session_key,
            channel="api",
            chat_id=API_CHAT_ID,
            on_tool_start=on_tool_start,
            on_tool_end=on_tool_end,
        )
        await tools_queue.put(('done', None, None))
    
    # Run agent and emit events concurrently
    agent_task = asyncio.create_task(run_agent())
    
    while True:
        event_type, tool_name, data = await tools_queue.get()
        
        if event_type == 'tool_start':
            yield create_event('tool_start', {
                'tool': tool_name,
                'args': data
            })
        elif event_type == 'tool_end':
            yield create_event('tool_end', {
                'tool': tool_name,
                'result': data
            })
        elif event_type == 'done':
            break
```

### Step 4: Update Frontend (Already Done! ✅)

The frontend already handles `tool_start` and `tool_end` events:

**File:** `frontend/src/services/llm.ts`

```typescript
case 'tool_start':
  callbacks.onToolCall({
    tool: data.tool,
    args: data.args || {},
    status: 'running'
  });
  break;

case 'tool_end':
  callbacks.onToolCall({
    tool: data.tool,
    args: {},
    result: data.result,
    status: 'complete'
  });
  break;
```

**File:** `frontend/src/hooks/useAgentRunner.ts`

```typescript
onToolCall: (toolCall) => {
  setTools(prev => prev.map(t =>
    t.name === toolCall.tool
      ? { ...t, status: toolCall.status === 'running' ? 'active' : 'idle', 
          usageCount: t.usageCount + 1 }
      : t
  ));
},
```

---

## Event Schema

### tool_start Event

```json
{
  "event": "tool_start",
  "data": {
    "tool": "read_file",
    "args": {
      "path": "/workspace/file.txt"
    }
  }
}
```

### tool_end Event

```json
{
  "event": "tool_end",
  "data": {
    "tool": "read_file",
    "result": "File contents here..."
  }
}
```

---

## Testing Strategy

### 1. Unit Test Tool Callbacks

```python
# tests/agent/test_tool_callbacks.py
async def test_tool_callbacks():
    tool_starts = []
    tool_ends = []
    
    async def on_tool_start(name, args):
        tool_starts.append((name, args))
    
    async def on_tool_end(name, result):
        tool_ends.append((name, result))
    
    # Run agent with tool
    await agent_loop.process_direct(
        "Read the file test.txt",
        on_tool_start=on_tool_start,
        on_tool_end=on_tool_end,
    )
    
    assert len(tool_starts) > 0
    assert tool_starts[0][0] == "read_file"
    assert len(tool_ends) > 0
```

### 2. Integration Test SSE Events

```python
# tests/api/test_sse.py
async def test_tool_events_in_stream():
    async with client.post('/api/chat/stream', json={
        'message': 'Read test.txt'
    }) as resp:
        events = []
        async for line in resp.content:
            events.append(parse_sse_event(line))
        
        tool_starts = [e for e in events if e['type'] == 'tool_start']
        tool_ends = [e for e in events if e['type'] == 'tool_end']
        
        assert len(tool_starts) > 0
        assert len(tool_ends) > 0
```

### 3. E2E Test Frontend Updates

```typescript
// e2e/test/tool-tracking.test.ts
test('Tool Registry updates in real-time', async ({ page }) => {
  await page.goto('http://localhost:3000');
  await page.fill('input', 'Read file.txt');
  await page.click('button[type="submit"]');
  
  // Wait for tool to become active
  await page.waitForSelector('[data-tool="read_file"][data-status="active"]');
  
  // Wait for tool to complete
  await page.waitForSelector('[data-tool="read_file"][data-status="idle"]');
  
  // Check usage count increased
  const usageCount = await page.textContent('[data-tool="read_file"] .usage-count');
  expect(parseInt(usageCount)).toBeGreaterThan(0);
});
```

---

## Visual Design

### Tool Registry Panel States

**Idle State:**
```
📄 read_file
   Read contents of a file
   Used: 0 times
```

**Active State (during execution):**
```
📄 read_file  ⚡ ACTIVE
   Read contents of a file
   Reading: /workspace/file.txt
   Used: 1 time
```

**Completed State:**
```
📄 read_file ✓
   Read contents of a file
   Last: File read successfully
   Used: 1 time
```

### Animations

```css
.tool-active {
  animation: pulse 1s ease-in-out infinite;
  background: rgba(59, 130, 246, 0.1);
  border-color: #3b82f6;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.7; }
}
```

---

## Performance Considerations

### Event Throttling

For tools that execute very quickly (<100ms), batch events:

```python
# Don't emit tool_start/tool_end for sub-100ms operations
if tool_duration < 0.1:
    # Just log, don't emit SSE event
    logger.debug(f"Tool {tool_name} completed in {tool_duration}s")
else:
    # Emit SSE events for longer operations
    await emit_tool_events()
```

### Queue Management

Use bounded queue to prevent memory leaks:

```python
tools_queue = asyncio.Queue(maxsize=100)  # Max 100 pending events
```

### Timeout Handling

If tool execution hangs, emit timeout event:

```python
try:
    result = await asyncio.wait_for(
        execute_tool(tool_name, args),
        timeout=30.0
    )
except asyncio.TimeoutError:
    if on_tool_end:
        await on_tool_end(tool_name, "TIMEOUT: Tool execution exceeded 30s")
```

---

## Migration Path

### Phase 1 (Current) ✅
- Static tool list
- SSE streaming for thinking/response
- Frontend ready to receive tool events

### Phase 2 (Next)
- Add tool callbacks to AgentLoop
- Wire callbacks in API server
- Emit tool_start/tool_end events

### Phase 3 (Future)
- Tool usage analytics
- Performance metrics
- Tool recommendations

---

## Alternative Approaches

### Approach A: Polling (Not Recommended)
Frontend polls `/api/tools/usage` every 1s
- ❌ High latency
- ❌ Unnecessary load
- ❌ Not real-time

### Approach B: WebSocket (Overkill)
Full bidirectional communication
- ✅ Real-time
- ❌ Complex implementation
- ❌ More resources

### Approach C: SSE with Callbacks (Recommended ✅)
Use SSE with tool callbacks in agent loop
- ✅ Real-time
- ✅ Simple
- ✅ Efficient
- ✅ Already have SSE infrastructure

---

## Conclusion

The architecture is designed and ready. The frontend already supports tool events. Implementation requires:

1. Adding `on_tool_start`/`on_tool_end` callbacks to `AgentLoop`
2. Instrumenting tool execution points
3. Wiring callbacks through API server

**Estimated effort:** 1-2 days
**Impact:** High visibility feature, greatly improves UX

Once implemented, users will see real-time feedback as the agent uses tools, making the system feel more responsive and transparent.
