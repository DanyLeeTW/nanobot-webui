# Tool Detection Pattern Reference

**Updated:** 2026-04-08

---

## How Tool Detection Works

The frontend monitors "thinking" events from the SSE stream and looks for specific patterns in the content.

---

## Pattern Matching Logic

```typescript
if (step.type === 'thinking' && step.content) {
  const content = step.content.toLowerCase();

  for (const { patterns, tool } of toolPatterns) {
    const matched = patterns.some(pattern =>
      content.includes(pattern.toLowerCase())
    );

    if (matched) {
      // Highlight the tool
      setToolActive(tool);
    }
  }
}
```

---

## Current Patterns (Updated)

### 📄 read_file
**Patterns:**
- `read_file`
- `reading file`
- `read the file`
- `cat `
- `less `
- `head `
- `tail `
- `read ` ⭐ **NEW**
- `read\n` ⭐ **NEW** (for short "read" commands)

**Example Thinking Content:**
```
read …/Project/---Agent/nanobot/README.md
```
↑ Matches `read ` pattern

---

### ⚡ exec
**Patterns:**
- `exec`
- `executing command`
- `run command`
- `bash`
- `ls `
- `ls\n` ⭐ **NEW**
- `cd `
- `mkdir `
- `rm `
- `cp `
- `mv `
- `glob ` ⭐ **NEW**

**Example Thinking Content:**
```
ls ~/.nanobot/workspace
glob "**/README.md"
```

---

### 📝 write_file
**Patterns:**
- `write_file`
- `writing to file`
- `write the file`
- `write ` ⭐ **NEW**

**Example Thinking Content:**
```
write result to output.txt
```

---

### ✂️ edit_file
**Patterns:**
- `edit_file`
- `editing file`
- `edit the file`
- `edit ` ⭐ **NEW**

**Example Thinking Content:**
```
edit config.json
```

---

### 🔍 web_search
**Patterns:**
- `web_search`
- `searching web`
- `search the web`
- `search for`
- `web search` ⭐ **NEW**

**Example Thinking Content:**
```
web search for Python tutorials
search for React hooks
```

---

## Test Commands

### Test read_file Detection
```
"Read the file /path/to/file.txt"
"Show me the contents of package.json"
"Cat the config file"
```

**Expected Thinking:**
```
read …/path/to/file.txt
```

**Expected Tool Highlight:**
📄 read_file turns blue

---

### Test exec Detection
```
"List files in current directory"
"Show me all Python files"
"What's in the workspace?"
```

**Expected Thinking:**
```
ls ~/.nanobot/workspace
glob "**/*.py"
```

**Expected Tool Highlight:**
⚡ exec turns blue

---

### Test web_search Detection
```
"Search for Python tutorials"
"Find information about React hooks"
"Look up documentation for FastAPI"
```

**Expected Thinking:**
```
web search for Python tutorials
```

**Expected Tool Highlight:**
🔍 web_search turns blue

---

## Debugging Tips

### 1. Check Console Logs

Open browser DevTools (F12) and look for:
```
[Tool Detection] Detected read_file from: "read …/Project/README.md"
```

### 2. Check Thinking Content

The thinking content is what gets pattern-matched. If a tool isn't highlighting, check:
- What thinking content is actually sent
- If it matches any patterns
- Case sensitivity (we lowercase everything)

### 3. Test SSE Stream Directly

```bash
curl -X POST http://localhost:8000/api/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "Read README.md"}' \
  --no-buffer
```

Look for `event: thinking` lines to see actual content.

---

## Common Issues & Solutions

### Issue: "read" Command Not Detected

**Problem:** Agent uses short "read" command
```
thinking: "read …/file.txt"
```

**Solution:** ✅ Added `read ` and `read\n` patterns

### Issue: "glob" Command Not Detected

**Problem:** Agent uses glob instead of ls
```
thinking: "glob \"**/*.py\""
```

**Solution:** ✅ Added `glob ` pattern to exec tool

### Issue: No Highlighting at All

**Check:**
1. Is backend sending thinking events?
2. Does thinking content exist?
3. Does it match any pattern?

**Debug:**
```javascript
console.log('Thinking content:', step.content);
console.log('Content lowercase:', content);
```

---

## Pattern Matching Best Practices

### ✅ DO
- Use trailing space for commands (`ls `, `cat `)
- Include newlines for short commands (`read\n`)
- Lowercase everything before matching
- Log matches for debugging

### ❌ DON'T
- Use regex (too strict)
- Match without spaces (too many false positives)
- Forget case sensitivity
- Skip console logging

---

## Future Improvements

### Option 1: Exact Tool Names
Instead of pattern matching, emit exact tool names:
```
event: tool_start
data: {"tool": "read_file", "args": {...}}
```

### Option 2: Tool Hints
Agent explicitly mentions tool:
```
thinking: "Using read_file tool to access README.md..."
```

### Option 3: Multi-Tool Detection
Support multiple tools in one thinking:
```
thinking: "Using exec to list files, then read_file to check contents"
```
Detect both: ⚡ exec and 📄 read_file

---

## Summary

**Pattern Detection Status:** ✅ Working

**Key Updates:**
- Added `read ` pattern for file reading
- Added `glob ` for file searching
- Added `write ` and `edit ` patterns
- Improved short command detection

**Test Status:**
- ✅ `ls` → exec
- ✅ `read` → read_file
- ✅ `glob` → exec
- ✅ `cat` → read_file

The tool detection is now comprehensive and should catch most common operations!
