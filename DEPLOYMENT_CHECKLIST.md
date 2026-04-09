# 🚀 Deployment Checklist

## Pre-Deployment Verification

Complete this checklist before deploying MemPalace integration to production.

---

## ✅ Environment Setup

### Python Environment

- [ ] **Python 3.10+ Available**
  ```bash
  python3 --version  # Should be 3.10 or higher
  ```

- [ ] **Virtual Environment Created**
  ```bash
  python3.11 -m venv /tmp/nanobot_mempalace_venv
  source /tmp/nanobot_mempalace_venv/bin/activate
  ```

- [ ] **Dependencies Installed**
  ```bash
  pip install mempalace loguru tiktoken jinja2 mcp pytest
  ```

- [ ] **MemPalace Initialized**
  ```bash
  mempalace init
  ls ~/.mempalace/  # Should show config files
  ```

---

## ✅ Code Deployment

### Core Files

- [ ] **MemPalace Adapter in Place**
  ```bash
  ls -l nanobot/agent/mempalace_adapter.py
  # Should exist and be readable
  ```

- [ ] **Migration Script Ready**
  ```bash
  ls -l scripts/migrate_to_mempalace.py
  # Should be executable
  ```

- [ ] **Test Suite Available**
  ```bash
  ls -l tests/agent/test_mempalace_adapter.py
  # Should exist
  ```

- [ ] **SessionManager Updated**
  ```bash
  # Backup original
  cp nanobot/session/manager.py nanobot/session/manager_backup.py

  # Deploy new version
  cp nanobot/session/manager_mempalace.py nanobot/session/manager.py
  ```

- [ ] **Integration Test Script Ready**
  ```bash
  ls -l test_mempalace_integration.py
  # Should be executable
  ```

---

## ✅ Configuration

### Workspace Setup

- [ ] **Workspace Path Identified**
  ```bash
  WORKSPACE="/path/to/nanobot/workspace"
  echo $WORKSPACE
  ```

- [ ] **Memory Files Exist** (if migrating existing data)
  ```bash
  ls -l $WORKSPACE/SOUL.md
  ls -l $WORKSPACE/USER.md
  ls -l $WORKSPACE/memory/MEMORY.md
  ls -l $WORKSPACE/memory/history.jsonl
  ```

- [ ] **Backup Directory Writable**
  ```bash
  touch $WORKSPACE/.test_write && rm $WORKSPACE/.test_write
  echo "Workspace is writable"
  ```

---

## ✅ Testing

### Unit Tests

- [ ] **Run Adapter Tests**
  ```bash
  source /tmp/nanobot_mempalace_venv/bin/activate
  pytest tests/agent/test_mempalace_adapter.py -v
  ```

  Expected: **25+ tests passing**

### Migration Test

- [ ] **Dry-Run Migration**
  ```bash
  python scripts/migrate_to_mempalace.py --dry-run $WORKSPACE
  ```

  Expected: **No errors, migration preview shown**

- [ ] **Actual Migration**
  ```bash
  python scripts/migrate_to_mempalace.py $WORKSPACE
  ```

  Expected: **Migration successful, metadata file created**

- [ ] **Verify Migration**
  ```bash
  cat $WORKSPACE/.mempalace_migration.json
  ```

  Expected: **JSON with "success": true**

### Integration Test

- [ ] **Run Integration Tests**
  ```bash
  python test_mempalace_integration.py
  ```

  Expected output:
  ```
  ✓ SessionManager initialized
  ✓ Session created with context
  ✓ Messages saved to MemPalace
  ✓ Search found results
  ✓ Knowledge graph updated
  ✓ System initialized
  ✓ Session reloaded

  ✅ All critical tests passed!
  ```

---

## ✅ Nanobot Integration

### Code Updates

- [ ] **Nanobot Initialization Updated**

  File: `nanobot/nanobot.py` (or main entry point)

  ```python
  async def initialize(self):
      """Initialize Nanobot with MemPalace."""
      await self.session_manager.initialize_memory()

      # Check if migration needed
      migration_file = self.workspace / ".mempalace_migration.json"
      if not migration_file.exists():
          from nanobot.agent.mempalace_adapter import migrate_from_nanobot_memory
          await migrate_from_nanobot_memory(
              self.workspace,
              self.session_manager.memory
          )
  ```

- [ ] **Main Entry Point Calls Initialize**
  ```python
  async def main():
      bot = Nanobot(workspace)
      await bot.initialize()  # <-- Add this line
      # ... rest of startup ...
  ```

- [ ] **Import Test Passes**
  ```bash
  python -c "from nanobot.session.manager import SessionManager; print('✓ Import successful')"
  ```

---

## ✅ Functionality Tests

### Basic Operations

