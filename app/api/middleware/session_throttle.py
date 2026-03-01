from __future__ import annotations

import json
import time

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

class SessionThrottleMiddleware(BaseHTTPMiddleware):
    """Tracks study session duration and returns 429 when the
    configured max session time is exceeded (anti-doomscroll).

    The cache is resolved lazily from the DI container so this
    middleware can be registered before the container is initialised.
    """

    def __init__(self, app, max_session_minutes: int = 25) -> None:
        super().__init__(app)
        self._max_seconds = max_session_minutes * 60

    def _get_cache(self):
        from app.container import get_container
        return get_container().cache

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        auth = request.headers.get("authorization", "")
        if not auth.startswith("Bearer "):
            return await call_next(request)

        try:
            cache = self._get_cache()
        except RuntimeError:
            return await call_next(request)

        token = auth.split(" ", 1)[1]
        session_key = f"session:{hash(token)}"

        session_raw = await cache.get(session_key)
        now = time.time()

        if session_raw:
            session = json.loads(session_raw)
            elapsed = now - session["start_time"]

            if elapsed > self._max_seconds:
                return Response(
                    content=json.dumps({
                        "detail": f"You've been studying for {int(elapsed // 60)} minutes. Take a break!",
                        "code": "SESSION_THROTTLED",
                        "action": "break",
                    }),
                    status_code=429,
                    media_type="application/json",
                )

            session["activity_count"] += 1
            session["last_action"] = now
        else:
            session = {
                "start_time": now,
                "activity_count": 1,
                "last_action": now,
            }

        await cache.set(session_key, json.dumps(session), ttl_seconds=3600)
        return await call_next(request)
