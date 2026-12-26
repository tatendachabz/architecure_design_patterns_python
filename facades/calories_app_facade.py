"""Facade for persistence and the external macros integration."""

from dataclasses import asdict, is_dataclass
from typing import Any, Optional

from adapters.database_adapter import DatabaseAdapter
from adapters.macros_adapter import MacrosAdapter
from factories.records import create_activity_records, create_log_records, create_user_records
from models.data import UserRecord
from models.enums import ActivityLevel


class CaloriesAppFacade:
    """Coordinate database and macros adapters without owning business rules."""

    def __init__(
        self,
        database: Optional[DatabaseAdapter] = None,
        macros_adapter: Optional[MacrosAdapter] = None,
    ) -> None:
        self.database = database or DatabaseAdapter()
        self.macros_adapter = macros_adapter or MacrosAdapter()

    def get_activities(self):
        return create_activity_records(self.database.get_activities())

    def get_logs(self):
        return create_log_records(self.database.get_logs())

    def get_notices(self) -> list[dict[str, Any]]:
        return self.database.get_notices()

    def get_user(self) -> Optional[UserRecord]:
        data = self.database.get_user()
        if not isinstance(data, dict):
            return None
        try:
            return create_user_records(data)[0]
        except (TypeError, KeyError):
            return None

    @staticmethod
    def _records_to_dict(rows):
        return [asdict(row) if is_dataclass(row) else row for row in rows]

    def update_logs(self, logs) -> None:
        self.database.update_logs(self._records_to_dict(logs))

    def update_notices(self, notices) -> None:
        self.database.update_notices(self._records_to_dict(notices))

    def get_targets(self, user: UserRecord, lifestyle: ActivityLevel):
        return self.macros_adapter.get_targets(user, lifestyle)

    def activity_name(self, lifestyle: ActivityLevel) -> str:
        return self.macros_adapter.activity_name(lifestyle)
