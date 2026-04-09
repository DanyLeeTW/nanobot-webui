"""
MemPalace Adapter - Drop-in replacement for MemoryStore using MemPalace MCP backend.

This adapter implements Option A: Full Replacement strategy.
It completely replaces the file-based memory system with MemPalace's semantic memory.

Architecture Mapping:
- SOUL.md → identity.txt (L0 - always loaded)
- USER.md → wing:user, room:preferences
- MEMORY.md → wing:project, room:facts
- history.jsonl → drawers (verbatim storage with semantic search)

Key Benefits:
- 96.6% recall accuracy (raw mode) vs summarization-based approach
- Semantic search across all conversation history
- Structured memory hierarchy (wings → rooms → closets → drawers)
- Temporal knowledge graph for entity relationships
- Agent diary system for specialized memory
- Zero API calls - completely local
"""

from __future__ import annotations

import asyncio
import json
import re
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional

from loguru import logger

if TYPE_CHECKING:
    from nanobot.providers.base import LLMProvider
    from nanobot.session.manager import Session


class MemPalaceAdapter:
    """
    Adapter to use MemPalace as Nanobot's memory backend.

    Implements the same interface as MemoryStore but delegates all operations
    to MemPalace MCP server for semantic storage and retrieval.
    """

    def __init__(self, workspace_path: Path):
        """
        Initialize MemPalace adapter.

        Args:
            workspace_path: Path to the Nanobot workspace directory
        """
        self.workspace = workspace_path
        self.palace_id = f"nanobot-{workspace_path.name}"
        self._mcp_tools: dict[str, Any] = {}
        self._initialized = False

        # Memory type to wing/room mapping
        self._memory_mapping = {
            "soul": ("_identity", None),  # L0 - identity file
            "user": ("user", "preferences"),
            "memory": ("project", "facts"),
            "history": ("project", "history"),
        }

    async def initialize(self, provider: Optional[LLMProvider] = None) -> None:
        """
        Initialize connection to MemPalace MCP server.

        Args:
            provider: LLM provider for semantic operations (optional)
        """
        if self._initialized:
            return

        try:
            # Import MCP client
            from mcp import ClientSession, StdioServerParameters
            from mcp.client.stdio import stdio_client

            # Start MemPalace MCP server
            server_params = StdioServerParameters(
                command="python",
                args=["-m", "mempalace.mcp_server"],
                env=None
            )

            # Store reference for later use
            self._server_params = server_params
            self._initialized = True

            logger.info(f"MemPalace adapter initialized for workspace: {self.workspace}")

            # Initialize palace structure
            await self._ensure_palace_structure()

        except Exception as e:
            logger.error(f"Failed to initialize MemPalace adapter: {e}")
            raise

    async def _call_mcp_tool(self, tool_name: str, **kwargs) -> Any:
        """
        Call a MemPalace MCP tool.

        Args:
            tool_name: Name of the MCP tool to call
            **kwargs: Tool arguments

        Returns:
            Tool result
        """
        try:
            # In a real implementation, this would use the MCP client
            # For now, we'll import and call the tools directly
            from mempalace.mcp_server import TOOLS

            if tool_name not in TOOLS:
                raise ValueError(f"Unknown MCP tool: {tool_name}")

            handler = TOOLS[tool_name]["handler"]
            return handler(**kwargs)

        except Exception as e:
            logger.error(f"Error calling MCP tool {tool_name}: {e}")
            raise

    async def _ensure_palace_structure(self) -> None:
        """
        Ensure the palace has the required wing/room structure.
        """
        # Check if palace exists
        status = await self._call_mcp_tool("mempalace_status")

        # Create required wings and rooms if they don't exist
        required_structure = {
            "user": ["preferences"],
            "project": ["facts", "history", "events", "discoveries"]
        }

        for wing, rooms in required_structure.items():
            for room in rooms:
                logger.debug(f"Ensuring wing/room exists: {wing}/{room}")
                # Wings and rooms are created automatically when adding drawers

    async def read_memory(self) -> dict[str, str]:
        """
        Load L0+L1 memory stack for session initialization.

        Returns:
            Dictionary with memory content:
            - "identity": L0 identity (~50 tokens)
            - "facts": L1 critical facts (~120 tokens)
            - Total: ~170 tokens for wake-up
        """
        try:
            # L0: Identity
            identity = await self._call_mcp_tool(
                "mempalace_get_identity"
            )

            # L1: Critical facts from knowledge graph
            kg_facts = await self._call_mcp_tool(
                "mempalace_kg_query",
                entity="User",
                direction="outgoing"
            )

            # Format facts
            facts_str = self._format_kg_facts(kg_facts)

            return {
                "identity": identity.get("identity", ""),
                "facts": facts_str
            }

        except Exception as e:
            logger.error(f"Error reading memory: {e}")
            return {"identity": "", "facts": ""}

    async def write_memory(
        self,
        memory_type: str,
        content: str,
        metadata: Optional[dict] = None
    ) -> bool:
        """
        Store content in appropriate wing/room.

        Args:
            memory_type: Type of memory ("soul", "user", "memory", "history")
            content: Content to store
            metadata: Optional metadata (timestamp, source, etc.)

        Returns:
            True if successful
        """
        if memory_type not in self._memory_mapping:
            logger.warning(f"Unknown memory type: {memory_type}")
            return False

        wing, room = self._memory_mapping[memory_type]

        try:
            if memory_type == "soul":
                # Update identity file (L0)
                identity_path = Path.home() / ".mempalace" / "identity.txt"
                identity_path.write_text(content)
                logger.info("Updated identity (L0)")
                return True

            # Add to drawer
            result = await self._call_mcp_tool(
                "mempalace_add_drawer",
                wing=wing,
                room=room,
                content=content,
                source_file=metadata.get("source_file", "") if metadata else "",
                added_by=metadata.get("added_by", "nanobot") if metadata else "nanobot"
            )

            if result.get("success"):
                logger.info(f"Stored {memory_type} in {wing}/{room}")
                return True
            else:
                logger.error(f"Failed to store {memory_type}: {result.get('error')}")
                return False

        except Exception as e:
            logger.error(f"Error writing memory: {e}")
            return False

    async def store_conversation_turn(
        self,
        role: str,
        content: str,
        timestamp: Optional[str] = None,
        metadata: Optional[dict] = None
    ) -> bool:
        """
        Store a conversation turn in a drawer.

        Args:
            role: "user" or "assistant"
            content: Message content
            timestamp: ISO timestamp
            metadata: Additional metadata

        Returns:
            True if successful
        """
        timestamp = timestamp or datetime.now().isoformat()

        # Create verbatim entry
        entry = {
            "role": role,
            "content": content,
            "timestamp": timestamp,
            **(metadata or {})
        }

        return await self.write_memory(
            "history",
            json.dumps(entry, ensure_ascii=False),
            metadata={"timestamp": timestamp}
        )

    async def search_memory(
        self,
        query: str,
        limit: int = 5,
        wing: Optional[str] = None,
        room: Optional[str] = None
    ) -> list[dict]:
        """
        Semantic search across all drawers.

        Args:
            query: Search query
            limit: Maximum number of results
            wing: Optional wing filter
            room: Optional room filter

        Returns:
            List of matching drawers with metadata
        """
        try:
            results = await self._call_mcp_tool(
                "mempalace_search",
                query=query,
                n_results=limit,
                wing=wing,
                room=room
            )

            logger.info(f"Found {len(results.get('ids', []))} results for query: {query}")

            # Format results
            formatted = []
            for i, drawer_id in enumerate(results.get("ids", [])):
                formatted.append({
                    "id": drawer_id,
                    "content": results["documents"][i] if "documents" in results else "",
                    "metadata": results["metadatas"][i] if "metadatas" in results else {},
                    "distance": results["distances"][i] if "distances" in results else 0
                })

            return formatted

        except Exception as e:
            logger.error(f"Error searching memory: {e}")
            return []

    async def add_knowledge_fact(
        self,
        subject: str,
        predicate: str,
        obj: str,
        valid_from: Optional[str] = None,
        source: Optional[str] = None
    ) -> bool:
        """
        Add a fact to the knowledge graph.

        Args:
            subject: Entity subject (e.g., "User")
            predicate: Relationship (e.g., "prefers")
            obj: Object (e.g., "dark mode")
            valid_from: When this became true (ISO date)
            source: Source closet ID

        Returns:
            True if successful
        """
        try:
            result = await self._call_mcp_tool(
                "mempalace_kg_add",
                subject=subject,
                predicate=predicate,
                object=obj,
                valid_from=valid_from,
                source_closet=source
            )

            if result.get("success"):
                logger.info(f"Added KG fact: {subject} → {predicate} → {obj}")
                return True
            else:
                logger.error(f"Failed to add KG fact: {result.get('error')}")
                return False

        except Exception as e:
            logger.error(f"Error adding knowledge fact: {e}")
            return False

    async def query_knowledge_graph(
        self,
        entity: str,
        as_of: Optional[str] = None,
        direction: str = "both"
    ) -> list[dict]:
        """
        Query the knowledge graph for an entity's relationships.

        Args:
            entity: Entity to query
            as_of: Query what was true at this date
            direction: "outgoing", "incoming", or "both"

        Returns:
            List of facts with temporal validity
        """
        try:
            result = await self._call_mcp_tool(
                "mempalace_kg_query",
                entity=entity,
                as_of=as_of,
                direction=direction
            )

            return result.get("facts", [])

        except Exception as e:
            logger.error(f"Error querying knowledge graph: {e}")
            return []

    async def write_agent_diary(
        self,
        agent_name: str,
        entry: str
    ) -> bool:
        """
        Write to an agent's diary.

        Args:
            agent_name: Name of the agent
            entry: AAAK-formatted diary entry

        Returns:
            True if successful
        """
        try:
            result = await self._call_mcp_tool(
                "mempalace_diary_write",
                agent_name=agent_name,
                entry=entry
            )

            return result.get("success", False)

        except Exception as e:
            logger.error(f"Error writing agent diary: {e}")
            return False

    async def read_agent_diary(
        self,
        agent_name: str,
        last_n: int = 10
    ) -> list[str]:
        """
        Read from an agent's diary.

        Args:
            agent_name: Name of the agent
            last_n: Number of recent entries to read

        Returns:
            List of diary entries
        """
        try:
            result = await self._call_mcp_tool(
                "mempalace_diary_read",
                agent_name=agent_name,
                last_n=last_n
            )

            return result.get("entries", [])

        except Exception as e:
            logger.error(f"Error reading agent diary: {e}")
            return []

    def _format_kg_facts(self, facts: list[dict]) -> str:
        """
        Format knowledge graph facts for context loading.

        Args:
            facts: List of fact dictionaries

        Returns:
            Formatted string for L1 context
        """
        if not facts:
            return ""

        lines = []
        for fact in facts:
            subject = fact.get("subject", "")
            predicate = fact.get("predicate", "")
            obj = fact.get("object", "")
            valid_from = fact.get("valid_from", "")

            if valid_from:
                lines.append(f"{subject} {predicate} {obj} (since {valid_from})")
            else:
                lines.append(f"{subject} {predicate} {obj}")

        return "\n".join(lines)

    async def get_status(self) -> dict:
        """
        Get palace status overview.

        Returns:
            Dictionary with drawer counts, wing/room counts
        """
        return await self._call_mcp_tool("mempalace_status")

    async def get_taxonomy(self) -> dict:
        """
        Get full taxonomy: wing → room → drawer count.

        Returns:
            Hierarchical structure of the palace
        """
        return await self._call_mcp_tool("mempalace_get_taxonomy")


