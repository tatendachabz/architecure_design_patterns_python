"""Commands that mutate only the record lists supplied by the caller."""

from dataclasses import asdict, dataclass
from datetime import datetime

from factories.records import create_log_row
from models.data import LogRow


@dataclass
class LoggedSession:
    entry: LogRow
    calories: int
    weekly_total: int
    logs: list
    notices: list


@dataclass
class UndoneLog:
    removed: LogRow
    logs: list


class LogSessionCommand:
    def __init__(self, service, activity_type: str, minutes: float) -> None:
        self.service = service
        self.activity_type = activity_type
        self.minutes = minutes
        self.entry = None

    def execute(self, activities, logs, notices):
        calories = self.service.calculate_calories(
            activities, self.activity_type, self.minutes
        )
        if calories is None:
            return None

        now = datetime.now().replace(microsecond=0)
        self.entry = create_log_row(
            self.activity_type,
            self.minutes,
            now.strftime("%Y-%m-%dT%H:%M:%S"),
        )
        logs.append(self.entry)

        window = self.service.resolve_period_window("week", now)
        weekly_total, _ = self.service.sum_burned_calories(
            activities, logs, window.start, window.end, announce_unknown=False
        )
        notices.extend(
            self.service.build_notices(self.entry, calories, weekly_total)
        )
        return LoggedSession(self.entry, calories, weekly_total, logs, notices)


class UndoLogCommand:
    def __init__(self) -> None:
        self.removed = None

    def execute(self, logs):
        if not logs:
            return None
        self.removed = logs.pop()
        return UndoneLog(self.removed, logs)
