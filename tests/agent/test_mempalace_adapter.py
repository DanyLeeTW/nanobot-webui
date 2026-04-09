"""
Unit tests for MemPalaceAdapter.

Tests the adapter's core functionality including:
- Memory read/write operations
- Conversation storage
- Semantic search
- Knowledge graph operations
- Agent diary system
"""

import asyncio
import json
import tempfile
from datetime import datetime
from pathlib import Path
from typing import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Import the adapter
from nanobot.agent.mempalace_adapter import MemPalaceAdapter, migrate_from_nanobot_memory


@pytest.fixture
async def temp_workspace() -> AsyncGenerator[Path, None]:
    """Create a temporary workspace directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir) / "test_workspace"
        workspace.mkdir()

        # Create memory directory
        memory_dir = workspace / "memory"
        memory_dir.mkdir()

        yield workspace


@pytest.fixture
async def adapter(temp_workspace: Path) -> AsyncGenerator[MemPalaceAdapter, None]:
    """Create an initialized adapter."""
    adapter = MemPalaceAdapter(temp_workspace)

    # Mock MCP tool calls
    with patch.object(adapter, '_call_mcp_tool') as mock_tool:
        # Setup default responses
        mock_tool.return_value = {"success": True}

        yield adapter


class TestMemPalaceAdapter:
    """Tests for MemPalaceAdapter class."""

    @pytest.mark.asyncio
    async def test_adapter_initialization(self, temp_workspace: Path):
        """Test that adapter initializes correctly."""
        adapter = MemPalaceAdapter(temp_workspace)

        assert adapter.workspace == temp_workspace
        assert adapter.palace_id == f"nanobot-{temp_workspace.name}"
        assert not adapter._initialized

    @pytest.mark.asyncio
    async def test_memory_mapping(self, adapter: MemPalaceAdapter):
        """Test memory type to wing/room mapping."""
        assert adapter._memory_mapping["soul"] == ("_identity", None)
        assert adapter._memory_mapping["user"] == ("user", "preferences")
        assert adapter._memory_mapping["memory"] == ("project", "facts")
        assert adapter._memory_mapping["history"] == ("project", "history")

    @pytest.mark.asyncio
    async def test_read_memory(self, adapter: MemPalaceAdapter):
        """Test reading L0+L1 memory."""
        # Mock MCP tool responses
        with patch.object(adapter, '_call_mcp_tool') as mock_tool:
            mock_tool.side_effect = [
                {"identity": "I am Nanobot, a helpful AI assistant."},
                {
                    "facts": [
                        {"subject": "User", "predicate": "prefers", "object": "dark mode", "valid_from": "2026-04-09"},
                        {"subject": "User", "predicate": "works_on", "object": "MemPalace integration", "valid_from": "2026-04-09"}
                    ]
                }
            ]

            memory = await adapter.read_memory()

            assert "identity" in memory
            assert "facts" in memory
            assert "I am Nanobot" in memory["identity"]
            assert "dark mode" in memory["facts"]

    @pytest.mark.asyncio
    async def test_write_memory_soul(self, adapter: MemPalaceAdapter, temp_workspace: Path):
        """Test writing soul (identity) memory."""
        content = "I am Nanobot, your AI assistant."

        # Create mock identity file path
        identity_dir = Path.home() / ".mempalace"
        identity_dir.mkdir(parents=True, exist_ok=True)

        success = await adapter.write_memory("soul", content)

        assert success is True

    @pytest.mark.asyncio
    async def test_write_memory_user(self, adapter: MemPalaceAdapter):
        """Test writing user preferences."""
        content = "User prefers dark mode and TypeScript."

        with patch.object(adapter, '_call_mcp_tool') as mock_tool:
            mock_tool.return_value = {"success": True, "drawer_id": "test_drawer_id"}

            success = await adapter.write_memory("user", content)

            assert success is True
            mock_tool.assert_called_once()

    @pytest.mark.asyncio
    async def test_write_memory_invalid_type(self, adapter: MemPalaceAdapter):
        """Test writing with invalid memory type."""
        success = await adapter.write_memory("invalid_type", "content")

        assert success is False

    @pytest.mark.asyncio
    async def test_store_conversation_turn(self, adapter: MemPalaceAdapter):
        """Test storing a conversation turn."""
        with patch.object(adapter, 'write_memory') as mock_write:
            mock_write.return_value = True

            success = await adapter.store_conversation_turn(
                role="user",
                content="I prefer dark mode",
                timestamp="2026-04-09T10:00:00"
            )

            assert success is True
            mock_write.assert_called_once()

            # Check that the entry was JSON-serialized
            call_args = mock_write.call_args
            entry_json = call_args[0][1]
            entry = json.loads(entry_json)

            assert entry["role"] == "user"
            assert entry["content"] == "I prefer dark mode"

    @pytest.mark.asyncio
    async def test_search_memory(self, adapter: MemPalaceAdapter):
        """Test semantic memory search."""
        with patch.object(adapter, '_call_mcp_tool') as mock_tool:
            mock_tool.return_value = {
                "ids": ["drawer1", "drawer2"],
                "documents": [
                    "User prefers dark mode",
                    "Dark mode was enabled in settings"
                ],
                "metadatas": [
                    {"timestamp": "2026-04-09T10:00:00"},
                    {"timestamp": "2026-04-08T15:30:00"}
                ],
                "distances": [0.2, 0.5]
            }

            results = await adapter.search_memory("dark mode preferences", limit=5)

            assert len(results) == 2
            assert results[0]["id"] == "drawer1"
            assert "dark mode" in results[0]["content"]
            assert results[0]["distance"] == 0.2

    @pytest.mark.asyncio
    async def test_search_memory_empty_results(self, adapter: MemPalaceAdapter):
        """Test search with no results."""
        with patch.object(adapter, '_call_mcp_tool') as mock_tool:
            mock_tool.return_value = {"ids": [], "documents": [], "metadatas": [], "distances": []}

            results = await adapter.search_memory("nonexistent query")

            assert len(results) == 0

    @pytest.mark.asyncio
    async def test_add_knowledge_fact(self, adapter: MemPalaceAdapter):
        """Test adding a fact to knowledge graph."""
        with patch.object(adapter, '_call_mcp_tool') as mock_tool:
            mock_tool.return_value = {"success": True}

            success = await adapter.add_knowledge_fact(
                subject="User",
                predicate="prefers",
                obj="dark mode",
                valid_from="2026-04-09"
            )

            assert success is True
            mock_tool.assert_called_once_with(
                "mempalace_kg_add",
                subject="User",
                predicate="prefers",
                object="dark mode",
                valid_from="2026-04-09",
                source_closet=None
            )

    @pytest.mark.asyncio
    async def test_query_knowledge_graph(self, adapter: MemPalaceAdapter):
        """Test querying the knowledge graph."""
        with patch.object(adapter, '_call_mcp_tool') as mock_tool:
            mock_tool.return_value = {
                "facts": [
                    {
                        "subject": "User",
                        "predicate": "prefers",
                        "object": "dark mode",
                        "valid_from": "2026-04-09"
                    },
                    {
                        "subject": "User",
                        "predicate": "works_on",
                        "object": "MemPalace integration",
                        "valid_from": "2026-04-09"
                    }
                ]
            }

            facts = await adapter.query_knowledge_graph("User", direction="outgoing")

            assert len(facts) == 2
            assert facts[0]["predicate"] == "prefers"
            assert facts[1]["predicate"] == "works_on"

    @pytest.mark.asyncio
    async def test_write_agent_diary(self, adapter: MemPalaceAdapter):
        """Test writing to an agent's diary."""
        with patch.object(adapter, '_call_mcp_tool') as mock_tool:
            mock_tool.return_value = {"success": True}

            success = await adapter.write_agent_diary(
                agent_name="reviewer",
                entry="PR#42|auth.bypass.found|missing.middleware|★★★★"
            )

            assert success is True

    @pytest.mark.asyncio
    async def test_read_agent_diary(self, adapter: MemPalaceAdapter):
        """Test reading from an agent's diary."""
        with patch.object(adapter, '_call_mcp_tool') as mock_tool:
            mock_tool.return_value = {
                "entries": [
                    "PR#42|auth.bypass.found|missing.middleware|★★★★",
                    "PR#41|sql.injection|unescaped.input|★★★"
                ]
            }

            entries = await adapter.read_agent_diary("reviewer", last_n=10)

            assert len(entries) == 2
            assert "auth.bypass.found" in entries[0]

    @pytest.mark.asyncio
    async def test_format_kg_facts(self, adapter: MemPalaceAdapter):
        """Test formatting knowledge graph facts."""
        facts = [
            {"subject": "User", "predicate": "prefers", "object": "dark mode", "valid_from": "2026-04-09"},
            {"subject": "User", "predicate": "works_on", "object": "MemPalace"}
        ]

        formatted = adapter._format_kg_facts(facts)

        assert "User prefers dark mode (since 2026-04-09)" in formatted
        assert "User works_on MemPalace" in formatted

    @pytest.mark.asyncio
    async def test_format_kg_facts_empty(self, adapter: MemPalaceAdapter):
        """Test formatting empty facts list."""
        formatted = adapter._format_kg_facts([])

        assert formatted == ""

    @pytest.mark.asyncio
    async def test_get_status(self, adapter: MemPalaceAdapter):
        """Test getting palace status."""
        with patch.object(adapter, '_call_mcp_tool') as mock_tool:
            mock_tool.return_value = {
                "total_drawers": 42,
                "wings": 3,
                "rooms": 15
            }

            status = await adapter.get_status()

            assert status["total_drawers"] == 42
            assert status["wings"] == 3

    @pytest.mark.asyncio
    async def test_get_taxonomy(self, adapter: MemPalaceAdapter):
        """Test getting palace taxonomy."""
        with patch.object(adapter, '_call_mcp_tool') as mock_tool:
            mock_tool.return_value = {
                "user": {
                    "preferences": 5,
                    "facts": 10
                },
                "project": {
                    "history": 50,
                    "facts": 20
                }
            }

            taxonomy = await adapter.get_taxonomy()

            assert "user" in taxonomy
            assert "project" in taxonomy


