"""Monotonic elapsed-time measurement helper."""
from time import perf_counter


class Timer:
    def __enter__(self):
        self.started_at = perf_counter()
        return self

    def __exit__(self, *_exc):
        self.elapsed_seconds = perf_counter() - self.started_at
