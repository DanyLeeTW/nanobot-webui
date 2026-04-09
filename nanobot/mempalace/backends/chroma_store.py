"""ChromaDB vector store backend for MemPalace."""

import os
from typing import Any, Optional

import chromadb


class ChromaBackend:
    """ChromaDB vector store backend with per-instance caching.

    Thread-safe: Each instance maintains its own client/collection cache.
    Use separate instances for concurrent access.

    Example:
        >>> backend = ChromaBackend("/path/to/palace", "mempalace_drawers")
        >>> collection = backend.get_collection(create=True)
        >>> collection.add(documents=["test"], ids=["1"], metadatas=[{}])
    """

    def __init__(self, palace_path: str, collection_name: str):
        """Initialize ChromaDB backend.

        Args:
            palace_path: Path to the palace directory
            collection_name: Name of the ChromaDB collection
        """
        self.palace_path = palace_path
        self.collection_name = collection_name
        self._client: Any = None
        self._collection: Optional[chromadb.Collection] = None

    def get_collection(self, create: bool = False) -> chromadb.Collection:
        """Get or create the ChromaDB collection.

        Args:
            create: If True, create collection if it doesn't exist

        Returns:
            The ChromaDB collection

        Raises:
            Exception: If collection doesn't exist and create=False
        """
        os.makedirs(self.palace_path, exist_ok=True)

        if self._client is None:
            self._client = chromadb.PersistentClient(path=self.palace_path)

        if create:
            self._collection = self._client.get_or_create_collection(self.collection_name)
        elif self._collection is None:
            self._collection = self._client.get_collection(self.collection_name)

        assert self._collection is not None  # Type guard
        return self._collection

    def reset_collection(self) -> chromadb.Collection:
        """Delete and recreate the collection.

        Returns:
            A fresh collection instance
        """
        self._collection = None

        if self._client is None:
            self._client = chromadb.PersistentClient(path=self.palace_path)

        try:
            self._client.delete_collection(self.collection_name)
        except Exception:
            pass

        return self._client.create_collection(self.collection_name)


# Module-level convenience functions (backward compatible)
_default_backend: Optional[ChromaBackend] = None


def get_chroma_collection(palace_path: str, collection_name: str, create: bool = False):
    """Get or create a ChromaDB collection (module-level convenience).

    Uses module-level caching for backward compatibility.
    For thread-safe access, use ChromaBackend class directly.

    Args:
        palace_path: Path to the palace directory
        collection_name: Name of the ChromaDB collection
        create: If True, create collection if it doesn't exist

    Returns:
        VectorCollection: The ChromaDB collection
    """
    global _default_backend

    if _default_backend is None or \
       _default_backend.palace_path != palace_path or \
       _default_backend.collection_name != collection_name:
        _default_backend = ChromaBackend(palace_path, collection_name)

    return _default_backend.get_collection(create=create)


def reset_chroma_collection(palace_path: str, collection_name: str):
    """Delete and recreate a ChromaDB collection.

    Args:
        palace_path: Path to the palace directory
        collection_name: Name of the ChromaDB collection

    Returns:
        VectorCollection: A fresh collection instance
    """
    backend = ChromaBackend(palace_path, collection_name)
    return backend.reset_collection()
