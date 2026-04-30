from __future__ import annotations

import json
from pathlib import Path


class JsonCache:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text("{}", encoding="utf-8")

    def _load(self) -> dict:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}

    def get(self, key: str):
        data = self._load()
        return data.get(key)

    def set(self, key: str, value) -> None:
        data = self._load()
        data[key] = value
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")
