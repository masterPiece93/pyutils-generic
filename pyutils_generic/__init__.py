"""pyutils_generic: practical, dependency-free utilities for Python services."""
from __future__ import annotations

import builtins
import warnings
from functools import wraps
from importlib.metadata import PackageNotFoundError, version
from typing import Any, Callable

try:
    __version__ = version("pyutils_generic")
except PackageNotFoundError:  # running from a source checkout that is not installed
    __version__ = "0.0.0+unknown"

__author__ = "Ankit Kumar"

__all__ = ["__version__", "elf"]


def elf(func: Callable[..., Any]) -> Callable[..., Callable[..., Any]]:
    """Deferred call: ``elf(func)(*args, **kwargs)`` returns a callable that runs
    ``func(*args, **kwargs)`` when invoked (any arguments passed to it are ignored).

    .. deprecated:: 0.2.1
        Use :func:`functools.partial` instead. ``elf`` will be removed in 0.5.0.
    """
    warnings.warn(
        "pyutils_generic.elf is deprecated and will be removed in 0.5.0; "
        "use functools.partial(func, *args, **kwargs) instead.",
        DeprecationWarning,
        stacklevel=2,
    )

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Callable[..., Any]:
        def _exec(*_options_args: Any, **_options_kwargs: Any) -> Any:
            return func(*args, **kwargs)

        return _exec

    return wrapper


def __getattr__(name: str) -> Any:
    if name == "__all_builtin_types__":
        warnings.warn(
            "pyutils_generic.__all_builtin_types__ is deprecated and will be removed in 0.5.0; "
            "use pyutils_generic.typecheck.BUILTIN_TYPES instead.",
            DeprecationWarning,
            stacklevel=2,
        )
        return [t for t in vars(builtins).values() if isinstance(t, type)]
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