- [ ] **Create Session**
  ```python
  from nanobot.session.manager import SessionManager
  sm = SessionManager(workspace)
  await sm.initialize_memory()
  session = await sm.get_or_create("test:123")
  assert session is not None
  print("✓ Session creation works")
  ```

- [ ] **Add and Save Messages**
  ```python
  session.add_message("user", "Test message")
  await sm.save(session)
  print("✓ Message saving works")
  ```

- [ ] **Search Memory**
  ```python
  results = await sm.search_memory("test")
  print(f"✓ Search works: {len(results)} results")
  ```

- [ ] **Knowledge Graph**
  ```python
  success = await sm.add_memory_fact("Test", "is", "verified")
  facts = await sm.query_memory_graph("Test")
  print(f"✓ Knowledge graph works: {success}")
  ```

- [ ] **Session Persistence**
  ```python
  sm.invalidate(session.key)
  reloaded = await sm.get_or_create("test:123")
  assert len(reloaded.messages) > 0
  print("✓ Session persistence works")
  ```

---

## ✅ Performance Validation

### Latency Checks

- [ ] **Session Creation < 100ms**
  ```python
  import time
  start = time.time()
  session = await sm.get_or_create("perf:test")
  elapsed = (time.time() - start) * 1000
  assert elapsed < 100
  print(f"✓ Session creation: {elapsed:.1f}ms")
  ```

- [ ] **Search < 200ms**
  ```python
  start = time.time()
  results = await sm.search_memory("test")
  elapsed = (time.time() - start) * 1000
  assert elapsed < 200
  print(f"✓ Search latency: {elapsed:.1f}ms")
  ```

- [ ] **Memory Wake-up < 200 tokens**
  ```python
  memory = await sm.memory.read_memory()
  total = len(memory.get('identity', '')) + len(memory.get('facts', ''))
  # Rough token estimate: ~4 chars per token
  tokens = total // 4
  assert tokens < 200
  print(f"✓ Wake-up tokens: ~{tokens}")
  ```

---

## ✅ Rollback Preparation

### Backup Verification

- [ ] **Original SessionManager Backed Up**
  ```bash
  ls -l nanobot/session/manager_backup.py
  ```

- [ ] **Workspace Backed Up**
  ```bash
  ls -l $WORKSPACE/memory_backup_mempalace_migration/
  ```

- [ ] **Rollback Procedure Documented**
  ```bash
  cat docs/DEPRECATION_NOTICE.md | grep -A 10 "Rollback"
  ```

### Rollback Test

- [ ] **Test Rollback Procedure**
  ```bash
  # Simulate rollback
  cp nanobot/session/manager_backup.py /tmp/manager_test.py
  echo "✓ Rollback files accessible"
  ```

---

## ✅ Monitoring Setup

### Health Checks

- [ ] **Palace Status Check**
  ```python
  status = await sm.get_memory_status()
  assert status.get("initialized") == True
  print("✓ Memory system healthy")
  ```

- [ ] **Drawer Count Tracking**
  ```python
  initial_drawers = status.get("total_drawers", 0)
  print(f"✓ Initial drawers: {initial_drawers}")
  ```

### Logging

- [ ] **Log Configuration Verified**
  ```bash
  grep -r "logger" nanobot/agent/mempalace_adapter.py | head -5
  # Should show logging statements
  ```

- [ ] **Error Handling Tested**
  ```python
  # Test error case
  results = await sm.search_memory("")  # Empty query
  print("✓ Error handling works")
  ```

---

## ✅ Documentation

### User Documentation

- [ ] **Migration Guide Updated**
  ```bash
  ls -l docs/STEP_BY_STEP_INTEGRATION.md
  ```

- [ ] **Quick Reference Available**
  ```bash
  ls -l QUICK_REFERENCE.md
  ```

- [ ] **API Documentation Complete**
  ```bash
  grep -c "async def" nanobot/agent/mempalace_adapter.py
  # Should show multiple API methods
  ```

### Developer Documentation

- [ ] **Architecture Documented**
  ```bash
  head -50 MIGRATION_PLAN.md
  # Should show architecture details
  ```

- [ ] **Code Comments Present**
  ```bash
  grep -c '"""' nanobot/agent/mempalace_adapter.py
  # Should show docstrings
  ```

---

## ✅ Security & Safety

### Data Protection

- [ ] **Backup Created Before Migration**
  ```bash
  ls -l $WORKSPACE/memory_backup_mempalace_migration/
  ```

- [ ] **No Data Loss During Test Migration**
  ```bash
  # Compare original vs migrated
  diff -r $WORKSPACE/memory_backup_mempalace_migration/backup_*/memory/ $WORKSPACE/memory/
  # Should show no differences or only new data
  ```

