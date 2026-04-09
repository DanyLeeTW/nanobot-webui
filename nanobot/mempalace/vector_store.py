"""
Vector store backend abstraction for MemPalace.

Supports multiple backends:
- ChromaDB (default, built-in)
- Qdrant (optional, for large-scale deployments)
"""

from typing import Optional

from nanobot.mempalace.config import MempalaceConfig, DEFAULT_COLLECTION_NAME


def get_collection(
    palace_path: str,
    config: Optional[MempalaceConfig] = None,
    create: bool = False,
    collection_name: Optional[str] = None,
):
    """Get vector collection with proper error handling.

    Args:
        palace_path: Path to the palace directory
        config: MempalaceConfig instance (optional)
        create: If True, create collection if it doesn't exist
        collection_name: Name of the collection (optional)

    Returns:
        Vector collection instance

    Raises:
        ImportError: If Qdrant backend is requested but dependencies are missing
        ValueError: If Qdrant backend is requested but URL is not configured
    """
    cfg = config or MempalaceConfig()
    backend = getattr(cfg, "vector_backend", "chroma")
    col_name = collection_name or getattr(cfg, "collection_name", DEFAULT_COLLECTION_NAME)

    if backend == "qdrant":
        try:
            from nanobot.mempalace.backends.qdrant_store import get_qdrant_collection
        except ImportError as e:
            raise ImportError(
                "Qdrant backend requires 'qdrant-client[fastembed]'.\n"
                f"Install with: pip install mempalace[qdrant]\n"
                f"Original error: {e}"
            ) from e

        return get_qdrant_collection(cfg, col_name, create=create)

    # ChromaDB fallback (always available)
    from nanobot.mempalace.backends.chroma_store import get_chroma_collection
    return get_chroma_collection(palace_path, col_name, create=create)


def reset_collection(
    palace_path: str,
    config: Optional[MempalaceConfig] = None,
    collection_name: Optional[str] = None,
):
    """Delete and recreate the vector collection.

    Args:
        palace_path: Path to the palace directory
        config: MempalaceConfig instance (optional)
        collection_name: Name of the collection (optional)

    Returns:
        Fresh collection instance
    """
    cfg = config or MempalaceConfig()
    backend = getattr(cfg, "vector_backend", "chroma")
    col_name = collection_name or getattr(cfg, "collection_name", DEFAULT_COLLECTION_NAME)

    if backend == "qdrant":
        from nanobot.mempalace.backends.qdrant_store import reset_qdrant_collection
        return reset_qdrant_collection(cfg, col_name)

    from nanobot.mempalace.backends.chroma_store import reset_chroma_collection
    return reset_chroma_collection(palace_path, col_name)
