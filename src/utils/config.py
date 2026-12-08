"""Load JSON application configuration."""
from __future__ import annotations

from pathlib import Path
from utils.json_handler import read_json


def load_config(path: str | Path) -> dict:
    config = read_json(path)
    if not isinstance(config, dict):
        raise ValueError("Configuration root must be a JSON object.")
    return config
