from collections import OrderedDict
from threading import Lock
from time import monotonic

from fastapi import Request
from starlette.responses import JSONResponse


class RateLimiter:
    def __init__(self, max_clients=4096):
        self.entries = OrderedDict()
        self.lock = Lock()
        self.max_clients = max_clients

    def allow(self, key, limit):
        now = monotonic()
        with self.lock:
            start, count = self.entries.get(key, (now, 0))
            if now - start >= 60:
                start, count = now, 0
            if key not in self.entries and len(self.entries) >= self.max_clients:
                oldest = next(iter(self.entries))
                if now - self.entries[oldest][0] < 60:
                    return False
                self.entries.popitem(last=False)
            if count >= limit:
                return False
            self.entries[key] = (start, count + 1)
            return True

    async def middleware(self, request: Request, call_next):
        limits = {"/auth/login": 10, "/webhooks/alerts": 120}
        limit = limits.get(request.url.path)
        if request.method == "POST" and limit is not None:
            host = request.client.host if request.client else "unknown"
            if not self.allow((host, request.url.path), limit):
                return JSONResponse({"detail": "Too many requests"}, status_code=429,
                                    headers={"Retry-After": "60"})
        return await call_next(request)
