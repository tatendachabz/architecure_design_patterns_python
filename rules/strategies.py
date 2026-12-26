"""Interchangeable period-window and weekly-calorie strategies."""

from dataclasses import dataclass
from datetime import datetime, timedelta

from models.enums import Period


@dataclass
class PeriodWindow:
    period: Period
    start: datetime
    end: datetime


class DayPeriodStrategy:
    def window(self, now: datetime) -> PeriodWindow:
        return PeriodWindow(Period.DAY, now - timedelta(days=1), now)

    def weekly(self, total: int) -> int:
        return total * 7


class WeekPeriodStrategy:
    def window(self, now: datetime) -> PeriodWindow:
        return PeriodWindow(Period.WEEK, now - timedelta(days=7), now)

    def weekly(self, total: int) -> int:
        return total


class MonthPeriodStrategy:
    def window(self, now: datetime) -> PeriodWindow:
        return PeriodWindow(Period.MONTH, now - timedelta(days=30), now)

    def weekly(self, total: int) -> int:
        return int(round(total * 7 / 30))
