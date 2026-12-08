"""Build MANIFEST.json with SHA-256 for files in this source package."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDE_DIRS = {"__pycache__", ".pytest_cache", ".venv", "venv", ".git"}
files = []
for path in sorted(ROOT.rglob("*")):
    if not path.is_file() or path.name == "MANIFEST.json":
        continue
    if any(part in EXCLUDE_DIRS for part in path.parts):
        continue
    relative = path.relative_to(ROOT).as_posix()
    raw = path.read_bytes()
    files.append({"path": relative, "size_bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
manifest = {
    "project": "P06 – IT Helpdesk Rule-Based Agent",
    "phase": "5",
    "manifest_version": "1.0",
    "file_count": len(files),
    "files": files,
}
(ROOT / "MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"MANIFEST generated: {len(files)} files")
