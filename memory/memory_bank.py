import json
import os
from datetime import datetime
from typing import Any, Dict, Optional

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
MEMORY_DIR = os.path.join(BASE_DIR, 'data')
MEMORY_PATH = os.path.join(MEMORY_DIR, 'memory_bank.json')


class InMemorySessionService:
    """Ephemeral session memory for a single run."""
    def __init__(self) -> None:
        self._state: Dict[str, Any] = {}

    def set(self, key: str, value: Any) -> None:
        self._state[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        return self._state.get(key, default)

    def all(self) -> Dict[str, Any]:
        return dict(self._state)


class MemoryBank:
    """Simple JSON-backed memory bank for long-term insights."""
    def __init__(self, path: Optional[str] = None) -> None:
        self.path = path or MEMORY_PATH
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        self._load()

    def _load(self) -> None:
        if os.path.exists(self.path):
            try:
                with open(self.path, 'r', encoding='utf-8') as f:
                    self._store = json.load(f)
            except Exception:
                self._store = {"insights": {}, "stats": {}}
        else:
            self._store = {"insights": {}, "stats": {}}

    def _save(self) -> None:
        with open(self.path, 'w', encoding='utf-8') as f:
            json.dump(self._store, f, indent=2)

    def update_insight(self, key: str, value: Any) -> None:
        self._store.setdefault('insights', {})[key] = value
        self._save()

    def increment_stat(self, key: str, inc: int = 1) -> None:
        stats = self._store.setdefault('stats', {})
        stats[key] = int(stats.get(key, 0)) + inc
        self._save()

    def get_insight(self, key: str, default: Any = None) -> Any:
        return self._store.get('insights', {}).get(key, default)

    def get_stats(self) -> Dict[str, Any]:
        return dict(self._store.get('stats', {}))

    def all(self) -> Dict[str, Any]:
        return dict(self._store)

    def record_bedtime_pattern(self, bed_time: str) -> None:
        # Track late-sleep frequency
        try:
            hh = int(bed_time.split(':')[0])
            late = 1 if hh >= 0 and hh >= 0 and (hh > 0) else 0  # after midnight
        except Exception:
            late = 0
        if late:
            self.increment_stat('late_bedtime_days', 1)
        self.increment_stat('total_days', 1)
        stats = self.get_stats()
        total = max(1, int(stats.get('total_days', 1)))
        late_ratio = int(stats.get('late_bedtime_days', 0)) / total
        if late_ratio >= 0.6:
            self.update_insight('habit', 'user frequently sleeps past midnight')