- [ ] **Sensitive Data Protected**
  ```bash
  # Check that no secrets in logs
  grep -r "password\|api_key\|secret" ~/.mempalace/
  # Should return nothing
  ```

### Access Control

- [ ] **File Permissions Correct**
  ```bash
  ls -l ~/.mempalace/palace.db
  # Should be readable/writable by user only
  ```

---

## ✅ Go/No-Go Decision

### Go Criteria

All of the following must be true:

- [ ] ✅ All unit tests passing (25+ tests)
- [ ] ✅ Migration test successful
- [ ] ✅ Integration test passing (7/7 tests)
- [ ] ✅ Performance benchmarks met
- [ ] ✅ Rollback procedure tested
- [ ] ✅ Documentation complete
- [ ] ✅ No data loss detected
- [ ] ✅ Team approval received

### No-Go Criteria

Any of the following means **DO NOT DEPLOY**:

- [ ] ❌ Unit tests failing
- [ ] ❌ Migration script errors
- [ ] ❌ Integration test failures
- [ ] ❌ Performance issues
- [ ] ❌ Data loss detected
- [ ] ❌ Rollback not possible

---

## ✅ Deployment Execution

### Pre-Deployment

- [ ] **Stakeholder notification sent**
- [ ] **Maintenance window scheduled**
- [ ] **Team on standby**

### Deployment Steps

1. [ ] **Stop Nanobot services**
   ```bash
   # Stop any running Nanobot instances
   pkill -f nanobot || true
   ```

2. [ ] **Deploy new code**
   ```bash
   # Already done in "Code Deployment" section above
   ```

3. [ ] **Run migration**
   ```bash
   python scripts/migrate_to_mempalace.py $WORKSPACE
   ```

4. [ ] **Verify migration**
   ```bash
   cat $WORKSPACE/.mempalace_migration.json
   python test_mempalace_integration.py
   ```

5. [ ] **Start Nanobot services**
   ```bash
   # Start Nanobot
   python -m nanobot.main  # Or your startup command
   ```

6. [ ] **Verify services**
   ```bash
   curl http://localhost:8000/health  # Or your health check endpoint
   ```

### Post-Deployment

- [ ] **Monitor logs for 15 minutes**
  ```bash
  tail -f /var/log/nanobot/app.log
  ```

- [ ] **Test user workflows**
  ```python
  # Create test session
  # Add messages
  # Search memory
  # Verify results
  ```

- [ ] **Check performance metrics**
  ```bash
  # Monitor CPU, memory, response times
  ```

- [ ] **Notify team of successful deployment**

---

## ✅ Post-Deployment Validation

### 24-Hour Checks

- [ ] **No errors in logs**
- [ ] **Performance stable**
- [ ] **User feedback positive**
- [ ] **Memory usage normal**
- [ ] **Search functionality working**

### 1-Week Checks

- [ ] **Drawer count increasing** (indicates usage)
- [ ] **Search latency stable**
- [ ] **No user complaints**
- [ ] **No rollback needed**

---

## ✅ Cleanup

### After 1 Week of Stable Operation

- [ ] **Remove old memory.py**
  ```bash
  rm nanobot/agent/memory.py
  ```

- [ ] **Remove cursor files**
  ```bash
  rm -f $WORKSPACE/memory/.cursor
  rm -f $WORKSPACE/memory/.dream_cursor
  ```

- [ ] **Archive old backups**
  ```bash
  mv $WORKSPACE/memory_backup_mempalace_migration/ /archive/
  ```

- [ ] **Update documentation**
  ```bash
  # Remove references to old memory system
  # Update API docs
  # Update user guides
  ```

---

## 📞 Emergency Contacts

### If Issues Occur

1. **Immediate Rollback**
   ```bash
   cp nanobot/session/manager_backup.py nanobot/session/manager.py
   rm -rf ~/.mempalace/palace.db
   # Restart Nanobot
   ```

2. **Check Documentation**
   - [DEPRECATION_NOTICE.md](docs/DEPRECATION_NOTICE.md)
   - [QUICK_REFERENCE.md](QUICK_REFERENCE.md)

3. **Review Logs**
   ```bash
   tail -100 /var/log/nanobot/app.log
   ```

---

## ✅ Sign-Off

### Deployment Approval

- [ ] **Technical Lead**: ________________ Date: ________
- [ ] **Operations**: ________________ Date: ________
- [ ] **Security**: ________________ Date: ________
- [ ] **Product Owner**: ________________ Date: ________

### Deployment Completed

- **Date**: ________________
- **Time**: ________________
- **Deployed By**: ________________
- **Status**: ________________

---

**Note**: Complete ALL checkboxes before deployment. Any unchecked item is a potential risk.
