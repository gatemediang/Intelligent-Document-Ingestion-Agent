import time
from collections import deque
from threading import Lock

class RateLimiter:
    """Token bucket limiter — max 10 Claude API calls per 60 seconds."""
    def __init__(self, max_calls=10, period=60):
        self.max_calls = max_calls
        self.period = period
        self.calls = deque()
        self.lock = Lock()

    def acquire(self):
        with self.lock:
            now = time.time()
            while self.calls and now - self.calls[0] > self.period:
                self.calls.popleft()
            if len(self.calls) >= self.max_calls:
                wait = self.period - (now - self.calls[0])
                print(f"  Rate limit: waiting {wait:.1f}s...")
                time.sleep(wait)
            self.calls.append(time.time())

claude_limiter = RateLimiter(max_calls=10, period=60)
