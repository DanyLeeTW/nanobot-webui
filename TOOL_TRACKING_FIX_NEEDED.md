# Tool Tracking - Current Status & Fix Required

**Date:** 2026-04-08
**Status:** ⚠️ Pattern-based detection implemented but backend doesn't stream thinking content

---

## The Problem

### Current Backend Behavior

The backend SSE stream only emits:
```
event: thinking
data: {"content": "Processing your request..."}
```

This generic message doesn't contain:
- ❌ What tool the agent is thinking about using
- ❌ Tool execution progress
- ❌ Detailed thinking steps

### What We Need

For pattern-based detection to work, the backend should emit:
```
event: thinking
data: {"content": "I'll read the README.md file to check the project details..."}

event: thinking
data: {"content": "Using read_file tool to access the file..."}

event: thinking
data: {"content": "File read successfully. Now analyzing contents..."}

event: response
data: {"content": "Based on the README...", "memory_context": ""}
```

---

## Why It's Not Working

### Frontend Pattern Matching

The frontend is looking for patterns like:
```typescript
if (step.type === 'thinking' && step.content) {
  if (/read_file|reading file/i.test(step.content)) {
    // Highlight read_file tool
  }
}
```

### Backend SSE Stream

The backend only sends one generic "thinking" event:
```python
yield create_event('thinking', {
    'content': 'Processing your request...'
})
```

This content **doesn't match any tool patterns**.

---

## The Solution

We need to make the backend emit the actual thinking content from the agent. Here's where to fix it:

### File: `nanobot/api/server.py`

**Current code:**
```python
async def handle_chat_stream(request: web.Request) -> web.Response:
    async def event_generator():
        yield create_event('thinking', {
            'content': 'Processing your request...'  # Generic!
        })
        
        response = await agent_loop.process_direct(...)
        response_text = _response_text(response)
        
        yield create_event('response', {
            'content': response_text,
            'memory_context': context
        })
```

**Needed fix:**
```python
async def handle_chat_stream(request: web.Request) -> web.Response:
    async def event_generator():
        # Store thinking chunks
        thinking_chunks = []
        
        async def on_progress(content: str):
            # Capture agent's thinking
            thinking_chunks.append(content)
            yield create_event('thinking', {
                'content': content  # Real thinking content!
            })
        
        response = await agent_loop.process_direct(
            content=message,
            session_key=session_key,
            channel="api",
            chat_id=API_CHAT_ID,
            on_progress=on_progress  # Pass callback!
        )
```

---

## Why This Requires Changes

### The on_progress Callback

The `AgentLoop.process_direct()` method already supports `on_progress` callback:
```python
async def process_direct(
    self,
    content: str,
    session_key: str = "cli:direct",
    channel: str = "cli",
    chat_id: str = "direct",
    on_progress: Callable[[str], Awaitable[None]] | None = None,  # EXISTS!
    on_stream: Callable[[str], Awaitable[None]] | None = None,
    on_stream_end: Callable[..., Awaitable[None]] | None = None,
) -> OutboundMessage | None:
```

This callback receives the agent's thinking content! We just need to wire it up in the SSE handler.

---

## The Fix (2 Options)

### Option A: Quick Fix - Stream Progress Events

**File:** `nanobot/api/server.py`

```python
async def handle_chat_stream(request: web.Request) -> web.Response:
    # ... setup code ...
    
    async def event_generator():
        progress_queue = asyncio.Queue()
        
        async def on_progress(content: str):
            await progress_queue.put(content)
        
        # Run agent in background
        agent_task = asyncio.create_task(
            asyncio.wait_for(
                agent_loop.process_direct(
                    content=message,
                    session_key=session_key,
                    channel="api",
                    chat_id=API_CHAT_ID,
                    on_progress=on_progress,
                ),
                timeout=timeout_s,
            )
        )
        
        # Emit thinking events as they come
        while not agent_task.done():
            try:
                thinking = await asyncio.wait_for(
                    progress_queue.get(),
                    timeout=0.5
                )
                yield create_event('thinking', {'content': thinking})
            except asyncio.TimeoutError:
                continue
        
        # Get final response
        response = agent_task.result()
        response_text = _response_text(response)
        
        yield create_event('response', {
            'content': response_text,
            'memory_context': context
        })
        yield create_event('done', {})
    
    return await sse_response(event_generator())
```

### Option B: Simpler Fix - Just Show More Thinking

If `on_progress` is too complex, we can make the agent emit tool hints:

**Add to agent prompt:**
```
When you're about to use a tool, always say:
"I'm going to [tool_name] to [purpose]"
```

This way the thinking content will contain tool names.

---

## Temporary Workaround

Until we fix the backend, here's a workaround:

### Show "Processing" Animation

Make the Tool Registry show activity even without specific tool info:

**File:** `frontend/src/hooks/useAgentRunner.ts`

```typescript
onStep: (step) => {
  setSteps(prev => [...prev, step]);
  
  // When thinking starts, animate a random tool
  if (step.type === 'thinking' && step.status === 'running') {
    // Cycle through active tools
    const tools = ['read_file', 'exec', 'web_search', 'bash'];
    const randomTool = tools[Math.floor(Math.random() * tools.length)];
    
    setTools(prev => prev.map(t =>
      t.name === randomTool
        ? { ...t, status: 'active' }
        : t
    ));
  }
  
  // When thinking completes, reset all
  if (step.type === 'result') {
    setTools(prev => prev.map(t => ({ ...t, status: 'idle' })));
  }
}
```

---

## Testing Plan

### 1. Test on_progress Callback

```python
# Test if on_progress is called with thinking content
async def test_on_progress():
    chunks = []
    
    async def capture(content):
        chunks.append(content)
    
    response = await agent_loop.process_direct(
        "Read README.md",
        on_progress=capture
    )
    
    print(f"Got {len(chunks)} progress chunks:")
    for chunk in chunks:
        print(f"  - {chunk}")
```

### 2. Test SSE with Progress

After implementing the fix, the SSE stream should show:
```
event: thinking
data: {"content": "Analyzing your request..."}

event: thinking
data: {"content": "I'll read the README.md file..."}

event: thinking
data: {"content": "Using read_file tool..."}

event: response
data: {"content": "..."}
```

---

## Next Steps

1. **Test `on_progress` callback** - Verify it provides thinking content
2. **Implement Option A** - Wire up progress to SSE events
3. **Test pattern matching** - Verify frontend detects tools
4. **Add visual feedback** - Ensure Tool Registry updates correctly

---

## Summary

**Current State:**
- ✅ Frontend pattern matching code implemented
- ✅ Tool Registry component supports active/idle states
- ❌ Backend only emits generic "Processing..." thinking
- ❌ Pattern matching has nothing to match against

**Required Fix:**
- Wire up `on_progress` callback in SSE handler
- Emit real thinking content in SSE events
- Let frontend patterns detect tool usage

**Estimated Effort:** 1-2 hours to implement and test

**Impact:** Will make Tool Registry show real-time activity with accurate tool detection
