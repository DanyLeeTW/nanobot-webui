"""
Updated SessionManager with MemPalace Integration

This is an updated version of nanobot/session/manager.py that integrates
MemPalace as the memory backend, replacing the file-based memory system.

Key Changes:
1. Initialize MemPalaceAdapter on startup
2. Load L0+L1 memory context for new sessions
3. Store conversation turns in MemPalace drawers
4. Provide semantic search across session history
5. Support knowledge graph operations

Migration Status: READY FOR INTEGRATION
Date: 2026-04-09
"""

import json
import shutil
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from loguru import logger

from nanobot.config.paths import get_legacy_sessions_dir
from nanobot.utils.helpers import ensure_dir, find_legal_message_start, safe_filename


@dataclass
class Session:
    """A conversation session."""

    key: str  # channel:chat_id
    messages: list[dict[str, Any]] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    metadata: dict[str, Any] = field(default_factory=dict)
    last_consolidated: int = 0  # Number of messages already consolidated to files
    last_saved_idx: int = 0  # NEW: Track messages saved to MemPalace

    def add_message(self, role: str, content: str, **kwargs: Any) -> None:
        """Add a message to the session."""
        msg = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            **kwargs
        }
        self.messages.append(msg)
        self.updated_at = datetime.now()

    def get_history(self, max_messages: int = 500) -> list[dict[str, Any]]:
        """Return unconsolidated messages for LLM input, aligned to a legal tool-call boundary."""
        unconsolidated = self.messages[self.last_consolidated:]
        sliced = unconsolidated[-max_messages:]

        # Avoid starting mid-turn when possible.
        for i, message in enumerate(sliced):
            if message.get("role") == "user":
                sliced = sliced[i:]
                break

        # Drop orphan tool results at the front.
        start = find_legal_message_start(sliced)
        if start:
            sliced = sliced[start:]

        out: list[dict[str, Any]] = []
        for message in sliced:
            entry: dict[str, Any] = {"role": message["role"], "content": message.get("content", "")}
            for key in ("tool_calls", "tool_call_id", "name", "reasoning_content"):
                if key in message:
                    entry[key] = message[key]
            out.append(entry)
        return out

    def clear(self) -> None:
        """Clear all messages and reset session to initial state."""
        self.messages = []
        self.last_consolidated = 0
        self.last_saved_idx = 0
        self.updated_at = datetime.now()

    def retain_recent_legal_suffix(self, max_messages: int) -> None:
        """Keep a legal recent suffix, mirroring get_history boundary rules."""
        if max_messages <= 0:
            self.clear()
            return
        if len(self.messages) <= max_messages:
            return

        start_idx = max(0, len(self.messages) - max_messages)

        # If the cutoff lands mid-turn, extend backward to the nearest user turn.
        while start_idx > 0 and self.messages[start_idx].get("role") != "user":
            start_idx -= 1

        retained = self.messages[start_idx:]

        # Mirror get_history(): avoid persisting orphan tool results at the front.
        start = find_legal_message_start(retained)
        if start:
            retained = retained[start:]

        dropped = len(self.messages) - len(retained)
        self.messages = retained
        self.last_consolidated = max(0, self.last_consolidated - dropped)
        self.last_saved_idx = max(0, self.last_saved_idx - dropped)
        self.updated_at = datetime.now()


