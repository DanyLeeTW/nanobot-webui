#!/bin/bash
# Complete MemPalace Integration Script
# This script copies all files and updates imports

set -e  # Exit on error

NANOBOT_DIR="/Volumes/Work/Project/---Agent/nanobot"
MEMPALACE_SRC="/Volumes/Work/Project/---Agent/mempalace/mempalace"
MEMPALACE_DST="$NANOBOT_DIR/nanobot/mempalace"

echo "╔════════════════════════════════════════════════════════╗"
echo "║   MemPalace Integration Script                        ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""

# Step 1: Copy all files
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 1: Copying MemPalace files..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if [ -d "$MEMPALACE_DST" ]; then
    echo "Removing existing mempalace directory..."
    rm -rf "$MEMPALACE_DST"
fi

echo "Copying $MEMPALACE_SRC -> $MEMPALACE_DST..."
cp -r "$MEMPALACE_SRC" "$MEMPALACE_DST"

# Count files
PY_COUNT=$(find "$MEMPALACE_DST" -name "*.py" -type f | wc -l)
DIR_COUNT=$(find "$MEMPALACE_DST" -type d | wc -l)
TOTAL_SIZE=$(du -sh "$MEMPALACE_DST" | cut -f1)

echo "✓ Copied $PY_COUNT Python files"
echo "✓ Created $DIR_COUNT directories"
echo "✓ Total size: $TOTAL_SIZE"
echo ""

# Step 2: Update imports
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 2: Updating imports to absolute paths..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

cd "$NANOBOT_DIR"
python3 update_imports.py

echo ""

# Step 3: Test imports
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 3: Testing integration..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

echo "→ Testing basic import..."
python3 -c "from nanobot.mempalace import __version__; print(f'  ✓ Version: {__version__}')"

echo "→ Testing MCP server..."
python3 -c "from nanobot.mempalace.mcp_server import TOOLS; print(f'  ✓ MCP Tools: {len(TOOLS)}')"

echo "→ Testing adapter..."
python3 -c "from nanobot.agent.mempalace_adapter import MemPalaceAdapter; print('  ✓ Adapter: OK')"

echo ""
echo "════════════════════════════════════════════════════════"
echo "🎉 INTEGRATION COMPLETE"
echo "════════════════════════════════════════════════════════"
echo ""
echo "Next steps:"
echo "  1. Test migration: python scripts/migrate_to_mempalace.py --dry-run"
echo "  2. Run migration: python scripts/migrate_to_mempalace.py ."
echo "  3. Update agent imports: nanobot/agent/__init__.py"
echo "  4. Implement dual-write in nanobot/agent/context.py"
echo ""
