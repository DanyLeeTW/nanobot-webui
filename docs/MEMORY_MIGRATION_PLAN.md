# Memory System Migration Plan: Nanobot → MemPalace

## Executive Summary

**Goal**: Replace nanobot's file-based memory system with mempalace's semantic memory architecture.

**Strategy**: Option A - Full Replacement (as documented in nanobot)  
**Timeline**: 4 phases over estimated completion  
**Risk Level**: MEDIUM (requires careful migration path)  
**Rollback**: Supported via backup strategy

---

## Current Architecture (Nanobot)

### Memory Components

```
nanobot/
├── SOUL.md                    # Identity file (AI personality)
├── USER.md                    # User preferences
├── memory/
│   ├── MEMORY.md             # Long-term facts
│   ├── history.jsonl         # Conversation history (append-only)
│   └── .cursor / .dream_cursor  # Tracking files
└── sessions/                  # Session state
    └── {channel}_{chat_id}.jsonl
```

### Memory System Classes

| File | Purpose | Lines |
|------|---------|-------|
| `nanobot/agent/memory.py` | Core memory system (MemoryStore, Consolidator, Dream) | ~676 |
| `nanobot/agent/mempalace_adapter.py` | MemPalace integration adapter | ~551 |
| `nanobot/session/manager.py` | Session state management | ~237 |

### Memory Flow

```
1. User message → Session.add_message()
2. Context overflow → Consolidator.archive()
3. Summarization → history.jsonl
4. Scheduled cron → Dream.run()
5. Dream edits → SOUL.md, USER.md, MEMORY.md
```

---

## Target Architecture (MemPalace)

### Memory Hierarchy

```
Palace Structure (Semantic Search Enabled)
├── L0: Identity (~50 tokens, always loaded)
│   └── ~/.mempalace/identity.txt
├── L1: Critical Facts (~120 tokens, always loaded)
│   └── Knowledge Graph triples
├── L2: Recent Sessions (on-demand)
│   └── Wing: project → Room: history
└── L3: Semantic Search (on-demand)
    └── ChromaDB vector search across all drawers
```

### Wing/Room Mapping

| Nanobot File | MemPalace Wing | MemPalace Room | Purpose |
|--------------|----------------|----------------|---------|
| `SOUL.md` | `_identity` | N/A | L0 identity file |
| `USER.md` | `user` | `preferences` | User preferences |
| `MEMORY.md` | `project` | `facts` | Long-term facts |
| `history.jsonl` | `project` | `history` | Verbatim conversations |
| Sessions | `project` | `sessions/{channel}_{chat_id}` | Active state |

### Key Benefits

1. **96.6% raw recall** vs summarization loss
2. **Semantic search** across all conversations
3. **Temporal knowledge graph** for entity relationships
4. **Agent diary system** for specialized memory
5. **Zero API calls** - completely local

---

## Migration Strategy

### Phase 1: Preparation (Non-Breaking)

**Objective**: Install dependencies and prepare comparison testing

#### 1.1 Install MemPalace

```bash
# In nanobot workspace
pip install mempalace

# Verify installation
python -c "import mempalace; print(mempalace.__version__)"
```

#### 1.2 Create Comparison Test

```python
# tests/test_memory_comparison.py

import asyncio
from pathlib import Path
from nanobot.agent.memory import MemoryStore, Consolidator
from nanobot.agent.mempalace_adapter import MemPalaceAdapter

async def test_recall_accuracy():
    """Compare recall accuracy between systems."""
    # Setup test conversations
    test_history = generate_test_conversations(n=100)
    
    # Old system
    old_store = MemoryStore(workspace=Path("/tmp/old_memory"))
    for msg in test_history:
        old_store.append_history(msg)
    
    # New system
    adapter = MemPalaceAdapter(workspace_path=Path("/tmp/new_memory"))
    await adapter.initialize()
    for msg in test_history:
        await adapter.write_memory("history", msg)
    
    # Test queries
    queries = [
        "What did I decide about auth?",
        "When did we switch to GraphQL?",
        "What error did Maya encounter?"
    ]
    
    for query in queries:
        old_results = search_in_old_system(old_store, query)
        new_results = await adapter.search_memory(query)
        
        print(f"Query: {query}")
        print(f"  Old: {len(old_results)} results")
        print(f"  New: {len(new_results)} results")
        print(f"  Relevance: {compare_relevance(old_results, new_results)}")

if __name__ == "__main__":
    asyncio.run(test_recall_accuracy())
```

