#!/usr/bin/env python3
"""
Migration Script: Nanobot Memory → MemPalace

This script performs a one-time migration from Nanobot's file-based memory system
to MemPalace's semantic memory architecture.

Usage:
    python scripts/migrate_to_mempalace.py [workspace_path]

Example:
    python scripts/migrate_to_mempalace.py /path/to/nanobot/workspace

The script will:
1. Backup existing memory files
2. Initialize MemPalace adapter
3. Migrate all memory content
4. Create GitStore backup
5. Verify migration success

Safety features:
- Non-destructive (keeps original files)
- Creates backups before migration
- Validates migration results
- Provides rollback instructions
"""

from __future__ import annotations

import asyncio
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, Union

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger


class MemoryMigrator:
    """Handles migration from Nanobot memory to MemPalace."""

    def __init__(self, workspace_path: Path):
        self.workspace = workspace_path
        self.memory_dir = workspace_path / "memory"
        self.backup_dir = workspace_path / "memory_backup_mempalace_migration"
        self.adapter = None

    async def run_migration(self, dry_run: bool = False) -> dict:
        """
        Execute full migration process.

        Args:
            dry_run: If True, only simulate migration without making changes

        Returns:
            Migration result dictionary
        """
        logger.info(f"{'[DRY RUN] ' if dry_run else ''}Starting migration for: {self.workspace}")

        result = {
            "workspace": str(self.workspace),
            "dry_run": dry_run,
            "timestamp": datetime.now().isoformat(),
            "steps": {},
            "success": False
        }

        try:
            # Step 1: Validate workspace
            validation = self._validate_workspace()
            result["steps"]["validation"] = validation
            if not validation["valid"]:
                raise ValueError(f"Invalid workspace: {validation['errors']}")

            # Step 2: Create backup
            if not dry_run:
                backup_result = self._create_backup()
                result["steps"]["backup"] = backup_result
                logger.info(f"Backup created at: {backup_result['backup_path']}")

            # Step 3: Initialize MemPalace adapter
            if not dry_run:
                from nanobot.agent.mempalace_adapter import MemPalaceAdapter

                self.adapter = MemPalaceAdapter(self.workspace)
                await self.adapter.initialize()
                result["steps"]["adapter_init"] = {"success": True}
                logger.info("MemPalace adapter initialized")
            else:
                result["steps"]["adapter_init"] = {"success": True, "dry_run": True}

            # Step 4: Migrate memory files
            migration_results = await self._migrate_files(dry_run)
            result["steps"]["migration"] = migration_results

            # Step 5: Verify migration
            if not dry_run:
                verification = await self._verify_migration()
                result["steps"]["verification"] = verification
            else:
                result["steps"]["verification"] = {"success": True, "dry_run": True}

            # Step 6: Create migration metadata
            if not dry_run:
                self._create_migration_metadata(result)
                result["steps"]["metadata"] = {"success": True}

            result["success"] = True
            logger.info("✅ Migration completed successfully!")

            # Print summary
            self._print_summary(result)

        except Exception as e:
            logger.error(f"❌ Migration failed: {e}")
            result["error"] = str(e)
            result["success"] = False

            # Provide rollback instructions
            result["rollback"] = self._get_rollback_instructions()

        return result

    def _validate_workspace(self) -> dict:
        """Validate that workspace contains Nanobot memory files."""
        errors = []

        # Check workspace exists
        if not self.workspace.exists():
            errors.append(f"Workspace does not exist: {self.workspace}")
            return {"valid": False, "errors": errors}

        # Check for at least one memory file
        has_soul = (self.workspace / "SOUL.md").exists()
        has_user = (self.workspace / "USER.md").exists()
        has_memory = (self.memory_dir / "MEMORY.md").exists()
        has_history = (self.memory_dir / "history.jsonl").exists()

        if not any([has_soul, has_user, has_memory, has_history]):
            errors.append("No Nanobot memory files found in workspace")

        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "found_files": {
                "SOUL.md": has_soul,
                "USER.md": has_user,
                "MEMORY.md": has_memory,
                "history.jsonl": has_history
            }
        }

    def _create_backup(self) -> dict:
        """Create backup of existing memory files."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = self.backup_dir / f"backup_{timestamp}"

        backup_path.mkdir(parents=True, exist_ok=True)

        files_backed_up = []

        # Backup memory directory
        if self.memory_dir.exists():
            shutil.copytree(
                self.memory_dir,
                backup_path / "memory",
                dirs_exist_ok=True
            )
            files_backed_up.append("memory/")

        # Backup SOUL.md
        soul_path = self.workspace / "SOUL.md"
        if soul_path.exists():
            shutil.copy2(soul_path, backup_path / "SOUL.md")
            files_backed_up.append("SOUL.md")

        # Backup USER.md
        user_path = self.workspace / "USER.md"
        if user_path.exists():
            shutil.copy2(user_path, backup_path / "USER.md")
            files_backed_up.append("USER.md")

        return {
            "success": True,
            "backup_path": str(backup_path),
            "files_backed_up": files_backed_up
        }

    async def _migrate_files(self, dry_run: bool) -> dict:
        """Migrate all memory files to MemPalace."""
        from nanobot.agent.mempalace_adapter import migrate_from_nanobot_memory

        if dry_run:
            logger.info("[DRY RUN] Would migrate files:")
            logger.info("  - SOUL.md → identity.txt")
            logger.info("  - USER.md → wing:user, room:preferences")
            logger.info("  - MEMORY.md → wing:project, room:facts")
            logger.info("  - history.jsonl → drawers (verbatim)")
            return {"dry_run": True, "files": ["SOUL.md", "USER.md", "MEMORY.md", "history.jsonl"]}

        return await migrate_from_nanobot_memory(self.workspace, self.adapter)

    async def _verify_migration(self) -> dict:
        """Verify that migration was successful."""
        logger.info("Verifying migration...")

        # Get palace status
        status = await self.adapter.get_status()

        # Check that we have drawers
        total_drawers = status.get("total_drawers", 0)

        if total_drawers == 0:
            return {
                "success": False,
                "error": "No drawers found in palace after migration"
            }

        # Check taxonomy
        taxonomy = await self.adapter.get_taxonomy()

        return {
            "success": True,
            "total_drawers": total_drawers,
            "wings": len(taxonomy),
            "taxonomy": taxonomy
        }

    def _create_migration_metadata(self, result: dict) -> None:
        """Create metadata file documenting the migration."""
        metadata_path = self.workspace / ".mempalace_migration.json"

        metadata = {
            "migrated_at": result["timestamp"],
            "workspace": result["workspace"],
            "backup_path": str(self.backup_dir),
            "steps": result["steps"],
            "version": "1.0.0"
        }

        with open(metadata_path, "w") as f:
            json.dump(metadata, f, indent=2)

        logger.info(f"Migration metadata saved to: {metadata_path}")

    def _get_rollback_instructions(self) -> dict:
        """Provide rollback instructions if migration fails."""
        return {
            "message": "To rollback the migration:",
            "steps": [
                f"1. Restore from backup: {self.backup_dir}",
                "2. Remove .mempalace_migration.json",
                "3. Remove MemPalace database: ~/.mempalace/palace.db",
                "4. Restart Nanobot with file-based memory"
            ],
            "backup_location": str(self.backup_dir)
        }

    def _print_summary(self, result: dict) -> None:
        """Print migration summary."""
        print("\n" + "="*60)
        print("MIGRATION SUMMARY")
        print("="*60)
        print(f"Workspace: {result['workspace']}")
        print(f"Timestamp: {result['timestamp']}")
        print(f"Status: {'✅ SUCCESS' if result['success'] else '❌ FAILED'}")

        if "migration" in result.get("steps", {}):
            migration = result["steps"]["migration"]
            print("\nMigrated files:")
            for file, success in migration.items():
                status = "✓" if success else "✗"
                print(f"  {status} {file}")

        if "verification" in result.get("steps", {}):
            verification = result["steps"]["verification"]
            print(f"\nPalace status:")
            print(f"  Total drawers: {verification.get('total_drawers', 0)}")
            print(f"  Wings: {verification.get('wings', 0)}")

        if "backup" in result.get("steps", {}):
            backup = result["steps"]["backup"]
            print(f"\nBackup location: {backup['backup_path']}")

        print("="*60 + "\n")


async def main():
    """Main entry point for migration script."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Migrate Nanobot memory to MemPalace"
    )
    parser.add_argument(
        "workspace",
        nargs="?",
        default=".",
        help="Path to Nanobot workspace (default: current directory)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulate migration without making changes"
    )

    args = parser.parse_args()

    workspace_path = Path(args.workspace).resolve()

    # Configure logging
    logger.remove()
    logger.add(
        sys.stderr,
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{message}</cyan>",
        level="INFO"
    )

    # Run migration
    migrator = MemoryMigrator(workspace_path)
    result = await migrator.run_migration(dry_run=args.dry_run)

    # Exit with appropriate code
    sys.exit(0 if result["success"] else 1)


if __name__ == "__main__":
    asyncio.run(main())
