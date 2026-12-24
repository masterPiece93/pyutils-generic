from __future__ import annotations

import dataclasses
import gc
import os
import random
import statistics
import time
from typing import Any, Callable, List, Optional, Union, get_args, get_origin, get_type_hints

from pyutils_generic.typecheck import MissingFieldError, TypeCheck, registry, strict


def legacy_strict(func):
    try:
        annotations = get_type_hints(func)
    except Exception:
        annotations = func.__annotations__
    code = func.__code__
    fn_arg_names = code.co_varnames
    fn_arg_count = code.co_argcount

    def wrapper(*args, **kwargs):
        for index, param_name in enumerate(fn_arg_names[:fn_arg_count]):
            try:
                _type = annotations[param_name]
                value = args[index] if index < len(args) else kwargs[index]
            except KeyError:
                continue
            if type(value) is not _type:
                raise TypeError(param_name)
        return func(*args, **kwargs)

    return wrapper


@dataclasses.dataclass(frozen=True)
class LegacyUser:
    name: str
    age: int
    email: Optional[str] = None

    def __post_init__(self):
        hints = get_type_hints(type(self))
        for k, t in hints.items():
            v = self.__dict__[k]
            origin = get_origin(t)
            if origin is Union:
                args = get_args(t)
                if not any(
                    (v is None and arg is type(None))
                    or (arg is not type(None) and isinstance(v, arg))
                    for arg in args
                ):
                    raise TypeError(k)
            elif not isinstance(v, t):
                raise TypeError(k)
        for attr, fn in self.__class__.__dict__.items():
            if attr.endswith("_validator") and callable(fn):
                field = attr.rstrip("_validator")
                if field in self.__dict__ and not fn(self.__dict__[field]):
                    raise ValueError(field)

    name_validator = staticmethod(lambda v: v.islower())


@dataclasses.dataclass(frozen=True)
class FastUser(TypeCheck):
    name: str
    age: int
    tags: List[str] = dataclasses.field(default_factory=list)
    email: Union[str, None] = None

    name_validator = staticmethod(lambda v: v.islower())
    age_validator = staticmethod(lambda v: v >= 0)


@strict
def fast_add(a: int, b: int) -> int:
    return a + b


@legacy_strict
def legacy_add(a: int, b: int) -> int:
    return a + b


def try_pin_single_core() -> str:
    if hasattr(os, "sched_setaffinity") and hasattr(os, "sched_getaffinity"):
        try:
            allowed = sorted(os.sched_getaffinity(0))
            if allowed:
                target = allowed[0]
                os.sched_setaffinity(0, {target})
                return f"pinned:cpu{target}"
        except OSError:
            pass
    return "unpinned"


def bench_interleaved(
    cases: dict[str, Callable[[], Any]],
    *,
    batch_size: int = 10_000,
    rounds: int = 20,
    warmup_batches: int = 2,
    seed: int = 42,
) -> dict[str, list[float]]:
    rng = random.Random(seed)
    names = list(cases.keys())
    samples: dict[str, list[float]] = {name: [] for name in names}

    # Warmup outside measurement
    for name in names:
        fn = cases[name]
        for _ in range(warmup_batches):
            for _ in range(batch_size):
                fn()

    for _ in range(rounds):
        order = names[:]
        rng.shuffle(order)
        for name in order:
            fn = cases[name]
            gc.collect()
            was_enabled = gc.isenabled()
            gc.disable()
            try:
                t0 = time.perf_counter()
                for _ in range(batch_size):
                    fn()
                dt = time.perf_counter() - t0
            finally:
                if was_enabled:
                    gc.enable()
            samples[name].append(dt)

    return samples


def print_report(title: str, samples: dict[str, list[float]], batch_size: int, baseline_key: str) -> None:
    print(f"\n--- {title} (batch={batch_size:,}, rounds={len(next(iter(samples.values())))}) ---")
    medians = {k: statistics.median(v) for k, v in samples.items()}
    base_med = medians[baseline_key]

    for name, vals in samples.items():
        best = min(vals)
        med = statistics.median(vals)
        iqr = statistics.quantiles(vals, n=4)[2] - statistics.quantiles(vals, n=4)[0] if len(vals) >= 4 else 0.0
        ops_med = batch_size / med if med else float("inf")
        ratio = base_med / med if med else float("inf")
        print(
            f"{name:<28} "
            f"min={best*1e3:>7.2f}ms  "
            f"med={med*1e3:>7.2f}ms  "
            f"iqr={iqr*1e3:>6.2f}ms  "
            f"{ops_med:>10,.0f} ops/s  "
            f"vs_base={ratio:>5.2f}x"
        )


def verify_behaviors() -> None:
    try:
        FastUser(name="alice")  # type: ignore[call-arg]
        raise AssertionError("Expected MissingFieldError")
    except MissingFieldError as exc:
        assert exc.missing_fields == ["age"]

    try:
        fast_add(a=1, b="2")  # type: ignore[arg-type]
        raise AssertionError("Expected ArgumentTypeError")
    except TypeError:
        pass

    registry[List[str]] = lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v)
    u = FastUser(name="alice", age=30, tags=["dev"], email=None)
    assert u.tags == ["dev"]


def main() -> None:
    verify_behaviors()
    pin_status = try_pin_single_core()
    load1, load5, load15 = os.getloadavg() if hasattr(os, "getloadavg") else (-1.0, -1.0, -1.0)
    print(f"Environment: {pin_status}, loadavg=({load1:.2f}, {load5:.2f}, {load15:.2f})")

    schema_samples = bench_interleaved(
        {
            "LegacyUser (positional)": lambda: LegacyUser("alice", 30, "a@b.com"),
            "FastUser (positional)": lambda: FastUser("alice", 30, ["a"], "a@b.com"),
            "FastUser (kwargs)": lambda: FastUser(name="alice", age=30, tags=["a"], email=None),
        },
        batch_size=10_000,
        rounds=20,
    )
    print_report("Schema Instantiation & Validation", schema_samples, 10_000, "LegacyUser (positional)")

    strict_samples = bench_interleaved(
        {
            "legacy_add (positional)": lambda: legacy_add(1, 2),
            "fast_add (positional)": lambda: fast_add(1, 2),
            "fast_add (kwargs)": lambda: fast_add(a=1, b=2),
        },
        batch_size=20_000,
        rounds=20,
    )
    print_report("strict Decorator", strict_samples, 20_000, "legacy_add (positional)")


if __name__ == "__main__":
    main()