#### 1.3 Branch Strategy

```bash
git checkout -b feature/mempalace-integration
```

---

### Phase 2: Parallel Operation

**Objective**: Run both systems side-by-side with migration validation

#### 2.1 Update Memory Adapter

File: `nanobot/agent/memory.py`

```python
# Add at top of file
from nanobot.agent.mempalace_adapter import MemPalaceAdapter

class MemoryStore:
    def __init__(self, workspace: Path, ...):
        # ... existing initialization ...
        
        # NEW: Initialize MemPalace adapter
        self.mempalace = MemPalaceAdapter(workspace)
        asyncio.create_task(self.mempalace.initialize())
    
    def read_memory(self) -> str:
        """Read from old file system (fallback during migration)."""
        return self.read_file(self.memory_file)
    
    async def read_memory_mempalace(self) -> dict:
        """Read from MemPalace (new system)."""
        return await self.mempalace.read_memory()
```

#### 2.2 Dual-Write Strategy

```python
class MemoryStore:
    def append_history(self, entry: str) -> int:
        """Write to both systems during migration."""
        # Old: Write to history.jsonl
        cursor = self._append_to_jsonl(entry)
        
        # New: Write to MemPalace (async, non-blocking)
        asyncio.create_task(
            self.mempalace.store_conversation_turn(
                role="assistant",
                content=entry,
                timestamp=datetime.now().isoformat()
            )
        )
        
        return cursor
```

#### 2.3 Migration Script

File: `scripts/migrate_to_mempalace.py`

```python
#!/usr/bin/env python3
"""One-time migration from Nanobot file memory to MemPalace."""

import asyncio
import json
from pathlib import Path
from loguru import logger

async def main():
    workspace = Path.cwd()  # Or pass as argument
    
    # 1. Initialize MemPalace
    from nanobot.agent.mempalace_adapter import migrate_from_nanobot_memory
    adapter = MemPalaceAdapter(workspace)
    await adapter.initialize()
    
    # 2. Run migration
    results = await migrate_from_nanobot_memory(workspace, adapter)
    
    # 3. Report
    for file_name, success in results.items():
        status = "✓" if success else "✗"
        logger.info(f"{status} {file_name}")
    
    # 4. Validation
    status = await adapter.get_status()
    logger.info(f"Migration complete: {status}")

if __name__ == "__main__":
    asyncio.run(main())
```

Run migration:

```bash
python scripts/migrate_to_mempalace.py
```

---

### Phase 3: Full Migration

**Objective**: Remove old memory system files

#### 3.1 Files to Remove

**DELETE** (old memory system):

```
nanobot/agent/memory.py           # Core memory system
nanobot/agent/mempalace_adapter.py  # Adapter (now integrated)
nanobot/session/manager_backup.py   # Backup files
```

**KEEP** (still needed):

```
nanobot/session/manager.py         # Session management (separate concern)
nanobot/utils/gitstore.py          # Git operations (still useful)
```

#### 3.2 Update Imports

File: `nanobot/agent/context.py`

```python
# OLD
from nanobot.agent.memory import MemoryStore

# NEW
from nanobot.agent.mempalace_adapter import MemPalaceAdapter as MemoryStore
```

#### 3.3 Update Memory Protocol

File: `nanobot/agent/__init__.py`

