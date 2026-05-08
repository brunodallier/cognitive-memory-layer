import json
from pathlib import Path
from datetime import datetime


class MemoryStats:
    def __init__(self, stats_file=".memory_stats.json"):
        self.stats_file = Path(stats_file)
        self.data = self._load()

    def _load(self):
        if self.stats_file.exists():
            try:
                return json.loads(self.stats_file.read_text())
            except (json.JSONDecodeError, IOError):
                return self._default_stats()
        return self._default_stats()

    @staticmethod
    def _default_stats():
        return {
            "retrievals": 0,
            "saves": 0,
            "reflections": 0,
            "deduped": 0,
            "last_retrieval": None,
            "last_save": None,
            "last_reflection": None,
            "memory_types": {}
        }

    def record_retrieval(self, query: str, count: int):
        self.data["retrievals"] += 1
        self.data["last_retrieval"] = datetime.now().isoformat()
        self.data["memory_types"]["retrieval"] = self.data["memory_types"].get("retrieval", 0) + count
        self._save()

    def record_save(self, memory_type: str, title: str):
        self.data["saves"] += 1
        self.data["last_save"] = datetime.now().isoformat()
        self.data["memory_types"][memory_type] = self.data["memory_types"].get(memory_type, 0) + 1
        self._save()

    def record_reflection(self, reflection_title: str):
        self.data["reflections"] += 1
        self.data["last_reflection"] = datetime.now().isoformat()
        self._save()

    def record_dedup(self):
        self.data["deduped"] += 1
        self._save()

    def _save(self):
        self.stats_file.write_text(json.dumps(self.data, indent=2))

    def summary(self):
        return self.data
