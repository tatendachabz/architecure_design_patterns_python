"""Facade coordinating profile, activity, and macros subsystems for GET /targets."""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

from adapters.macros_adapter import MacrosAdapter, MacrosApiError
from factories.records import (
    burned_calories,
    create_log_records,
    create_period_request,
    create_user_records,
)
from models.const import CAL_PER_HOUR, LIFESTYLE_ACTIVITY, MIN_CAL_PER_WEEK
from models.enums import ActivityLevel, Gender


class TargetsFacade:
    """Provide one operation for calculating daily targets for a requested period."""

    def __init__(
        self,
        adapter: Optional[MacrosAdapter] = None,
        data_dir: str | Path = "data",
    ) -> None:
        self.adapter = adapter or MacrosAdapter()
        self.data_dir = Path(data_dir)

    def get_targets(
        self, period_value: Optional[str]
    ) -> tuple[dict[str, Any], int]:
        try:
            period = create_period_request(period_value).period
        except (ValueError, TypeError):
            return {"error": "period must be day, week or month"}, 400

        now = datetime.now()
        period_lengths = {
            "day": timedelta(days=1),
            "week": timedelta(days=7),
            "month": timedelta(days=30),
        }
        start = now - period_lengths[period.value]

        try:
            user_data = json.loads(
                (self.data_dir / "user.json").read_text(encoding="utf-8")
            )
            user = create_user_records(user_data)[0]
        except (OSError, ValueError, TypeError, KeyError, IndexError):
            return {"error": "user is not saved"}, 400

        if user.gender not in ("male", "female"):
            return {"error": "saved user gender is not supported"}, 400

        try:
            log_data = json.loads(
                (self.data_dir / "logs.json").read_text(encoding="utf-8")
            )
            logs = create_log_records(log_data)
        except (OSError, ValueError, TypeError):
            logs = []

        try:
            activities = json.loads(
                (self.data_dir / "activities.json").read_text(encoding="utf-8")
            )
        except (OSError, ValueError, TypeError):
            activities = []

        rates = {
            row["name"]: row[CAL_PER_HOUR]
            for row in activities
            if isinstance(row, dict)
            and "name" in row
            and CAL_PER_HOUR in row
        }

        total = 0
        for log in logs:
            logged_at = datetime.strptime(
                log.logged_at, "%Y-%m-%dT%H:%M:%S"
            )
            if start <= logged_at <= now and log.type in rates:
                total += burned_calories(rates[log.type], log.minutes)

        if period.value == "day":
            weekly_calories = total * 7
        elif period.value == "week":
            weekly_calories = total
        else:
            weekly_calories = int(round(total * 7 / 30))

        gender = Gender(user.gender)
        level = ActivityLevel.NOT_ACTIVE
        for candidate in ActivityLevel:
            minimum = LIFESTYLE_ACTIVITY[candidate][gender][MIN_CAL_PER_WEEK]
            if weekly_calories >= minimum:
                level = candidate

        try:
            macros = self.adapter.get_targets(user, level)
        except MacrosApiError:
            return {"error": "could not load daily targets"}, 502

        return {
            "period": period.value,
            "calories_burned": total,
            "weekly_calories": weekly_calories,
            "activity_level": level.value,
            "activity": self.adapter.activity_name(level),
            "daily_targets": macros.get("daily_targets"),
            "bmr": macros.get("bmr"),
            "tdee": macros.get("tdee"),
        }, 200