```python
# Replace MemoryStore with MemPalaceAdapter throughout
# Update method signatures to async where needed

class Agent:
    def __init__(self, ...):
        self.memory = MemPalaceAdapter(workspace)
        await self.memory.initialize()
    
    async def load_context(self) -> str:
        """Load L0+L1 memory stack."""
        memory_data = await self.memory.read_memory()
        
        context = []
        if memory_data.get("identity"):
            context.append(f"## Identity\n{memory_data['identity']}")
        if memory_data.get("facts"):
            context.append(f"## Facts\n{memory_data['facts']}")
        
        return "\n\n".join(context)
```

---

### Phase 4: Cleanup & Optimization

**Objective**: Remove deprecated files and optimize configuration

#### 4.1 Remove Old Files

```bash
# Remove old memory system files
rm -v nanobot/agent/memory.py
rm -v nanobot/agent/mempalace_adapter.py  # Now integrated
rm -v nanobot/session/manager_backup.py

# Remove old memory data (AFTER VALIDATION)
rm -rf memory/  # The old memory directory

# Or keep as backup
mv memory/ memory.backup.$(date +%Y%m%d)/
```

#### 4.2 Update Configuration

File: `nanobot/config/schema.py`

```python
# Remove memory file paths
class Config(BaseModel):
    # OLD - remove
    # memory_file: Path = Field(default="memory/MEMORY.md")
    # history_file: Path = Field(default="memory/history.jsonl")
    
    # NEW - add MemPalace config
    mempalace_path: Path = Field(
        default=Path.home() / ".mempalace",
        description="Path to MemPalace palace directory"
    )
    mempalace_wing: str = Field(
        default="project",
        description="Default wing for project memory"
    )
```

#### 4.3 Update Documentation

File: `README.md`

```markdown
# Nanobot Memory System

Nanobot now uses [MemPalace](../mempalace/) for semantic memory:

- **96.6% recall accuracy** (raw mode)
- **Semantic search** across all conversations
- **Temporal knowledge graph** for entity relationships
- **Zero API calls** - completely local

## Usage

```python
from nanobot.agent.mempalace_adapter import MemPalaceAdapter

memory = MemPalaceAdapter(workspace)
await memory.initialize()

# Store conversation
await memory.store_conversation_turn(
    role="user",
    content="I decided to use GraphQL over REST"
)

# Search memory
results = await memory.search_memory("GraphQL decision")
```

See [mempalace/README.md](../mempalace/README.md) for full documentation.
```

---

## File Removal Checklist

### Files to Remove (After Validation)

- [ ] `nanobot/agent/memory.py` (676 lines) - Core memory system
- [ ] `nanobot/agent/mempalace_adapter.py` (551 lines) - Migration adapter
- [ ] `nanobot/session/manager_backup.py` - Backup files
- [ ] `memory/MEMORY.md` - Old long-term memory
- [ ] `memory/history.jsonl` - Old conversation history
- [ ] `memory/.cursor` - Cursor tracking
- [ ] `memory/.dream_cursor` - Dream processing cursor
- [ ] `memory/HISTORY.md.bak*` - Legacy backup files

### Files to Keep

- [x] `nanobot/session/manager.py` - Session management (separate concern)
- [x] `nanobot/utils/gitstore.py` - Git operations utility
- [x] `nanobot/utils/helpers.py` - Helper functions
- [x] Optional: Keep old memory files as `.backup` for rollback

---

## Validation Checklist

### Phase 1 Validation

- [ ] MemPalace installed successfully
- [ ] Import test passes
- [ ] Basic operations work (init, read, write)
- [ ] Comparison test framework ready

### Phase 2 Validation

- [ ] Dual-write working (both systems receive data)
- [ ] Migration script executed successfully
- [ ] All old memory imported to MemPalace
- [ ] Query comparison shows MemPalace >= old system accuracy

### Phase 3 Validation

- [ ] Old imports removed
- [ ] New imports working
- [ ] All tests passing
- [ ] Integration test with real conversations

### Phase 4 Validation

- [ ] Old files removed/backed up
- [ ] Configuration updated
- [ ] Documentation updated
- [ ] Production smoke test passed

---

## Rollback Plan

### If Issues Detected in Phase 2