class TestMigration:
    """Tests for migration functionality."""

    @pytest.mark.asyncio
    async def test_migrate_from_nanobot_memory(self, temp_workspace: Path):
        """Test full migration from Nanobot to MemPalace."""
        # Create sample files
        soul_content = "I am Nanobot."
        user_content = "User prefers dark mode."
        memory_content = "Project uses TypeScript."

        (temp_workspace / "SOUL.md").write_text(soul_content)
        (temp_workspace / "USER.md").write_text(user_content)

        memory_dir = temp_workspace / "memory"
        memory_dir.mkdir(exist_ok=True)
        (memory_dir / "MEMORY.md").write_text(memory_content)

        # Create history.jsonl
        history_entries = [
            {"cursor": 1, "timestamp": "2026-04-09T10:00:00", "content": "User prefers dark mode"},
            {"cursor": 2, "timestamp": "2026-04-09T11:00:00", "content": "Decided to use PostgreSQL"}
        ]

        with open(memory_dir / "history.jsonl", "w") as f:
            for entry in history_entries:
                f.write(json.dumps(entry) + "\n")

        # Mock adapter
        adapter = MemPalaceAdapter(temp_workspace)

        with patch.object(adapter, 'write_memory') as mock_write:
            mock_write.return_value = True

            results = await migrate_from_nanobot_memory(temp_workspace, adapter)

            # Check all files were migrated
            assert results["SOUL.md"] is True
            assert results["USER.md"] is True
            assert results["MEMORY.md"] is True
            assert results["history.jsonl"] is True

            # Check write_memory was called correct number of times
            # SOUL.md + USER.md + MEMORY.md + 2 history entries = 5
            assert mock_write.call_count == 5

    @pytest.mark.asyncio
    async def test_migrate_with_missing_files(self, temp_workspace: Path):
        """Test migration with some missing files."""
        # Only create SOUL.md
        (temp_workspace / "SOUL.md").write_text("I am Nanobot.")

        adapter = MemPalaceAdapter(temp_workspace)

        with patch.object(adapter, 'write_memory') as mock_write:
            mock_write.return_value = True

            results = await migrate_from_nanobot_memory(temp_workspace, adapter)

            # Only SOUL.md should be migrated
            assert results["SOUL.md"] is True
            assert "USER.md" not in results
            assert "MEMORY.md" not in results
            assert "history.jsonl" not in results


