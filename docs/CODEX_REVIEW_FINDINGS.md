# Codex Adversarial Review - Action Items

## Issues Found

### 1. [HIGH] Incorrect Code References in P0 Debt Section

**Problem**: The architecture report cites non-existent code locations:
- ❌ Claimed: `nanobot/channels/manager.py:45` imports `AgentLoop`
- ✅ Actual: Line 45 is `for name, cls in discover_all().items()` - no AgentLoop import exists
- ❌ Claimed: `nanobot/agent/runner.py:234-267` is `_compact_messages()` with O(n²) 
- ✅ Actual: Lines 234-267 are length-recovery logic; `_microcompact()` is at line 594
- ❌ Claimed: Truncation at `runner.py:178-192`
- ✅ Actual: Truncation is at `runner.py:492-498`

**Impact**: P0 severity claims are not backed by actual code, making the debt roadmap untrustworthy.

---

### 2. [HIGH] False Security Assurance About Shell Commands

**Problem**: Report claims shell tool uses `shlex.quote()` for command injection protection
- ❌ Claimed: Uses `shlex.quote()` for hardening
- ✅ Actual: `nanobot/agent/tools/shell.py` has no `shlex` import
- ✅ Actual: Executes raw command string via `bash -l -c` (line 176-177)
- ✅ Actual: Only has regex-based guards (lines 229-245)

**Impact**: Creates false confidence about command injection protection.

---

### 3. [MEDIUM] Wrong Transport Model in Diagram

**Problem**: System context diagram describes WebSocket, but actual implementation uses SSE
- ❌ Claimed: WebUI talks to AgentLoop over WebSocket
- ✅ Actual: Frontend uses `fetch()` POST to `/api/chat/stream` with SSE (`frontend/src/services/llm.ts:38-49`)
- ✅ Actual: Backend serves SSE from `handle_chat_stream()` (`nanobot/api/server.py:178-195`)

**Impact**: Misleading documentation for debugging and extension work.

---

## Corrected References

### Actual Code Locations

| Component | File | Line Numbers | Description |
|-----------|------|--------------|-------------|
| Context Compaction | `nanobot/agent/runner.py` | 594-617 | `_microcompact()` - replaces old tool results |
| Tool Result Truncation | `nanobot/agent/runner.py` | 492-498 | Truncates detail to 120 chars |
| Channel Manager | `nanobot/channels/manager.py` | 45 | Channel discovery loop, no AgentLoop import |
| Shell Execution | `nanobot/agent/tools/shell.py` | 176-177 | `bash -l -c` execution (no shlex.quote) |
| Frontend Transport | `frontend/src/services/llm.ts` | 38-49 | POST + SSE, not WebSocket |
| Backend SSE Handler | `nanobot/api/server.py` | 178-195 | `handle_chat_stream()` SSE endpoint |

---

## Next Steps

1. ✅ Remove P0/P1 severity labels until backed by verified code
2. ⏳ Re-audit all severity-ranked claims against exact source locations
3. ⏳ Correct security section to reflect actual shell command handling
4. ⏳ Regenerate architecture diagrams from current API surface

---

**Generated**: Based on Codex adversarial review findings
