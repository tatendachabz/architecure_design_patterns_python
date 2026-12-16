"""Factory methods for request, response, and persisted-record models."""
from dataclasses import asdict
from typing import Any, Union

from models.data import (
    ActivityLogged, ActivityRecord, ActivityRequest, ActivityResponse,
    CaloriesLog, ErrorResponse, LogRequest, LogResponse, LogRow, MacrosQuery,
    PeriodRequest, RequestStatsResponse, TargetsResponse, UserProfileResponse,
    UserRecord, UserRequest, WeeklyGoalReached,
)
from models.enums import Period


def burned_calories(calories_per_60_min: float, minutes: float) -> int:
    return int(round(calories_per_60_min * float(minutes) / 60))


def create_log_request(body: dict[str, Any]) -> LogRequest:
    return LogRequest(type=body["type"], minutes=body["minutes"])


def create_activity_request(body: dict[str, Any]) -> ActivityRequest:
    return ActivityRequest(name=body["name"], calories_per_60_min=body["calories_per_60_min"])


def create_period_request(value: str) -> PeriodRequest:
    return PeriodRequest(period=Period(value))


def create_user_request(values: dict[str, Any]) -> UserRequest:
    return UserRequest(**values)


def create_log_row(activity_type: str, minutes: float, logged_at: str) -> LogRow:
    return LogRow(type=activity_type, minutes=minutes, logged_at=logged_at)


def create_log_records(rows: list[dict[str, Any]]) -> list[LogRow]:
    return [LogRow(**row) for row in rows]


def create_activity_record(name: str, calories_per_60_min: float) -> ActivityRecord:
    return ActivityRecord(name=name, calories_per_60_min=calories_per_60_min)


def create_activity_records(rows: list[dict[str, Any]]) -> list[ActivityRecord]:
    return [ActivityRecord(**row) for row in rows]


def create_notice_records(rows: list[dict[str, Any]]) -> list[Union[ActivityLogged, WeeklyGoalReached]]:
    records = []
    for row in rows:
        if row.get("event") == "weekly_goal_reached":
            records.append(WeeklyGoalReached(**row))
        else:
            records.append(ActivityLogged(**row))
    return records


def create_user_records(row: dict[str, Any]) -> list[UserRecord]:
    return [UserRecord(**row)]


def create_activity_logged(activity_type: str, minutes: float, calories: int, at: str) -> ActivityLogged:
    return ActivityLogged("activity_logged", activity_type, minutes, calories, at)


def create_weekly_goal_reached(calories: int, at: str) -> WeeklyGoalReached:
    return WeeklyGoalReached("weekly_goal_reached", calories, 500, at)


def create_log_response(row: LogRow, calories: int, weekly_calories: int) -> LogResponse:
    return LogResponse(row.type, row.minutes, calories, row.logged_at, weekly_calories, 500, weekly_calories >= 500)


def create_activity_response(row: ActivityRecord) -> ActivityResponse:
    return ActivityResponse(row.name, row.calories_per_60_min)


def create_calories_log(row: LogRow, calories: int) -> CaloriesLog:
    return CaloriesLog(row.type, row.minutes, row.logged_at, calories)


def create_user_profile_response(user: UserRequest) -> UserProfileResponse:
    return UserProfileResponse(user.age, user.gender, user.weight_kg, user.height_cm, user.goal)


def create_targets_response(period: Period, calories_burned: int, weekly_calories: int, activity_level: str, activity: str, payload: dict[str, Any]) -> TargetsResponse:
    return TargetsResponse(period, calories_burned, weekly_calories, activity_level, activity, payload.get("daily_targets"), payload.get("bmr"), payload.get("tdee"))


def create_request_stats_response(stats: Any) -> RequestStatsResponse:
    return RequestStatsResponse(stats.count, stats.last_path, stats.last_seconds)


def create_error(message: str) -> ErrorResponse:
    return ErrorResponse(message)


def create_macros_query(user: UserRecord, activity: str) -> MacrosQuery:
    return MacrosQuery(user.age, user.gender, user.weight_kg, user.height_cm, activity, user.goal)


def records_to_dict(records: list[Any]) -> list[dict[str, Any]]:
    return [asdict(record) for record in records]