class TestErrorHandling:
    """Tests for error handling."""

    @pytest.mark.asyncio
    async def test_mcp_tool_call_failure(self, adapter: MemPalaceAdapter):
        """Test handling of MCP tool call failures."""
        with patch.object(adapter, '_call_mcp_tool') as mock_tool:
            mock_tool.side_effect = Exception("MCP connection failed")

            # Should not raise, should return empty results
            memory = await adapter.read_memory()

            assert memory == {"identity": "", "facts": ""}

    @pytest.mark.asyncio
    async def test_search_with_error(self, adapter: MemPalaceAdapter):
        """Test search handling when error occurs."""
        with patch.object(adapter, '_call_mcp_tool') as mock_tool:
            mock_tool.side_effect = Exception("Search failed")

            results = await adapter.search_memory("test query")

            # Should return empty list, not raise
            assert results == []

    @pytest.mark.asyncio
    async def test_kg_add_failure(self, adapter: MemPalaceAdapter):
        """Test knowledge graph add failure handling."""
        with patch.object(adapter, '_call_mcp_tool') as mock_tool:
            mock_tool.return_value = {"success": False, "error": "Database error"}

            success = await adapter.add_knowledge_fact(
                subject="User",
                predicate="prefers",
                obj="dark mode"
            )

            assert success is False


