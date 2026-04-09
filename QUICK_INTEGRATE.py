#!/usr/bin/env python3
"""Integration executor - runs when called."""
import shutil
import re
from pathlib import Path

# Execute integration
nanobot_root = Path(__file__).parent
source = nanobot_root.parent / "mempalace" / "mempalace"
dest = nanobot_root / "nanobot" / "mempalace"

# Copy
if dest.exists():
    shutil.rmtree(dest)
shutil.copytree(source, dest)

# Update imports
for py_file in dest.rglob("*.py"):
    content = py_file.read_text()
    original = content
    content = re.sub(r'from \.(\w+) import', r'from nanobot.mempalace.\1 import', content)
    content = re.sub(r'from \.\.(\w+) import', r'from nanobot.mempalace.\1 import', content)
    content = re.sub(r'from \. import', r'from nanobot.mempalace import', content)
    content = re.sub(r'from \.\. import', r'from nanobot.mempalace import', content)
    if content != original:
        py_file.write_text(content)

print(f"Integration complete: {len(list(dest.rglob('*.py')))} files")
