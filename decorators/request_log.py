
from datetime import datetime
from functools import wraps

from flask import request
from singleton.requests import Requests


def request_log(view):
    """Decorator that records statistics for each Flask request."""

    @wraps(view)
    def wrapper(*args, **kwargs):
        stats = Requests.get_instance()
        started = datetime.now()

        stats.count += 1
        stats.last_path = request.path

        try:
            return view(*args, **kwargs)
        finally:
            stats.last_seconds = (
                datetime.now() - started
            ).total_seconds()

            print(
                "request",
                stats.count,
                request.path,
                stats.last_seconds
            )

    return wrapper

