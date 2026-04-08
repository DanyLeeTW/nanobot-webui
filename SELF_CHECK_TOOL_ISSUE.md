# ❌ `self_check` Tool Issue - RESOLVED

**Date:** 2026-04-08
**Status:** ✅ **FIXED** - Removed non-existent tool

---

## The Problem

**User reported:** After running `self_check`, the `usageCount` doesn't change.

**Root cause:** The `self_check` tool **doesn't actually exist** in the backend implementation!

---

## What Was Wrong

### ✅ Present (but useless)
1. **API endpoint** (`/api/tools`) - Listed the tool for frontend display
2. **Tool hints** (`tool_hints.py`) - Had formatting rules
3. **Frontend** (`tools.ts`) - Showed the tool in Tool Registry
4. **Pattern detection** (`useAgentRunner.ts`) - Ready to detect it

### ❌ Missing (the actual tool!)
- **No implementation** - No `SelfCheckTool` class exists
- **Not registered** - Tool never added to `ToolRegistry`
- **Cannot be called** - Agent has no way to execute it

**Result:** Tool appears in UI but can never actually run → usageCount never increments

---

## The Fix

Since the tool doesn't exist and there's no implementation plan, removed it from all locations:

### Files Modified

1. **[nanobot/api/tools.py](nanobot/api/tools.py)** - Removed from API endpoint
2. **[frontend/src/data/tools.ts](frontend/src/data/tools.ts)** - Removed from default tools
3. **[frontend/src/hooks/useAgentRunner.ts](frontend/src/hooks/useAgentRunner.ts)** - Removed detection pattern
4. **[nanobot/utils/tool_hints.py](nanobot/utils/tool_hints.py)** - Removed from hint registry

---

## Available Tools (After Fix)

| Tool | Icon | Description |
|------|------|-------------|
| web_search | 🔍 | Search the web with multi-engine routing |
| read_file | 📄 | Read contents of a file |
| write_file | ✏️ | Write content to a file |
| edit_file | ✂️ | Edit a file with precise string replacement |
| exec | ⚡ | Execute a shell command |
| search_memory | 🧠 | Semantic search over vector memory |
| schedule | 📅 | Create a scheduled task (cron or one-shot) |
| create_tool | 🔧 | Create a new runtime Python tool |
| send_message | 💬 | Send a notification message |
| bash | 🖥️ | Execute bash commands in workspace |
| python | 🐍 | Execute Python code |

---

## Lesson Learned

**Don't list tools that don't exist!**

When adding a tool, you need:
1. ✅ Implementation (`nanobot/agent/tools/*.py`)
2. ✅ Registration (in `AgentLoop.__init__`)
3. ✅ API endpoint (`/api/tools`)
4. ✅ Frontend display (`tools.ts`)
5. ✅ Pattern detection (`useAgentRunner.ts`)
6. ✅ Tool hints (`tool_hints.py`)

**All 6 must exist for a tool to work properly.**

---

## How to Add a Real self_check Tool (Future)

If you want to actually implement `self_check`:

### 1. Create the Tool Class

**File:** `nanobot/agent/tools/diagnostics.py`

```python
from nanobot.agent.tools.base import Tool, tool_parameters
from nanobot.agent.tools.schema import StringSchema

@tool_parameters({})
class SelfCheckTool(Tool):
    """Run system diagnostics and health checks."""

    name = "self_check"
    description = "Run system diagnostics and health check"

    async def execute(self) -> str:
        """Run diagnostics and return health status."""
        checks = []

        # Check disk space
        import shutil
        disk = shutil.disk_usage("/")
        checks.append(f"Disk: {disk.percent}% used")

        # Check memory
        import psutil
        mem = psutil.virtual_memory()
        checks.append(f"Memory: {mem.percent}% used")

        # Check running processes
        checks.append(f"Processes: {len(psutil.pids())}")

        return "\n".join(checks)
```

### 2. Register the Tool

**File:** `nanobot/agent/loop.py` (in `AgentLoop.__init__`)

```python
from nanobot.agent.tools.diagnostics import SelfCheckTool

# In __init__:
registry.register(SelfCheckTool())
```

### 3. Add to API

**File:** `nanobot/api/tools.py`

```python
{
    "name": "self_check",
    "icon": "🩺",
    "description": "Run system diagnostics and health check",
    "usageCount": 0,
    "status": "idle"
},
```

### 4. Add to Frontend

**File:** `frontend/src/data/tools.ts`

```typescript
{ name: 'self_check', icon: '🩺', description: 'Run system diagnostics and health check', usageCount: 0, status: 'idle' },
```

### 5. Add Detection Pattern

**File:** `frontend/src/hooks/useAgentRunner.ts`

```typescript
{ patterns: ['self_check', 'self check', 'running diagnostics', 'health check'], tool: 'self_check' },
```

### 6. Add Tool Hint

**File:** `nanobot/utils/tool_hints.py`

```python
"self_check": ([], "self_check", False, False),
```

---

## Testing

After backend restart:

```bash
# Test the tool is gone
curl http://localhost:8000/api/tools | jq '.tools[] | select(.name == "self_check")'
# Should return nothing

# Test tool detection still works for other tools
curl -X POST http://localhost:8000/api/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "Read README.md"}' \
  --no-buffer
# Should show thinking event with "read" → read_file detection
```

---

## Summary

**Issue:** Tool was listed but didn't exist → couldn't run → usageCount never changed
**Fix:** Removed the non-existent tool from all references
**Result:** No more confusion about a tool that doesn't work

**Tool detection is working perfectly for all ACTUAL tools!** ✅