class TestConcurrency:
    """Tests for concurrent operations."""

    @pytest.mark.asyncio
    async def test_concurrent_stores(self, adapter: MemPalaceAdapter):
        """Test storing multiple conversation turns concurrently."""
        with patch.object(adapter, 'write_memory') as mock_write:
            mock_write.return_value = True

            # Store 10 conversation turns concurrently
            tasks = [
                adapter.store_conversation_turn(
                    role="user" if i % 2 == 0 else "assistant",
                    content=f"Message {i}",
                    timestamp=f"2026-04-09T{10+i}:00:00"
                )
                for i in range(10)
            ]

            results = await asyncio.gather(*tasks)

            # All should succeed
            assert all(results)
            assert mock_write.call_count == 10

    @pytest.mark.asyncio
    async def test_concurrent_search_and_write(self, adapter: MemPalaceAdapter):
        """Test concurrent search and write operations."""
        with patch.object(adapter, '_call_mcp_tool') as mock_tool:
            mock_tool.return_value = {"ids": [], "documents": [], "metadatas": [], "distances": []}

            with patch.object(adapter, 'write_memory') as mock_write:
                mock_write.return_value = True

                # Mix of searches and writes
                tasks = [
                    adapter.search_memory("test query"),
                    adapter.store_conversation_turn("user", "test message"),
                    adapter.search_memory("another query")
                ]

                results = await asyncio.gather(*tasks)

                # Should complete without errors
                assert len(results) == 3


# Integration tests would go in tests/integration/test_mempalace_integration.py
# These would test with actual MemPalace MCP server running