class SessionManager:
    """
    Manages conversation sessions with MemPalace memory backend.

    Sessions are stored as JSONL files in the sessions directory.
    Memory is managed by MemPalace for semantic search and retrieval.
    """

    def __init__(self, workspace: Path):
        self.workspace = workspace
        self.sessions_dir = ensure_dir(self.workspace / "sessions")
        self.legacy_sessions_dir = get_legacy_sessions_dir()
        self._cache: dict[str, Session] = {}

        # NEW: Initialize MemPalace adapter
        self.memory = None
        self._memory_initialized = False

    async def initialize_memory(self, provider: Optional[Any] = None) -> None:
        """
        Initialize MemPalace adapter.

        This should be called once during Nanobot startup.

        Args:
            provider: LLM provider for semantic operations (optional)
        """
        if self._memory_initialized:
            return

        try:
            from nanobot.agent.mempalace_adapter import MemPalaceAdapter

            self.memory = MemPalaceAdapter(self.workspace)
            await self.memory.initialize(provider)
            self._memory_initialized = True
            logger.info("MemPalace memory adapter initialized")
        except Exception as e:
            logger.error(f"Failed to initialize MemPalace adapter: {e}")
            raise

    def _get_session_path(self, key: str) -> Path:
        """Get the file path for a session."""
        safe_key = safe_filename(key.replace(":", "_"))
        return self.sessions_dir / f"{safe_key}.jsonl"

    def _get_legacy_session_path(self, key: str) -> Path:
        """Legacy global session path (~/.nanobot/sessions/)."""
        safe_key = safe_filename(key.replace(":", "_"))
        return self.legacy_sessions_dir / f"{safe_key}.jsonl"

    async def get_or_create(self, key: str) -> Session:
        """
        Get an existing session or create a new one.

        Args:
            key: Session key (usually channel:chat_id).

        Returns:
            The session with MemPalace memory context.
        """
        if key in self._cache:
            return self._cache[key]

        session = self._load(key)
        if session is None:
            session = Session(key=key)

            # NEW: Load L0+L1 memory context for new sessions
            if self._memory_initialized:
                try:
                    memory_context = await self.memory.read_memory()
                    session.metadata["memory_context"] = memory_context
                    logger.debug(f"Loaded memory context: {len(memory_context.get('facts', ''))} bytes")
                except Exception as e:
                    logger.warning(f"Failed to load memory context: {e}")

        self._cache[key] = session
        return session

    def _load(self, key: str) -> Optional[Session]:
        """Load a session from disk."""
        path = self._get_session_path(key)
        if not path.exists():
            legacy_path = self._get_legacy_session_path(key)
            if legacy_path.exists():
                try:
                    shutil.move(str(legacy_path), str(path))
                    logger.info("Migrated session {} from legacy path", key)
                except Exception:
                    logger.exception("Failed to migrate session {}", key)

        if not path.exists():
            return None

        try:
            messages = []
            metadata = {}
            created_at = None
            last_consolidated = 0
            last_saved_idx = 0  # NEW

            with open(path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue

                    data = json.loads(line)

                    if data.get("_type") == "metadata":
                        metadata = data.get("metadata", {})
                        created_at = datetime.fromisoformat(data["created_at"]) if data.get("created_at") else None
                        last_consolidated = data.get("last_consolidated", 0)
                        last_saved_idx = data.get("last_saved_idx", 0)  # NEW
                    else:
                        messages.append(data)

            return Session(
                key=key,
                messages=messages,
                created_at=created_at or datetime.now(),
                metadata=metadata,
                last_consolidated=last_consolidated,
                last_saved_idx=last_saved_idx
            )
        except Exception as e:
            logger.warning("Failed to load session {}: {}", key, e)
            return None

    async def save(self, session: Session) -> None:
        """
        Save session to disk and store conversation in MemPalace.

        Args:
            session: The session to save
        """
        path = self._get_session_path(session.key)

        # Save to disk (keep for backward compatibility)
        with open(path, "w", encoding="utf-8") as f:
            metadata_line = {
                "_type": "metadata",
                "key": session.key,
                "created_at": session.created_at.isoformat(),
                "updated_at": session.updated_at.isoformat(),
                "metadata": session.metadata,
                "last_consolidated": session.last_consolidated,
                "last_saved_idx": session.last_saved_idx  # NEW
            }
            f.write(json.dumps(metadata_line, ensure_ascii=False) + "\n")
            for msg in session.messages:
                f.write(json.dumps(msg, ensure_ascii=False) + "\n")

        self._cache[session.key] = session

        # NEW: Store new messages in MemPalace
        if self._memory_initialized:
            try:
                # Store only new messages since last save
                new_messages = session.messages[session.last_saved_idx:]

                for msg in new_messages:
                    await self.memory.store_conversation_turn(
                        role=msg.get("role", ""),
                        content=msg.get("content", ""),
                        timestamp=msg.get("timestamp"),
                        metadata={
                            "session_key": session.key,
                            "tool_calls": msg.get("tool_calls"),
                            "tool_call_id": msg.get("tool_call_id")
                        }
                    )

                # Update last saved index
                session.last_saved_idx = len(session.messages)
                logger.debug(f"Stored {len(new_messages)} messages in MemPalace")

            except Exception as e:
                logger.error(f"Failed to store messages in MemPalace: {e}")

    def invalidate(self, key: str) -> None:
        """Remove a session from the in-memory cache."""
        self._cache.pop(key, None)

    def list_sessions(self) -> list[dict[str, Any]]:
        """
        List all sessions.

        Returns:
            List of session info dicts.
        """
        sessions = []

        for path in self.sessions_dir.glob("*.jsonl"):
            try:
                # Read just the metadata line
                with open(path, encoding="utf-8") as f:
                    first_line = f.readline().strip()
                    if first_line:
                        data = json.loads(first_line)
                        if data.get("_type") == "metadata":
                            key = data.get("key") or path.stem.replace("_", ":", 1)
                            sessions.append({
                                "key": key,
                                "created_at": data.get("created_at"),
                                "updated_at": data.get("updated_at"),
                                "path": str(path)
                            })
            except Exception:
                continue

        return sorted(sessions, key=lambda x: x.get("updated_at", ""), reverse=True)

    # NEW: Memory search method
    async def search_memory(self, query: str, limit: int = 5) -> list[dict]:
        """
        Search across all conversation history using MemPalace semantic search.

        Args:
            query: Search query
            limit: Maximum number of results

        Returns:
            List of matching conversations
        """
        if not self._memory_initialized:
            logger.warning("Memory not initialized, cannot search")
            return []

        return await self.memory.search_memory(query, limit=limit)

    # NEW: Knowledge graph methods
    async def add_memory_fact(
        self,
        subject: str,
        predicate: str,
        obj: str,
        valid_from: Optional[str] = None
    ) -> bool:
        """
        Add a fact to the knowledge graph.

        Args:
            subject: Entity subject
            predicate: Relationship
            obj: Object
            valid_from: When this became true

        Returns:
            True if successful
        """
        if not self._memory_initialized:
            return False

        return await self.memory.add_knowledge_fact(
            subject=subject,
            predicate=predicate,
            obj=obj,
            valid_from=valid_from
        )

    async def query_memory_graph(
        self,
        entity: str,
        as_of: Optional[str] = None
    ) -> list[dict]:
        """
        Query the knowledge graph for an entity.

        Args:
            entity: Entity to query
            as_of: Query what was true at this date

        Returns:
            List of facts
        """
        if not self._memory_initialized:
            return []

        return await self.memory.query_knowledge_graph(
            entity=entity,
            as_of=as_of
        )

    async def get_memory_status(self) -> dict:
        """Get MemPalace memory status."""
        if not self._memory_initialized:
            return {"initialized": False}

        return await self.memory.get_status()
