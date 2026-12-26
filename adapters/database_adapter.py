"""JSON persistence adapter used by the application facade."""

import json
from pathlib import Path
from typing import Any, Optional


class DatabaseAdapter:
    """Hide JSON file access behind a small persistence interface."""

    def __init__(self, data_dir: Any = "data") -> None:
        self.data_dir = Path(data_dir)

    def read(self, name: str, default: Any) -> Any:
        try:
            return json.loads((self.data_dir / name).read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError):
            return default

    def write(self, name: str, value: Any) -> None:
        (self.data_dir / name).write_text(
            json.dumps(value, indent=2), encoding="utf-8"
        )

    def get_activities(self) -> list[dict[str, Any]]:
        return self.read("activities.json", [])

    def get_logs(self) -> list[dict[str, Any]]:
        return self.read("logs.json", [])

    def get_notices(self) -> list[dict[str, Any]]:
        return self.read("notices.json", [])

    def get_user(self) -> Optional[dict[str, Any]]:
        return self.read("user.json", None)

    def update_logs(self, logs: list[dict[str, Any]]) -> None:
        self.write("logs.json", logs)

    def update_notices(self, notices: list[dict[str, Any]]) -> None:
        self.write("notices.json", notices)
