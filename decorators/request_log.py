"""Decorator for recording request statistics around Flask view functions."""

from functools import wraps
from time import perf_counter

from flask import request

from singleton.requests import Requests


def request_log(view):
    """Measure each request and update the shared Requests singleton."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        started = perf_counter()
        request_stats = Requests.get_instance()
        request_stats.count += 1
        request_stats.last_path = request.path

        try:
            return view(*args, **kwargs)
        finally:
            request_stats.last_seconds = perf_counter() - started
            print(
                "request",
                request_stats.count,
                request.path,
                request_stats.last_seconds,
            )

    return wrapper
