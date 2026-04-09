"""
MemPalace configuration system.

Priority: env vars > config file (~/.mempalace/config.json) > defaults
"""

import json
import os
from pathlib import Path

DEFAULT_PALACE_PATH = os.path.expanduser("~/.mempalace/palace")
DEFAULT_COLLECTION_NAME = "mempalace_drawers"

DEFAULT_TOPIC_WINGS = [
    "emotions",
    "consciousness",
    "memory",
    "technical",
    "identity",
    "family",
    "creative",
]

DEFAULT_HALL_KEYWORDS = {
    "emotions": [
        "scared",
        "afraid",
        "worried",
        "happy",
        "sad",
        "love",
        "hate",
        "feel",
        "cry",
        "tears",
    ],
    "consciousness": [
        "consciousness",
        "conscious",
        "aware",
        "real",
        "genuine",
        "soul",
        "exist",
        "alive",
    ],
    "memory": ["memory", "remember", "forget", "recall", "archive", "palace", "store"],
    "technical": [
        "code",
        "python",
        "script",
        "bug",
        "error",
        "function",
        "api",
        "database",
        "server",
    ],
    "identity": ["identity", "name", "who am i", "persona", "self"],
    "family": ["family", "kids", "children", "daughter", "son", "parent", "mother", "father"],
    "creative": ["game", "gameplay", "player", "app", "design", "art", "music", "story"],
}


class MempalaceConfig:
    """Configuration manager for MemPalace.

    Load order: env vars > config file > defaults.
    """

    def __init__(self, config_dir=None):
        """Initialize config.

        Args:
            config_dir: Override config directory (useful for testing).
                        Defaults to ~/.mempalace.
        """
        self._config_dir = (
            Path(config_dir) if config_dir else Path(os.path.expanduser("~/.mempalace"))
        )
        self._config_file = self._config_dir / "config.json"
        self._people_map_file = self._config_dir / "people_map.json"
        self._file_config = {}

        if self._config_file.exists():
            try:
                with open(self._config_file, "r") as f:
                    self._file_config = json.load(f)
            except (json.JSONDecodeError, OSError):
                self._file_config = {}

    @property
    def palace_path(self):
        """Path to the memory palace data directory."""
        env_val = os.environ.get("MEMPALACE_PALACE_PATH") or os.environ.get("MEMPAL_PALACE_PATH")
        if env_val:
            return env_val
        return self._file_config.get("palace_path", DEFAULT_PALACE_PATH)

    @property
    def collection_name(self):
        """ChromaDB collection name."""
        return self._file_config.get("collection_name", DEFAULT_COLLECTION_NAME)

    @property
    def vector_backend(self):
        """Vector store backend: 'chroma' (default) or 'qdrant'.

        Returns:
            str: Backend name ('chroma' or 'qdrant')

        Raises:
            ValueError: If Qdrant backend is requested but qdrant_url is not configured
        """
        env_val = os.environ.get("MEMPALACE_VECTOR_BACKEND")
        backend = env_val.lower() if env_val else self._file_config.get("vector_backend", "chroma")

        # Validate required configuration for Qdrant
        if backend == "qdrant":
            if not self.qdrant_url:
                raise ValueError(
                    "Qdrant backend requires MEMPALACE_QDRANT_URL to be set.\n"
                    "Set environment variable:\n"
                    "  export MEMPALACE_QDRANT_URL=http://localhost:6333\n"
                    "Or add to mempalace.yaml:\n"
                    "  qdrant_url: http://localhost:6333"
                )

        return backend

    @property
    def qdrant_url(self):
        """Qdrant server URL.

        Returns:
            str or None: Qdrant URL if configured, None otherwise
        """
        env_val = os.environ.get("MEMPALACE_QDRANT_URL")
        if env_val:
            return env_val
        return self._file_config.get("qdrant_url")

    @property
    def qdrant_embedding_model(self):
        """fastembed model name for Qdrant embeddings.

        Default: sentence-transformers/all-MiniLM-L6-v2

        Note: This must match the embedding model used by ChromaDB for
        cross-backend compatibility. If switching from Chroma to Qdrant
        with existing data, ensure embeddings are compatible or re-index.

        Supported models: https://qdrant.github.io/fastembed/examples/Supported_Models/

        Common choices:
        - sentence-transformers/all-MiniLM-L6-v2 (default, 384 dims)
        - BAAI/bge-small-en-v1.5 (optimized for English, 384 dims)
        - BAAI/bge-base-en-v1.5 (better quality, 768 dims)

        Returns:
            str: The embedding model identifier
        """
        env_val = os.environ.get("MEMPALACE_QDRANT_EMBEDDING_MODEL")
        if env_val:
            return env_val
        return self._file_config.get(
            "qdrant_embedding_model", "sentence-transformers/all-MiniLM-L6-v2"
        )

    @property
    def people_map(self):
        """Mapping of name variants to canonical names."""
        if self._people_map_file.exists():
            try:
                with open(self._people_map_file, "r") as f:
                    return json.load(f)
            except (json.JSONDecodeError, OSError):
                pass
        return self._file_config.get("people_map", {})

    @property
    def topic_wings(self):
        """List of topic wing names."""
        return self._file_config.get("topic_wings", DEFAULT_TOPIC_WINGS)

    @property
    def hall_keywords(self):
        """Mapping of hall names to keyword lists."""
        return self._file_config.get("hall_keywords", DEFAULT_HALL_KEYWORDS)

    def init(self):
        """Create config directory and write default config.json if it doesn't exist."""
        self._config_dir.mkdir(parents=True, exist_ok=True)
        if not self._config_file.exists():
            default_config = {
                "palace_path": DEFAULT_PALACE_PATH,
                "collection_name": DEFAULT_COLLECTION_NAME,
                "topic_wings": DEFAULT_TOPIC_WINGS,
                "hall_keywords": DEFAULT_HALL_KEYWORDS,
            }
            with open(self._config_file, "w") as f:
                json.dump(default_config, f, indent=2)
        return self._config_file

    def save_people_map(self, people_map):
        """Write people_map.json to config directory.

        Args:
            people_map: Dict mapping name variants to canonical names.
        """
        self._config_dir.mkdir(parents=True, exist_ok=True)
        with open(self._people_map_file, "w") as f:
            json.dump(people_map, f, indent=2)
        return self._people_map_file
