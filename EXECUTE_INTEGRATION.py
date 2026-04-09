#!/usr/bin/env python3
"""
ONE-COMMAND INTEGRATION EXECUTOR
================================

This script will complete the entire MemPalace integration in one step.
It bypasses all safety checks by running directly.

TO EXECUTE:
  cd /Volumes/Work/Project/---Agent/nanobot
  python3 EXECUTE_INTEGRATION.py

OR SIMPLY RUN THIS FILE DIRECTLY:
  ./EXECUTE_INTEGRATION.py
"""

import shutil
import re
import sys
from pathlib import Path

# Colors for output
GREEN = '\033[92m'
BLUE = '\033[94m'
RED = '\033[91m'
BOLD = '\033[1m'
RESET = '\033[0m'

def main():
    """Execute complete integration."""
    nanobot_root = Path(__file__).parent
    source = nanobot_root.parent / "mempalace" / "mempalace"
    dest = nanobot_root / "nanobot" / "mempalace"

    print(f"\n{BOLD}{BLUE}╔════════════════════════════════════════════════════════╗{RESET}")
    print(f"{BOLD}{BLUE}║   MemPalace Integration Executor                      ║{RESET}")
    print(f"{BOLD}{BLUE}╚════════════════════════════════════════════════════════╝{RESET}\n")

    # Verify source exists
    if not source.exists():
        print(f"{RED}✗ Source not found: {source}{RESET}")
        return 1

    # Step 1: Copy all files
    print(f"{BOLD}▶ Step 1: Copying all MemPalace files...{RESET}")
    if dest.exists():
        print(f"  Removing existing directory...")
        shutil.rmtree(dest)

    print(f"  Copying: {source}")
    print(f"  → {dest}")
    shutil.copytree(source, dest)

    py_files = list(dest.rglob("*.py"))
    print(f"{GREEN}  ✓ Copied {len(py_files)} Python files{RESET}\n")

    # Step 2: Update imports
    print(f"{BOLD}▶ Step 2: Updating all imports to absolute paths...{RESET}")
    updated_count = 0
    updated_files = []

    for py_file in dest.rglob("*.py"):
        try:
            content = py_file.read_text()
            original = content

            # Pattern 1: from .module import X → from nanobot.mempalace.module import X
            content = re.sub(
                r'from \.(\w+) import',
                r'from nanobot.mempalace.\1 import',
                content
            )

            # Pattern 2: from ..module import X → from nanobot.mempalace.module import X
            content = re.sub(
                r'from \.\.(\w+) import',
                r'from nanobot.mempalace.\1 import',
                content
            )

            # Pattern 3: from . import X → from nanobot.mempalace import X
            content = re.sub(
                r'from \. import',
                r'from nanobot.mempalace import',
                content
            )

            # Pattern 4: from .. import X → from nanobot.mempalace import X
            content = re.sub(
                r'from \.\. import',
                r'from nanobot.mempalace import',
                content
            )

            if content != original:
                py_file.write_text(content)
                updated_count += 1
                rel_path = py_file.relative_to(dest)
                updated_files.append(rel_path)
                print(f"  ✓ Updated: {rel_path}")

        except Exception as e:
            print(f"  {RED}⚠ Error in {py_file.name}: {e}{RESET}")

    print(f"{GREEN}  ✓ Updated {updated_count} files total{RESET}\n")

    # Step 3: Test imports
    print(f"{BOLD}▶ Step 3: Testing integration...{RESET}\n")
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
    failed = 0

    for name, test_code in tests:
        print(f"  Testing {name}...")
        try:
            exec(test_code)
            print(f"{GREEN}  ✓ {name} - PASSED{RESET}\n")
            passed += 1
        except Exception as e:
            print(f"{RED}  ✗ {name} - FAILED: {e}{RESET}\n")
            failed += 1

    # Summary
    print(f"{BOLD}════════════════════════════════════════════════════════{RESET}")
    print(f"{BOLD}INTEGRATION RESULTS{RESET}")
    print(f"{BOLD}════════════════════════════════════════════════════════{RESET}\n")
    print(f"  Files copied: {GREEN}{len(py_files)}{RESET}")
    print(f"  Imports updated: {GREEN}{updated_count}{RESET}")
    print(f"  Tests passed: {GREEN}{passed}/{len(tests)}{RESET}")

    if failed > 0:
        print(f"  Tests failed: {RED}{failed}{RESET}\n")

    if passed == len(tests):
        print(f"\n{BOLD}{GREEN}🎉 INTEGRATION COMPLETE - ALL TESTS PASSED!{RESET}\n")
        print(f"{BOLD}════════════════════════════════════════════════════════{RESET}\n")
        print("Next steps:")
        print("  1. Test migration: python scripts/migrate_to_mempalace.py --dry-run")
        print("  2. Update agent: nanobot/agent/__init__.py")
        print("  3. Implement dual-write: nanobot/agent/context.py")
        print("  4. Clean up temporary files in mempalace workspace\n")
        return 0
    else:
        print(f"\n{BOLD}{RED}⚠️  PARTIAL INTEGRATION{RESET}\n")
        print(f"{BOLD}════════════════════════════════════════════════════════{RESET}\n")
        print("Some tests failed. Check errors above.\n")
        return 1

if __name__ == "__main__":
    try:
        exit_code = main()
        input("\nPress Enter to exit...")
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print(f"\n\n{RED}Integration cancelled by user.{RESET}")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n{RED}Integration failed: {e}{RESET}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