```bash
# 1. Stop dual-write
git revert --no-commit HEAD~3  # Revert to Phase 1

# 2. Keep using old system
# (No changes needed, old system still active)
```

### If Issues Detected in Phase 3

```bash
# 1. Restore old files
git checkout HEAD~10 -- nanobot/agent/memory.py
git checkout HEAD~10 -- nanobot/agent/mempalace_adapter.py

# 2. Restore old memory directory
mv memory.backup.* memory/

# 3. Restart services
systemctl --user restart nanobot
```

### If Issues Detected in Phase 4

```bash
# 1. Full rollback to Phase 2 checkpoint
git checkout checkpoint/phase2-complete

# 2. Restore memory directory
mv memory.backup.* memory/

# 3. Rebuild and restart
pip install -e .
systemctl --user restart nanobot
```

---

## Timeline Estimate

| Phase | Duration | Checkpoint Tag |
|-------|----------|----------------|
| Phase 1: Prep | 1 day | `checkpoint/phase1-prep` |
| Phase 2: Parallel | 3 days | `checkpoint/phase2-parallel` |
| Phase 3: Migration | 2 days | `checkpoint/phase3-migrated` |
| Phase 4: Cleanup | 1 day | `checkpoint/phase4-complete` |
| **Total** | **7 days** | |

---

## Success Metrics

### Quantitative

- [ ] Recall accuracy >= 90% on test queries
- [ ] Search latency < 500ms for typical queries
- [ ] Memory usage not increased > 20%
- [ ] Zero data loss during migration

### Qualitative

- [ ] Semantic search finds contextually relevant results
- [ ] Knowledge graph captures entity relationships correctly
- [ ] Agent diary system functional
- [ ] Developer experience maintained or improved

---

## Next Steps

1. **Review Plan**: Team review and approval
2. **Create Branch**: `git checkout -b feature/mempalace-integration`
3. **Phase 1**: Install MemPalace and create comparison tests
4. **Iterate**: Proceed through phases with validation gates
5. **Monitor**: Track success metrics throughout

---

## References

- [MemPalace Documentation](../mempalace/README.md)
- [MemPalace MCP Tools](../mempalace/mcp_server.py)
- [Nanobot Memory System (Legacy)](nanobot/agent/memory.py)
- [Migration Adapter](nanobot/agent/mempalace_adapter.py)

---

## Appendix A: Architecture Comparison

| Feature | Nanobot Old | MemPalace New |
|---------|-------------|---------------|
| Storage | File-based (MD, JSONL) | ChromaDB (vectors) + SQLite (KG) |
| Search | Grep/text search | Semantic vector search |
| Recall | Summarization (lossy) | Raw verbatim (96.6% R@5) |
| Context | Full file read | L0+L1 stack (~170 tokens) |
| Knowledge | None | Temporal graph (entity→relation→entity) |
| Agent Memory | None | Diary system (specialized) |
| API Calls | LLM summarization | Zero (local only) |

---

## Appendix B: Test Queries for Validation

```python
TEST_QUERIES = [
    # Factual recall
    "What database did I choose for the project?",
    "Who recommended using Clerk?",
    "When did we migrate from SQLite to Postgres?",
    
    # Temporal reasoning
    "What was I working on in January?",
    "What decisions were made last sprint?",
    "How has the auth strategy evolved?",
    
    # Entity relationships
    "What is Maya responsible for?",
    "Which team members work on Orion?",
    "What tools does the project use?",
    
    # Semantic search
    "performance optimization",
    "authentication flow",
    "deployment strategy"
]

async def validate_recall():
    for query in TEST_QUERIES:
        results = await adapter.search_memory(query, limit=5)
        print(f"\nQuery: {query}")
        for i, result in enumerate(results, 1):
            print(f"  {i}. {result['content'][:100]}...")
            print(f"     Relevance: {1 - result['distance']:.2%}")
```

---

**Plan Status**: DRAFT  
**Created**: 2026-04-10  
**Last Updated**: 2026-04-10  
**Author**: Claude (Sonnet 4.6)