"""Qdrant vector store backend for MemPalace.

This module provides Qdrant backend support for large-scale vector storage.
Dependencies: qdrant-client[fastembed]
"""

from nanobot.mempalace.config import MempalaceConfig


def get_qdrant_collection(config: MempalaceConfig, collection_name: str, create: bool = False):
    """Get or create a Qdrant collection.

    Args:
        config: MempalaceConfig instance with qdrant_url set
        collection_name: Name of the Qdrant collection
        create: If True, create collection if it doesn't exist

    Returns:
        Qdrant collection instance

    Raises:
        ValueError: If qdrant_url is not configured
    """
    # This will be implemented when Qdrant support is fully added
    # For now, this is a placeholder that satisfies the import
    raise NotImplementedError(
        "Qdrant backend is not yet implemented.\n"
        "Use ChromaDB backend (default) for now:\n"
        "  unset MEMPALACE_VECTOR_BACKEND\n"
        "Or watch for future releases with Qdrant support."
    )


def reset_qdrant_collection(config: MempalaceConfig, collection_name: str):
    """Delete and recreate a Qdrant collection.

    Args:
        config: MempalaceConfig instance with qdrant_url set
        collection_name: Name of the Qdrant collection

    Returns:
        Fresh Qdrant collection instance
    """
    raise NotImplementedError(
        "Qdrant backend is not yet implemented.\n"
        "Use ChromaDB backend (default) for now."
    )
