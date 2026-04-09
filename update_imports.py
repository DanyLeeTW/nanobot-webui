#!/usr/bin/env python3
"""Update all mempalace imports to nanobot.mempalace absolute imports."""

import re
from pathlib import Path

def update_imports(file_path: Path) -> bool:
    """Update imports in a single file. Returns True if changes were made."""
    try:
        content = file_path.read_text()
        original = content

        # Pattern 1: from .module import X → from nanobot.mempalace.module import X
        content = re.sub(
            r'from \.(\w+) import',
            r'from nanobot.mempalace.\1 import',
            content
        )

        # Pattern 2: from ..module import X → from nanobot.mempalace.module import X
        content = re.sub(
            r'from \.\.(\w+) import',
            r'from nanobot.mempalace.\1 import',
            content
        )

        # Pattern 3: from . import X → from nanobot.mempalace import X
        content = re.sub(
            r'from \. import',
            r'from nanobot.mempalace import',
            content
        )

        # Pattern 4: from .. import X → from nanobot.mempalace import X
        content = re.sub(
            r'from \.\. import',
            r'from nanobot.mempalace import',
            content
        )

        if content != original:
            file_path.write_text(content)
            return True
        return False
    except Exception as e:
        print(f"Error processing {file_path}: {e}")
        return False

def main():
    """Process all Python files in nanobot/mempalace."""
    mempalace_dir = Path(__file__).parent / "nanobot" / "mempalace"

    if not mempalace_dir.exists():
        print(f"Error: {mempalace_dir} does not exist")
        print("Run copy_mempalace.py first")
        return 1

    print(f"Updating imports in {mempalace_dir}...\n")

    updated = 0
    total = 0

    for py_file in mempalace_dir.rglob("*.py"):
        total += 1
        if update_imports(py_file):
            updated += 1
            relative_path = py_file.relative_to(mempalace_dir)
            print(f"  ✓ {relative_path}")

    print(f"\n📊 Results:")
    print(f"  Total files: {total}")
    print(f"  Updated: {updated}")
    print(f"  Unchanged: {total - updated}")

    return 0

if __name__ == "__main__":
    exit(main())
