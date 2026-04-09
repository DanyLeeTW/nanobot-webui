#!/bin/bash
# Quick Start: Migrate Nanobot to MemPalace
#
# This script performs a complete migration from Nanobot's file-based memory
# to MemPalace's semantic memory system.
#
# Usage: ./quick_start_mempalace.sh [workspace_path]

set -e  # Exit on error

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}=== Nanobot → MemPalace Migration ===${NC}"
echo ""

# Check workspace path
WORKSPACE=${1:-.}
if [ ! -d "$WORKSPACE" ]; then
    echo -e "${RED}Error: Workspace not found: $WORKSPACE${NC}"
    exit 1
fi

WORKSPACE=$(cd "$WORKSPACE" && pwd)
echo -e "Workspace: ${YELLOW}$WORKSPACE${NC}"
echo ""

# Step 1: Check prerequisites
echo -e "${GREEN}Step 1: Checking prerequisites...${NC}"

if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 not found${NC}"
    exit 1
fi

if ! python3 -c "import mempalace" 2>/dev/null; then
    echo -e "${YELLOW}MemPalace not found. Installing...${NC}"
    pip install mempalace
fi

if ! python3 -c "import mcp" 2>/dev/null; then
    echo -e "${YELLOW}MCP not found. Installing...${NC}"
    pip install mcp
fi

echo -e "${GREEN}✓ Prerequisites satisfied${NC}"
echo ""

# Step 2: Check for existing memory files
echo -e "${GREEN}Step 2: Checking for existing memory files...${NC}"

MEMORY_FILES=0
[ -f "$WORKSPACE/SOUL.md" ] && MEMORY_FILES=$((MEMORY_FILES + 1)) && echo "  - Found SOUL.md"
[ -f "$WORKSPACE/USER.md" ] && MEMORY_FILES=$((MEMORY_FILES + 1)) && echo "  - Found USER.md"
[ -f "$WORKSPACE/memory/MEMORY.md" ] && MEMORY_FILES=$((MEMORY_FILES + 1)) && echo "  - Found MEMORY.md"
[ -f "$WORKSPACE/memory/history.jsonl" ] && MEMORY_FILES=$((MEMORY_FILES + 1)) && echo "  - Found history.jsonl"

if [ $MEMORY_FILES -eq 0 ]; then
    echo -e "${YELLOW}Warning: No Nanobot memory files found${NC}"
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

echo ""

# Step 3: Create backup
echo -e "${GREEN}Step 3: Creating backup...${NC}"

BACKUP_DIR="$WORKSPACE/memory_backup_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$BACKUP_DIR"

[ -f "$WORKSPACE/SOUL.md" ] && cp "$WORKSPACE/SOUL.md" "$BACKUP_DIR/"
[ -f "$WORKSPACE/USER.md" ] && cp "$WORKSPACE/USER.md" "$BACKUP_DIR/"
[ -d "$WORKSPACE/memory" ] && cp -r "$WORKSPACE/memory" "$BACKUP_DIR/"

echo -e "${GREEN}✓ Backup created at: $BACKUP_DIR${NC}"
echo ""

# Step 4: Initialize MemPalace
echo -e "${GREEN}Step 4: Initializing MemPalace...${NC}"

if [ ! -d "$HOME/.mempalace" ]; then
    echo -e "${YELLOW}Running mempalace init...${NC}"
    mempalace init
fi

echo -e "${GREEN}✓ MemPalace initialized${NC}"
echo ""

# Step 5: Run migration
echo -e "${GREEN}Step 5: Running migration...${NC}"

MIGRATION_SCRIPT="scripts/migrate_to_mempalace.py"
if [ ! -f "$MIGRATION_SCRIPT" ]; then
    echo -e "${RED}Error: Migration script not found at $MIGRATION_SCRIPT${NC}"
    echo "Please ensure you're running from the nanobot repository root."
    exit 1
fi

python3 "$MIGRATION_SCRIPT" "$WORKSPACE"

if [ $? -ne 0 ]; then
    echo -e "${RED}✗ Migration failed${NC}"
    echo -e "${YELLOW}You can restore from backup: $BACKUP_DIR${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Migration completed successfully${NC}"
echo ""

# Step 6: Verify migration
echo -e "${GREEN}Step 6: Verifying migration...${NC}"

if [ -f "$WORKSPACE/.mempalace_migration.json" ]; then
    echo -e "${GREEN}✓ Migration metadata found${NC}"
    echo ""
    echo -e "${GREEN}=== Migration Summary ===${NC}"
    python3 -c "import json; print(json.dumps(json.load(open('$WORKSPACE/.mempalace_migration.json')), indent=2))"
else
    echo -e "${YELLOW}Warning: Migration metadata not found${NC}"
fi

echo ""

# Step 7: Next steps
echo -e "${GREEN}=== Next Steps ===${NC}"
echo ""
echo "1. Update your Nanobot configuration to use MemPalaceAdapter"
echo "   See: docs/MEMPALACE_INTEGRATION.md"
echo ""
echo "2. Test the migration:"
echo "   - Start Nanobot with a new session"
echo "   - Try searching memory: /memory-search <query>"
echo "   - Check knowledge graph: /memory-graph User"
echo ""
echo "3. If issues occur, rollback:"
echo "   - Restore from: $BACKUP_DIR"
echo "   - Remove: ~/.mempalace/palace.db"
echo ""
echo -e "${GREEN}=== Migration Complete ===${NC}"
echo -e "Backup location: ${YELLOW}$BACKUP_DIR${NC}"
echo -e "Migration log: ${YELLOW}$WORKSPACE/.mempalace_migration.json${NC}"
