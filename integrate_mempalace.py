#!/usr/bin/env python3
"""Complete MemPalace integration into nanobot."""

import subprocess
import sys

def run_command(cmd: str, description: str) -> bool:
    """Run a command and report results."""
    print(f"\n{'='*60}")
    print(f"▶ {description}")
    print(f"  Command: {cmd}")
    print(f"{'='*60}")

    result = subprocess.run(cmd, shell=True, capture_output=False)

    if result.returncode == 0:
        print(f"✓ {description} - SUCCESS")
        return True
    else:
        print(f"✗ {description} - FAILED (exit code: {result.returncode})")
        return False

def main():
    """Execute complete integration."""
    print("╔════════════════════════════════════════════════════════╗")
    print("║   MemPalace Integration for Nanobot                   ║")
    print("╚════════════════════════════════════════════════════════╝")

    steps = [
        ("python copy_mempalace.py", "Step 1: Copy MemPalace files"),
        ("python update_imports.py", "Step 2: Update imports to absolute paths"),
        ("python -c \"from nanobot.mempalace import __version__; print(f'Version: {__version__}')\"", "Step 3: Test basic import"),
        ("python -c \"from nanobot.mempalace.mcp_server import TOOLS; print(f'MCP Tools: {len(TOOLS)}')\"", "Step 4: Test MCP server"),
        ("python -c \"from nanobot.agent.mempalace_adapter import MemPalaceAdapter; print('Adapter: OK')\"", "Step 5: Test adapter import"),
    ]

    success_count = 0
    for cmd, desc in steps:
        if run_command(cmd, desc):
            success_count += 1
        else:
            print(f"\n❌ Integration stopped at: {desc}")
            print("Fix the error before proceeding.")
            return 1

    print("\n" + "="*60)
    print(f"🎉 INTEGRATION COMPLETE: {success_count}/{len(steps)} steps passed")
    print("="*60)
    print("\nNext steps:")
    print("  1. Test the migration script: python scripts/migrate_to_mempalace.py --dry-run")
    print("  2. Run actual migration: python scripts/migrate_to_mempalace.py .")
    print("  3. Update agent imports in nanobot/agent/__init__.py")
    print("  4. Clean up temporary files in mempalace workspace")

    return 0

if __name__ == "__main__":
    try:
        exit(main())
    except KeyboardInterrupt:
        print("\n\nIntegration cancelled by user.")
        sys.exit(1)