# Convenience function for migration
async def migrate_from_nanobot_memory(
    workspace_path: Path,
    adapter: MemPalaceAdapter
) -> dict[str, bool]:
    """
    One-time migration from Nanobot files to MemPalace.

    Args:
        workspace_path: Path to Nanobot workspace
        adapter: Initialized MemPalaceAdapter

    Returns:
        Dictionary mapping file names to migration success
    """
    results = {}

    # 1. SOUL.md → identity.txt
    soul_path = workspace_path / "SOUL.md"
    if soul_path.exists():
        content = soul_path.read_text()
        success = await adapter.write_memory("soul", content)
        results["SOUL.md"] = success
        logger.info(f"Migrated SOUL.md → identity.txt: {success}")

    # 2. USER.md → wing:user, room:preferences
    user_path = workspace_path / "USER.md"
    if user_path.exists():
        content = user_path.read_text()
        success = await adapter.write_memory("user", content)
        results["USER.md"] = success
        logger.info(f"Migrated USER.md → user/preferences: {success}")

    # 3. MEMORY.md → wing:project, room:facts
    memory_path = workspace_path / "memory" / "MEMORY.md"
    if memory_path.exists():
        content = memory_path.read_text()
        success = await adapter.write_memory("memory", content)
        results["MEMORY.md"] = success
        logger.info(f"Migrated MEMORY.md → project/facts: {success}")

    # 4. history.jsonl → drawers (verbatim)
    history_path = workspace_path / "memory" / "history.jsonl"
    if history_path.exists():
        migrated_count = 0
        with open(history_path) as f:
            for line_num, line in enumerate(f, 1):
                try:
                    entry = json.loads(line.strip())
                    success = await adapter.write_memory(
                        "history",
                        json.dumps(entry, ensure_ascii=False),
                        metadata={"timestamp": entry.get("timestamp", "")}
                    )
                    if success:
                        migrated_count += 1
                except Exception as e:
                    logger.warning(f"Failed to migrate history line {line_num}: {e}")

        results["history.jsonl"] = migrated_count > 0
        logger.info(f"Migrated {migrated_count} entries from history.jsonl")

    return results
