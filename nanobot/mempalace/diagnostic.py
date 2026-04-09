"""Diagnostic command for MemPalace configuration.

Provides health checks and configuration validation to help
diagnose common issues and verify setup.
"""

import os
import sys
from pathlib import Path


def doctor():
    """Run diagnostic checks on MemPalace configuration.

    Returns:
        int: Exit code (0 = all checks pass, 1 = some checks failed)
    """
    print("🏥 MemPalace Doctor - Configuration Diagnostic\n")

    checks = []

    # Check Python version
    py_version = sys.version_info
    py_ok = py_version >= (3, 8)
    checks.append((
        "Python version",
        py_ok,
        f"{py_version.major}.{py_version.minor}.{py_version.micro}",
        "Python 3.8+ required"
    ))

    # Check palace directory
    palace_path = os.environ.get("MEMPALACE_PALACE_PATH", "~/.mempalace/palace")
    palace_path = os.path.expanduser(palace_path)
    palace_exists = Path(palace_path).exists()
    checks.append((
        "Palace directory",
        palace_exists or True,  # Not critical if doesn't exist yet
        palace_path,
        "Run 'mempalace init' to create"
    ))

    # Check backend configuration
    backend = os.environ.get("MEMPALACE_VECTOR_BACKEND", "chroma")
    backend_valid = backend in ["chroma", "qdrant"]
    checks.append((
        "Vector backend",
        backend_valid,
        backend,
        "Valid options: chroma, qdrant"
    ))

    # Check Qdrant configuration if selected
    if backend == "qdrant":
        qdrant_url = os.environ.get("MEMPALACE_QDRANT_URL")
        checks.append((
            "Qdrant URL",
            bool(qdrant_url),
            qdrant_url or "Not set",
            "Set MEMPALACE_QDRANT_URL environment variable"
        ))

        # Check qdrant-client installation
        try:
            import qdrant_client
            checks.append((
                "qdrant-client",
                True,
                f"Installed (v{qdrant_client.__version__})",
                ""
            ))
        except ImportError:
            checks.append((
                "qdrant-client",
                False,
                "Not installed",
                "Install with: pip install mempalace[qdrant]"
            ))

    # Check ChromaDB (should always be available)
    try:
        import chromadb
        checks.append((
            "chromadb",
            True,
            f"Installed (v{chromadb.__version__})",
            ""
        ))
    except ImportError:
        checks.append((
            "chromadb",
            False,
            "Not installed",
            "Core dependency - install with: pip install mempalace"
        ))

    # Check config file
    config_dir = Path.home() / ".mempalace"
    config_file = config_dir / "config.json"
    config_exists = config_file.exists()
    checks.append((
        "Config file",
        config_exists or True,  # Optional
        str(config_file) if config_exists else "Not created (using defaults)",
        "Run 'mempalace init' to create config"
    ))

    # Check required Python packages
    required_packages = ["chromadb"]
    for package in required_packages:
        try:
            __import__(package)
            checks.append((
                f"Package: {package}",
                True,
                "Installed",
                ""
            ))
        except ImportError:
            checks.append((
                f"Package: {package}",
                False,
                "Missing",
                f"Install with: pip install {package}"
            ))

    # Print results
    print("Configuration Checks:\n")
    max_name_len = max(len(name) for name, _, _, _ in checks)

    for name, status, detail, hint in checks:
        icon = "✅" if status else "❌"
        name_padded = name.ljust(max_name_len)
        print(f"{icon} {name_padded}: {detail}")

        if not status and hint:
            print(f"   💡 {hint}")

    # Overall status
    all_ok = all(status for _, status, _, _ in checks)

    print(f"\n{'='*60}")
    if all_ok:
        print("✅ All checks passed! MemPalace is configured correctly.")
        print("\nNext steps:")
        print("  • Initialize palace: mempalace init")
        print("  • Mine conversations: mempalace mine <path>")
        print("  • Run tests: python -m pytest tests/ -v")
    else:
        print("❌ Some checks failed. See hints above for fixes.")

    print(f"{'='*60}\n")

    return 0 if all_ok else 1


def main():
    """Entry point for mempalace doctor command."""
    sys.exit(doctor())


if __name__ == "__main__":
    main()
