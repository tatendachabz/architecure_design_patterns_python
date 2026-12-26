"""Adapter for the external calorie and macronutrient calculation service."""

import json
import urllib.parse
import urllib.request
from dataclasses import asdict
from typing import Any

from factories.records import create_macros_query
from models.const import ACTIVITY_FOR_API
from models.data import UserRecord
from models.enums import ActivityLevel


class MacrosApiError(RuntimeError):
    """Raised when the external macros service cannot provide valid targets."""


class MacrosAdapter:
    """Translate application profile/lifestyle data to the remote API contract."""

    endpoint = "https://calorieapiadmin.com/api/v1/public/calc/macros"
    user_agent = "calorie-lab/1.0"

    @staticmethod
    def activity_name(lifestyle: ActivityLevel) -> str:
        return ACTIVITY_FOR_API[lifestyle]

    def get_targets(
        self, user: UserRecord, lifestyle: ActivityLevel
    ) -> dict[str, Any]:
        query_model = create_macros_query(user, self.activity_name(lifestyle))
        query = urllib.parse.urlencode(asdict(query_model))
        url = f"{self.endpoint}?{query}"
        outgoing = urllib.request.Request(
            url, headers={"User-Agent": self.user_agent}
        )

        try:
            with urllib.request.urlopen(outgoing, timeout=10) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except Exception as exc:
            raise MacrosApiError("could not load daily targets") from exc

        required = {"bmr", "tdee", "daily_targets"}
        if not isinstance(payload, dict) or not required.issubset(payload):
            raise MacrosApiError("macros service returned an invalid response")
        return payload
