"""Application-independent business rules for calorie tracking."""

from datetime import datetime
from typing import Any

from factories.records import burned_calories, create_calories_log
from models.const import CAL_PER_HOUR, LIFESTYLE_ACTIVITY, MIN_CAL_PER_WEEK
from models.enums import ActivityLevel, Gender, Period
from rules.strategies import (
    DayPeriodStrategy,
    MonthPeriodStrategy,
    PeriodWindow,
    WeekPeriodStrategy,
)


class BusinessRulesService:
    """Apply calorie, period, lifestyle, and notice rules to supplied records."""

    def __init__(self) -> None:
        self._period_strategies = {
            Period.DAY: DayPeriodStrategy(),
            Period.WEEK: WeekPeriodStrategy(),
            Period.MONTH: MonthPeriodStrategy(),
        }

    def resolve_period_window(self, period, now: datetime | None = None):
        strategy = self._period_strategies.get(period)
        if strategy is None:
            return None
        moment = datetime.now() if now is None else now
        return strategy.window(moment)

    def scale_weekly_calories(self, period: Period, total: int) -> int:
        strategy = self._period_strategies.get(period)
        if strategy is None:
            return 0
        return strategy.weekly(total)

    def sum_burned_calories(
        self, activities, logs, start: datetime, end: datetime,
        announce_unknown: bool = False,
    ):
        rates = {row.name: row.calories_per_60_min for row in activities}
        total = 0
        matched = []
        for item in logs:
            when = datetime.strptime(item.logged_at, "%Y-%m-%dT%H:%M:%S")
            if when < start or when > end:
                continue
            per_hour = self._per_hour(item.type, rates)
            if per_hour is None:
                if announce_unknown:
                    print("skipping unknown activity", item.type)
                continue
            calories = burned_calories(per_hour, item.minutes)
            total += calories
            matched.append(create_calories_log(item, calories))
        return total, matched

    def calculate_calories(self, activities, activity_type: str, minutes: float):
        per_hour = self._per_hour(activity_type, activities)
        if per_hour is None:
            return None
        return burned_calories(per_hour, minutes)

    def choose_lifestyle(self, weekly_total: int, gender: str) -> ActivityLevel:
        gender_value = Gender(gender)
        level = ActivityLevel.NOT_ACTIVE
        for candidate in ActivityLevel:
            minimum = LIFESTYLE_ACTIVITY[candidate][gender_value][MIN_CAL_PER_WEEK]
            if weekly_total >= minimum:
                level = candidate
        return level

    def _per_hour(self, activity_type: str, activities):
        if isinstance(activities, dict):
            return activities.get(activity_type)
        for row in activities:
            name = row.get("name") if isinstance(row, dict) else row.name
            if name == activity_type:
                return row.get(CAL_PER_HOUR) if isinstance(row, dict) else row.calories_per_60_min
        return None
