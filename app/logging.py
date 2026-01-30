from __future__ import annotations

import functools
import inspect
import logging
import time
from typing import Any, Callable, TypeVar

import structlog

T = TypeVar("T")

def setup_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(message)s",
    )
    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso", utc=False),
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.getLogger().level),
        cache_logger_on_first_use=True,
    )

def _safe_repr(v: Any, max_len: int = 500) -> str:
    s = repr(v)
    return s if len(s) <= max_len else s[:max_len] + "...(truncated)"

def get_log(action: str | None = None) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """
    Decorator that logs:
      - action_start
      - action_success (duration_ms)
      - action_fail (duration_ms + exception)
    Works for sync and async functions.
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        is_async = inspect.iscoroutinefunction(func)
        name = action or func.__name__

        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any):
            logger = structlog.get_logger().bind(action=name, fn=func.__qualname__)
            t0 = time.perf_counter()
            try:
                logger.info("action_start", args=_safe_repr(args[1:]), kwargs=_safe_repr(kwargs))
                res = await func(*args, **kwargs)
                dt = int((time.perf_counter() - t0) * 1000)
                logger.info("action_success", duration_ms=dt)
                return res
            except Exception as e:
                dt = int((time.perf_counter() - t0) * 1000)
                logger.error("action_fail", duration_ms=dt, error=str(e), exc_info=True)
                raise

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any):
            logger = structlog.get_logger().bind(action=name, fn=func.__qualname__)
            t0 = time.perf_counter()
            try:
                logger.info("action_start", args=_safe_repr(args[1:]), kwargs=_safe_repr(kwargs))
                res = func(*args, **kwargs)
                dt = int((time.perf_counter() - t0) * 1000)
                logger.info("action_success", duration_ms=dt)
                return res
            except Exception as e:
                dt = int((time.perf_counter() - t0) * 1000)
                logger.error("action_fail", duration_ms=dt, error=str(e), exc_info=True)
                raise

        return async_wrapper if is_async else sync_wrapper

    return decorator