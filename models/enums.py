from enum import Enum


class ActivityLevel(str, Enum):
    NOT_ACTIVE = "not active"
    LITTLE_ACTIVITY = "little activity"
    MODERATE = "moderate"
    ACTIVE = "active"
    VERY_ACTIVE = "very active"


class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"


class Period(str, Enum):
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
