import logging
import time
from collections.abc import Callable

from fastapi import Request, Response


def configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


async def timing_middleware(request: Request, call_next: Callable[[Request], Response]) -> Response:
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000
    logging.getLogger("app.http").info(
        "request_completed method=%s path=%s status=%s duration_ms=%.2f vk_requests=%s cache=%s",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
        response.headers.get("X-VK-Requests", "n/a"),
        response.headers.get("X-Cache", "n/a"),
    )
    return response
