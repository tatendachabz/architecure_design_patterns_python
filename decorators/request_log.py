"""Decorator for recording request statistics around Flask view functions."""

from functools import wraps
from time import perf_counter

from flask import request

from data.dict.dict import REQUESTS


def request_log(view):
    """Measure each request and update the shared request statistics."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        started = perf_counter()
        REQUESTS["count"] += 1
        REQUESTS["last_path"] = request.path

        try:
            return view(*args, **kwargs)
        finally:
            REQUESTS["last_seconds"] = perf_counter() - started
            print(
                "request",
                REQUESTS["count"],
                request.path,
                REQUESTS["last_seconds"],
            )

    return wrapper
