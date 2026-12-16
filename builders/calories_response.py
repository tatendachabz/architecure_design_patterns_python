"""Builder for the multi-step GET /calories response."""
from datetime import datetime
from typing import Optional

from models.data import CaloriesLog, CaloriesResponse
from models.enums import Period


class CaloriesResponseBuilder:
    def __init__(self) -> None:
        self._period: Optional[Period] = None
        self._window_from: Optional[str] = None
        self._to: Optional[str] = None
        self._total_calories: Optional[int] = None
        self._count: Optional[int] = None
        self._logs: list[CaloriesLog] = []

    def set_window(self, period: Period, start: datetime, end: datetime) -> "CaloriesResponseBuilder":
        self._period = period
        self._window_from = start.strftime("%Y-%m-%dT%H:%M:%S")
        self._to = end.strftime("%Y-%m-%dT%H:%M:%S")
        return self

    def add_totals(self, total_calories: int, count: int) -> "CaloriesResponseBuilder":
        self._total_calories = total_calories
        self._count = count
        return self

    def add_logs(self, logs: list[CaloriesLog]) -> "CaloriesResponseBuilder":
        self._logs = list(logs)
        return self

    def get_result(self) -> CaloriesResponse:
        if None in (self._period, self._window_from, self._to, self._total_calories, self._count):
            raise ValueError("window and totals must be set before building the response")
        return CaloriesResponse(
            period=self._period,
            window_from=self._window_from,
            to=self._to,
            total_calories=self._total_calories,
            count=self._count,
            logs=list(self._logs),
        )
