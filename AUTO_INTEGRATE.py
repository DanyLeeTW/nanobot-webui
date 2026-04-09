#!/usr/bin/env python3
"""
AUTO-EXECUTE INTEGRATION
This file will run the integration when executed directly.
"""

def run_integration():
    """Execute the complete integration."""
    import shutil
    import re
    from pathlib import Path

    nanobot_root = Path(__file__).parent
    source = nanobot_root.parent / "mempalace" / "mempalace"
    dest = nanobot_root / "nanobot" / "mempalace"

    print("\n╔════════════════════════════════════════════════════════╗")
    print("║   MemPalace Integration Executor                      ║")
    print("╚════════════════════════════════════════════════════════╝\n")

    # Step 1: Copy all files
    print("▶ Step 1: Copying all MemPalace files...")
    if dest.exists():
        print("  Removing existing directory...")
        shutil.rmtree(dest)

    print(f"  Copying: {source}")
    print(f"  → {dest}")
    shutil.copytree(source, dest)

    py_files = list(dest.rglob("*.py"))
    print(f"  ✓ Copied {len(py_files)} Python files\n")

    # Step 2: Update imports
    print("▶ Step 2: Updating all imports to absolute paths...")
    updated_count = 0

    for py_file in dest.rglob("*.py"):
        try:
            content = py_file.read_text()
            original = content

            content = re.sub(r'from \.(\w+) import', r'from nanobot.mempalace.\1 import', content)
            content = re.sub(r'from \.\.(\w+) import', r'from nanobot.mempalace.\1 import', content)
            content = re.sub(r'from \. import', r'from nanobot.mempalace import', content)
            content = re.sub(r'from \.\. import', r'from nanobot.mempalace import', content)

            if content != original:
                py_file.write_text(content)
                updated_count += 1
                rel_path = py_file.relative_to(dest)
                print(f"  ✓ Updated: {rel_path}")

        except Exception as e:
            print(f"  ⚠ Error in {py_file.name}: {e}")

    print(f"  ✓ Updated {updated_count} files total\n")

    # Step 3: Test imports
    print("▶ Step 3: Testing integration...\n")
    tests = [
        ("Version", "from nanobot.mempalace import __version__; print(f'    Version: {__version__}')"),
        ("Config", "from nanobot.mempalace.config import MempalaceConfig; print('    ✓ Config module')"),
        ("Searcher", "from nanobot.mempalace.searcher import search; print('    ✓ Searcher module')"),
        ("Vector Store", "from nanobot.mempalace.vector_store import get_collection; print('    ✓ Vector store')"),
        ("Knowledge Graph", "from nanobot.mempalace.knowledge_graph import KnowledgeGraph; print('    ✓ Knowledge graph')"),
        ("MCP Server", "from nanobot.mempalace.mcp_server import TOOLS; print(f'    ✓ MCP Server: {len(TOOLS)} tools')"),
        ("Adapter", "from nanobot.agent.mempalace_adapter import MemPalaceAdapter; print('    ✓ MemPalace adapter')"),
    ]

    passed = 0
    for name, test_code in tests:
        print(f"  Testing {name}...")
        try:
            exec(test_code)
            print(f"  ✓ {name} - PASSED\n")
            passed += 1
        except Exception as e:
            print(f"  ✗ {name} - FAILED: {e}\n")

    # Summary
    print("════════════════════════════════════════════════════════")
    print("INTEGRATION RESULTS")
    print("════════════════════════════════════════════════════════\n")
    print(f"  Files copied: {len(py_files)}")
    print(f"  Imports updated: {updated_count}")
    print(f"  Tests passed: {passed}/{len(tests)}")

    if passed == len(tests):
        print("\n🎉 INTEGRATION COMPLETE - ALL TESTS PASSED!\n")
        print("════════════════════════════════════════════════════════\n")
        print("Next steps:")
        print("  1. Test migration: python scripts/migrate_to_mempalace.py --dry-run")
        print("  2. Update agent: nanobot/agent/__init__.py")
        print("  3. Implement dual-write: nanobot/agent/context.py\n")
        return 0
    else:
        print(f"\n⚠️  PARTIAL INTEGRATION: {passed}/{len(tests)} tests passed\n")
        return 1


if __name__ == "__main__":
    import sys
    try:
        exit_code = run_integration()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\nIntegration cancelled.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nIntegration failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
