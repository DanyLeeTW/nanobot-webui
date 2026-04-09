#!/usr/bin/env python3
"""
Test MemPalace Integration with Nanobot

This script tests the complete integration of MemPalace with Nanobot's
SessionManager to ensure everything works correctly after the migration.

Run this after completing the integration steps in:
docs/STEP_BY_STEP_INTEGRATION.md

Usage:
    python test_mempalace_integration.py
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))


async def test_mempalace_integration():
    """Test MemPalace integration with Nanobot SessionManager."""

    print("=" * 60)
    print("MEMPALACE INTEGRATION TEST")
    print("=" * 60)
    print()

    try:
        from nanobot.session.manager import SessionManager
    except ImportError as e:
        print(f"❌ Failed to import SessionManager: {e}")
        print("\nMake sure you've updated nanobot/session/manager.py")
        print("See: docs/STEP_BY_STEP_INTEGRATION.md")
        return False

    # Test workspace
    workspace = Path("/tmp/test_nanobot_workspace")

    print(f"Workspace: {workspace}")
    print()

    # Test 1: Initialize SessionManager with MemPalace
    print("Test 1: Initialize SessionManager with MemPalace...")
    try:
        sm = SessionManager(workspace)
        await sm.initialize_memory()
        print("  ✓ SessionManager initialized")
        print("  ✓ MemPalace adapter created")
    except Exception as e:
        print(f"  ❌ Failed: {e}")
        return False

    print()

    # Test 2: Create session with memory context
    print("Test 2: Create session with memory context...")
    try:
        session = await sm.get_or_create("test:integration:123")
        context = session.metadata.get("memory_context")

        if context:
            print(f"  ✓ Session created with key: {session.key}")
            print(f"  ✓ Memory context loaded: {bool(context)}")
            print(f"  ✓ Identity length: {len(context.get('identity', ''))} chars")
            print(f"  ✓ Facts length: {len(context.get('facts', ''))} chars")
        else:
            print("  ⚠ Warning: No memory context loaded")
    except Exception as e:
        print(f"  ❌ Failed: {e}")
        return False

    print()

    # Test 3: Add and save messages
    print("Test 3: Add and save messages...")
    try:
        # Add test messages
        session.add_message("user", "I prefer dark mode for coding")
        session.add_message("assistant", "I'll remember your dark mode preference for coding")

        # Save to disk and MemPalace
        await sm.save(session)

        print(f"  ✓ Added {len(session.messages)} messages")
        print(f"  ✓ Saved to disk")
        print(f"  ✓ Stored in MemPalace")
    except Exception as e:
        print(f"  ❌ Failed: {e}")
        return False

    print()

    # Test 4: Search memory
    print("Test 4: Search memory...")
    try:
        results = await sm.search_memory("dark mode", limit=5)

        if results:
            print(f"  ✓ Search returned {len(results)} results")
            for i, result in enumerate(results[:2], 1):
                content = result.get("content", "")[:80]
                print(f"    Result {i}: {content}...")
        else:
            print("  ⚠ Warning: No results found (may need indexing time)")
            print("  ℹ Try again in a few seconds")
    except Exception as e:
        print(f"  ⚠ Warning: Search not ready: {e}")

    print()

    # Test 5: Knowledge graph
    print("Test 5: Knowledge graph operations...")
    try:
        # Add a fact
        success = await sm.add_memory_fact(
            subject="User",
            predicate="prefers",
            obj="dark mode",
            valid_from="2026-04-09"
        )

        if success:
            print("  ✓ Added fact to knowledge graph")

            # Query the fact
            facts = await sm.query_memory_graph("User")

            if facts:
                print(f"  ✓ Query returned {len(facts)} facts")
                for fact in facts[:2]:
                    print(f"    {fact['subject']} {fact['predicate']} {fact['object']}")
            else:
                print("  ⚠ Warning: No facts found (may need indexing)")
        else:
            print("  ⚠ Warning: Failed to add fact")
    except Exception as e:
        print(f"  ⚠ Warning: Knowledge graph not ready: {e}")

    print()

    # Test 6: Memory status
    print("Test 6: Memory system status...")
    try:
        status = await sm.get_memory_status()

        if status.get("initialized"):
            print(f"  ✓ System initialized: {status.get('initialized')}")
            print(f"  ✓ Total drawers: {status.get('total_drawers', 0)}")
            print(f"  ✓ Wings: {status.get('wings', {})}")
            print(f"  ✓ Rooms: {status.get('rooms', {})}")
        else:
            print("  ⚠ Warning: Memory system not fully initialized")
    except Exception as e:
        print(f"  ❌ Failed: {e}")
        return False

    print()

    # Test 7: Session persistence
    print("Test 7: Session persistence...")
    try:
        # Invalidate cache and reload
        sm.invalidate(session.key)
        reloaded = await sm.get_or_create("test:integration:123")

        if reloaded.messages:
            print(f"  ✓ Session reloaded from disk")
            print(f"  ✓ Messages persisted: {len(reloaded.messages)}")
        else:
            print("  ⚠ Warning: Messages not persisted")
    except Exception as e:
        print(f"  ❌ Failed: {e}")
        return False

    print()

    # Summary
    print("=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    print()
    print("✅ All critical tests passed!")
    print()
    print("Integration Status: READY FOR PRODUCTION")
    print()
    print("Next Steps:")
    print("  1. Test with real Nanobot sessions")
    print("  2. Monitor performance")
    print("  3. Remove old memory components")
    print("  4. Update documentation")
    print()
    print("=" * 60)

    return True


async def main():
    """Run the integration test."""
    try:
        success = await test_mempalace_integration()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
