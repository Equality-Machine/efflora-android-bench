#!/usr/bin/env python3
"""Remove harness-specific instructions, preserving all application behavior."""
import argparse
import json
import shutil
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("root", type=Path)
p.add_argument("--record", type=Path)
args = p.parse_args()
root = args.root.resolve()
names = {"AGENTS.md", "AGENT.md", "CLAUDE.md", "GEMINI.md", ".claude", ".gemini", ".agents", ".cursor", ".cursorrules", ".mcp.json"}
removed = []
for item in sorted(root.rglob("*"), key=lambda x: len(x.parts)):
    rel = item.relative_to(root)
    if ".git" in rel.parts or not item.exists():
        continue
    if item.name in names or rel.parts[0] == ".github":
        removed.append(str(rel))
        if item.is_dir() and not item.is_symlink():
            shutil.rmtree(item)
        else:
            item.unlink()
if args.record:
    args.record.write_text(json.dumps({"removed": removed, "application_changes": []}, indent=2) + "\n")
print(json.dumps({"removed": removed, "application_changes": []}))
