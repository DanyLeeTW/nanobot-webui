#!/usr/bin/env python3
"""
Quick Integration Check - Verify MemPalace integration status
"""

import sys
from pathlib import Path

def check_integration():
    """Check integration status and provide recommendations."""

    nanobot_root = Path(__file__).parent
    mempalace_dir = nanobot_root / "nanobot" / "mempalace"
    source_dir = nanobot_root.parent / "mempalace" / "mempalace"

    print("╔════════════════════════════════════════════════════════╗")
    print("║   MemPalace Integration Status Check                  ║")
    print("╚════════════════════════════════════════════════════════╝")
    print()

    # Check source
    if not source_dir.exists():
        print(f"❌ Source directory not found: {source_dir}")
        return 1

    source_files = list(source_dir.rglob("*.py"))
    print(f"📦 Source: {len(source_files)} Python files available")
    print(f"   Location: {source_dir}")
    print()

    # Check destination
    if not mempalace_dir.exists():
        print(f"❌ Destination directory not found: {mempalace_dir}")
        print(f"   Run: python copy_mempalace.py")
        return 1

    dest_files = list(mempalace_dir.rglob("*.py"))
    print(f"📍 Destination: {len(dest_files)} Python files copied")
    print(f"   Location: {mempalace_dir}")
    print()

    # Check completion
    completion = (len(dest_files) / len(source_files)) * 100 if source_files else 0
    print(f"📊 Integration Progress: {completion:.0f}%")
    print()

    # List missing files
    if len(dest_files) < len(source_files):
        source_names = {f.relative_to(source_dir) for f in source_files}
        dest_names = {f.relative_to(mempalace_dir) for f in dest_files}
        missing = sorted(source_names - dest_names)

        print(f"❌ Missing Files ({len(missing)}):")
        for f in missing[:10]:  # Show first 10
            print(f"   - {f}")
        if len(missing) > 10:
            print(f"   ... and {len(missing) - 10} more")
        print()

    # Check imports
    print("🔍 Checking for relative imports...")
    relative_import_files = []
    for py_file in mempalace_dir.rglob("*.py"):
        try:
            content = py_file.read_text()
            if "from ." in content or "from .." in content:
                relative_import_files.append(py_file.relative_to(mempalace_dir))
        except:
            pass

    if relative_import_files:
        print(f"⚠️  Found relative imports in {len(relative_import_files)} files:")
        for f in relative_import_files[:5]:
            print(f"   - {f}")
        if len(relative_import_files) > 5:
            print(f"   ... and {len(relative_import_files) - 5} more")
        print(f"   Run: python update_imports.py")
        print()

    # Test imports
    print("🧪 Testing imports...")
    tests = [
        ("Version", "from nanobot.mempalace import __version__"),
        ("Config", "from nanobot.mempalace.config import MempalaceConfig"),
        ("Searcher", "from nanobot.mempalace.searcher import search"),
        ("MCP Server", "from nanobot.mempalace.mcp_server import TOOLS"),
        ("Adapter", "from nanobot.agent.mempalace_adapter import MemPalaceAdapter"),
    ]

    passed = 0
    for name, test_code in tests:
        try:
            exec(test_code)
            print(f"   ✅ {name}")
            passed += 1
        except Exception as e:
            print(f"   ❌ {name}: {e}")

    print()

    # Summary
    print("════════════════════════════════════════════════════════")
    if completion == 100 and passed == len(tests):
        print("✅ INTEGRATION COMPLETE - All files copied and imports working")
        print()
        print("Next steps:")
        print("  1. Run migration: python scripts/migrate_to_mempalace.py --dry-run")
        print("  2. Update agent: nanobot/agent/__init__.py")
        print("  3. Implement dual-write: nanobot/agent/context.py")
        return 0
    else:
        print("⚠️  INTEGRATION INCOMPLETE")
        print()
        print("Recommended actions:")
        if len(dest_files) < len(source_files):
            print("  1. Copy missing files: python copy_mempalace.py")
        if relative_import_files:
            print("  2. Update imports: python update_imports.py")
        print("  3. Run this check again: python check_integration.py")
        return 1

if __name__ == "__main__":
    try:
        sys.exit(check_integration())
    except KeyboardInterrupt:
        print("\n\nCheck cancelled.")
        sys.exit(1)
