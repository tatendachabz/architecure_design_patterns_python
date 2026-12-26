from dataclasses import asdict, dataclass
from typing import Any, Optional

from models.enums import Period


@dataclass
class LogRequest:
    type: str
    minutes: float


@dataclass
class ActivityRequest:
    name: str
    calories_per_60_min: float


@dataclass
class PeriodRequest:
    period: Period


@dataclass
class UserRequest:
    age: float
    gender: str
    weight_kg: float
    height_cm: float
    goal: str


@dataclass
class LogResponse:
    type: str
    minutes: float
    calories: int
    logged_at: str
    weekly_calories: int
    weekly_goal: int
    goal_reached: bool


@dataclass
class ActivityResponse:
    name: str
    calories_per_60_min: float


@dataclass
class CaloriesLog:
    type: str
    minutes: float
    logged_at: str
    calories: int


@dataclass
class CaloriesResponse:
    period: Period
    window_from: str
    to: str
    total_calories: int
    count: int
    logs: list[CaloriesLog]

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["period"] = self.period.value
        result["from"] = result.pop("window_from")
        return result


@dataclass
class UserProfileResponse:
    age: float
    gender: str
    weight_kg: float
    height_cm: float
    goal: str


@dataclass
class TargetsResponse:
    period: Period
    calories_burned: int
    weekly_calories: int
    activity_level: str
    activity: str
    daily_targets: Any
    bmr: Any
    tdee: Any


@dataclass
class RequestStatsResponse:
    count: int
    last_path: Optional[str]
    last_seconds: Optional[float]


@dataclass
class ErrorResponse:
    error: str


@dataclass
class ActivityRecord:
    name: str
    calories_per_60_min: float


@dataclass
class LogRow:
    type: str
    minutes: float
    logged_at: str


@dataclass
class ActivityLogged:
    event: str
    type: str
    minutes: float
    calories: int
    at: str


@dataclass
class WeeklyGoalReached:
    event: str
    calories: int
    goal: int
    at: str


@dataclass
class UserRecord:
    age: float
    gender: str
    weight_kg: float
    height_cm: float
    goal: str


@dataclass
class MacrosQuery:
    age: float
    gender: str
    weight_kg: float
    height_cm: float
    activity: str
    goal: str


@dataclass
class PeriodWindow:
    period: Period
    start: Any
    end: Any
