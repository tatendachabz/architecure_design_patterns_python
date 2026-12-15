
class RequestStats(dict):
    """Singleton storing application request statistics."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not hasattr(self, "_initialized"):
            super().__init__(
                count=0,
                last_path=None,
                last_seconds=None
            )
            self._initialized = True


# Shared Singleton instance
REQUESTS = RequestStats()
