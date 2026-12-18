"""Singleton holding shared request statistics for the Flask application."""

from threading import Lock


class Requests:
    """Provide one shared, lazily-created request statistics object."""

    _instance = None
    _lock = Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self.count = 0
            self.last_path = None
            self.last_seconds = None
            self._initialized = True

    @classmethod
    def get_instance(cls):
        """Return the single shared Requests instance."""
        return cls()
