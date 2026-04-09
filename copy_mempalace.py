#!/usr/bin/env python3
"""Copy mempalace package into nanobot as embedded dependency."""

import shutil
from pathlib import Path

def main():
    src = Path(__file__).parent.parent / "mempalace" / "mempalace"
    dst = Path(__file__).parent / "nanobot" / "mempalace"

    if not src.exists():
        print(f"Error: Source not found: {src}")
        return 1

    # Remove destination if exists
    if dst.exists():
        print(f"Removing existing {dst}...")
        shutil.rmtree(dst)

    # Copy entire tree
    print(f"Copying {src} -> {dst}...")
    shutil.copytree(src, dst)

    # Report
    py_files = list(dst.rglob("*.py"))
    dirs = [d for d in dst.rglob("*") if d.is_dir()]

    print(f"✓ Copied {len(py_files)} Python files")
    print(f"✓ Created {len(dirs)} subdirectories")
    print(f"✓ Total size: {sum(f.stat().st_size for f in dst.rglob('*') if f.is_file()) / 1024:.1f} KB")

    # List key files
    key_files = [
        "__init__.py",
        "config.py",
        "mcp_server.py",
        "cli.py",
        "palace_graph.py",
        "vector_store.py",
        "knowledge_graph.py",
    ]

    print("\nKey files:")
    for kf in key_files:
        if (dst / kf).exists():
            print(f"  ✓ {kf}")

    return 0

if __name__ == "__main__":
    exit(main())
