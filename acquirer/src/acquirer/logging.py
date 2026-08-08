from __future__ import annotations

import functools
import inspect
import logging
from typing import Any, Callable, TypeVar, cast

logger = logging.getLogger("acquirer.boundary")
F = TypeVar("F", bound=Callable[..., Any])


class BoundaryLoggingAspect:
    """Cross-cutting logging decorator used at system boundaries.

    This keeps core business logic free from logging side effects while still
    emitting trace information when boundary methods are invoked.
    """

    def __init__(self, func: F):
        self.func = func
        functools.update_wrapper(self, func)

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        instance = args[0] if args else None
        method_name = getattr(self.func, "__name__", repr(self.func))
        owner_name = type(instance).__name__ if instance is not None else self.func.__qualname__
        logger.info("Entering %s.%s", owner_name, method_name)
        try:
            result = self.func(*args, **kwargs)
            logger.info("Exiting %s.%s", owner_name, method_name)
            return result
        except Exception:
            logger.exception("Exception in %s.%s", owner_name, method_name)
            raise

    def __get__(self, instance: Any, owner: Any) -> Any:
        if instance is None:
            return self
        return functools.partial(self.__call__, instance)
