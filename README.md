# pyutils_generic

![Dynamic TOML Badge](https://img.shields.io/badge/dynamic/toml?url=https%3A%2F%2Fraw.githubusercontent.com%2FmasterPiece93%2Fpyutils-generic%2Frefs%2Fheads%2Fmain%2Fpyproject.toml&query=%24.project.version&logoColor=%23000000&label=latest%20version&labelColor=black)

[![PyPI - Version](https://img.shields.io/pypi/v/pyutils-generic)](https://pypi.org/project/pyutils-generic) ![PyPI - Python Version](https://img.shields.io/pypi/pyversions/pyutils-generic) ![PyPI - Status](https://img.shields.io/pypi/status/pyutils-generic) ![PyPI - License](https://img.shields.io/pypi/l/pyutils-generic)

[![tests](https://github.com/masterPiece93/pyutils-generic/actions/workflows/tests.yml/badge.svg)](https://github.com/masterPiece93/pyutils-generic/actions/workflows/tests.yml) [![coverage](https://raw.githubusercontent.com/masterPiece93/pyutils-generic/badges/coverage.svg)](https://github.com/masterPiece93/pyutils-generic/actions/workflows/tests.yml) [![Pylint](https://github.com/masterPiece93/pyutils-generic/actions/workflows/pylint.yml/badge.svg)](https://github.com/masterPiece93/pyutils-generic/actions/workflows/pylint.yml) [![Upload Python Package](https://github.com/masterPiece93/pyutils-generic/actions/workflows/release.yml/badge.svg)](https://github.com/masterPiece93/pyutils-generic/actions/workflows/release.yml) ![PyPI - Types](https://img.shields.io/pypi/types/pyutils-generic?color=pink)

<details>
  <summary><b>Installation</b></summary>

### From PyPI (Recommended)

```bash
pip install pyutils-generic
```

### Direct from Git (Private / Development)

> **Note:** Your badges link to `masterPiece93/pyutils-generic` (hyphen), while the URLs below use `pyutils_generic.git` (underscore). Confirm which repo slug is canonical before publishing. If the repository is private, authenticate with a Personal Access Token (PAT) or SSH key.

#### 1. Editable install (`-e`)

Use this when actively developing alongside the package:

```bash
pip install -e "git+https://github.com/masterPiece93/pyutils_generic.git#egg=pyutils_generic"
```

Or in `requirements.txt`:

```txt
-e git+https://github.com/masterPiece93/pyutils_generic.git#egg=pyutils_generic
```

`pip freeze` will record the pinned commit (for example):

```text
-e git+https://github.com/masterPiece93/pyutils_generic.git@<commit-sha>#egg=pyutils_generic
```

#### 2. Direct URL (latest branch)

```bash
pip install "git+https://github.com/masterPiece93/pyutils_generic.git"
```

Or in `requirements.txt`:

```txt
git+https://github.com/masterPiece93/pyutils_generic.git
```

#### 3. Direct URL pinned to a tag

```bash
pip install "git+https://github.com/masterPiece93/pyutils_generic.git@v0.2.0"
```

Or in `requirements.txt`:

```txt
git+https://github.com/masterPiece93/pyutils_generic.git@v0.2.0
```

### Docker (Private Repo via BuildKit Secret)

```dockerfile
FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

RUN --mount=type=secret,id=api_key,target=/run/secrets/api_key_file \
    API_KEY="$(cat /run/secrets/api_key_file)" && \
    pip install --no-cache-dir "git+https://masterPiece93:${API_KEY}@github.com/masterPiece93/pyutils_generic.git@v0.2.0"
```

Build with:

```bash
DOCKER_BUILDKIT=1 docker build --secret id=api_key,src=./PAT.txt -t datti:latest .
```

</details>

---

## What's New in 0.2.0

- **`pyutils_generic.immutables`**: Added `make_enforcer_meta` (parameterized metaclass factory), `@enforce_class` decorator (constructing a guarded class with `GuardedMeta` and re-binding descriptor `__set_name__` rather than mutating `cls.__class__`), and `ReadOnlyClassAttr` data descriptor for self-documenting, non-shadowable read-only class attributes with auto-detection.
- **`pyutils_generic.typecheck`**: Added PEP 604 `X | Y` union support, generic container fallbacks (`list[T]`, `set[T]`, `tuple[...]`, `dict[K, V]`), `(bool, reason)` validator returns with 4-arg/3-arg `validator_exception` forwarding, `MissingFieldError`, fixed `TypeError`-subclass exception instantiation, Python 3.10+ `GenericAlias` `issubclass` guards, precomputed `@strict` dispatch, stricter `bool` vs `int` enforcement, expanded `test_typecheck.py`, and interleaved GC-isolated `benchmark_typecheck.py`.
- **`pyutils_generic.schema`**: Fixed `ValidatorMeta.__new__` inheritance checks and precompiled `VALIDATION_SPECIFICATION` / `FORMATTERS` into `_COMPILED_SPEC` to reduce overhead on large, nested payloads.

## Library Usage 

### elf

This is a function when applied on any conventional python function, returns a formulated callable function-object, which when called, executes that conventional function on specified inputs.

Usage :

```python
from pyutils_generic import elf

at_index = lambda l, i: l[i]


def raises(func, exception_cls=None):
    try:
        func()
    except Exception as e:
        if not exception_cls or (exception_cls and isinstance(e, exception_cls)):
            return True
    return False


at_index_delayed: elf = elf(at_index)([1, 2], 9)
assert raises(at_index_delayed, IndexError)
assert raises(at_index_delayed)
```

Idea :

```python
def sum(a: int, b: int):
    return "{0} + {1} = {2}".format(a, b, a + b)


inputs = (
    (1, 2),
    (7, 9),
    (22, 33),
    (10, 100),
)
f_code = elf(sum)

f_code_register: dict = {}

for i, args in enumerate(inputs):
    f_code_register[i] = f_code(*args)

print(f_code_register)

print("\n`sum` on input 2:\n\t", f_code_register[2]())
```

## pyutils_generic.immutables

### ReadOnlyDictWrapper

This is a dict wrapper, used when you want to convert an already existing dict to a FINAL dict.

Key Points :

- can only add key-value pairs on declaration
- can't delete key-value pairs
- can't modify key-value pairs
- can make a copy of the dict object

Drawbacks :

- allows the value of keys to be mutables (list, dict, etc.)

Usage :

```python
from pyutils_generic.immutables import ReadOnlyDictWrapper

d = ReadOnlyDictWrapper({"a": 2, "b": [1, 2]})
```

### imdict

This is an alternative to `dict`.

Key Points :

- can only add key-value pairs on declaration
- can't delete key-value pairs
- can't modify key-value pairs
- can make a copy of the dict object

Drawbacks :

- allows the value of keys to be mutables (list, dict, etc.)

Usage :

```python
from pyutils_generic.immutables import imdict

d = imdict(a=2, b=[1, 2])
```

### ReadOnlyMeta

Metaclass for read-only class attributes. Note that `ReadOnlyMeta` must inherit from `type` (not `object`), and for dynamic configurations or descriptor auto-detection you can use `make_enforcer_meta` instead.

### make_enforcer_meta & @enforce_class (New in 0.2.0)

Parameterized metaclass factory (`make_enforcer_meta`) and decorator (`@enforce_class`) for enforcing required instance methods (`required_instance_methods`, with `allow_inherited_methods` and `use_abc`), locking class attributes (`read_only_vars`), and blocking deletion (`block_delete`).

- **`make_enforcer_meta`**: Builds a configured `type` or `abc.ABCMeta` subclass with a `_locked_attrs` snapshot and `_is_locked(...)` checks that auto-detect `ReadOnlyClassAttr` descriptors.
- **`@enforce_class`**: Validates required instance methods and builds a new guarded class via `GuardedMeta(cls.__name__, cls.__bases__, namespace)` (avoiding `TypeError` from `cls.__class__ = ...` reassignment) while re-running `__set_name__` on descriptors.

```python
from pyutils_generic.immutables import ReadOnlyClassAttr, enforce_class, make_enforcer_meta

WorkerMeta = make_enforcer_meta(
    name="WorkerMeta",
    required_instance_methods=("run",),
    read_only_vars=(),  # Plain attrs stay mutable; ReadOnlyClassAttr attrs are auto-detected
    allow_inherited_methods=True,
    block_delete=True,
)


class SyncWorker(metaclass=WorkerMeta):
    MAX_RETRIES = ReadOnlyClassAttr(3)
    retry_delay = 1.0

    def run(self, job_id: str) -> str:
        return f"{job_id}:{self.MAX_RETRIES}:{self.retry_delay}"


@enforce_class(required_instance_methods=("validate",))
class PaymentValidator:
    MAX_AMOUNT = ReadOnlyClassAttr(10_000)
    SUPPORTED_CURRENCIES = ReadOnlyClassAttr(("USD", "EUR", "INR"))

    def validate(self, amount: int, currency: str) -> bool:
        return currency in self.SUPPORTED_CURRENCIES and 0 < amount <= self.MAX_AMOUNT
```

### ReadOnlyClassAttr (New in 0.2.0)

Data descriptor (`__get__`, `__set__`, `__delete__`, `__set_name__`) for read-only class attributes. On its own, `PaymentValidator.MAX_AMOUNT = 1` can still overwrite the class dictionary entry because class-level assignment hits the metaclass's `__setattr__`; pairing it with `make_enforcer_meta` or `@enforce_class` blocks both class-level and instance-level writes/deletions.

- **When it is worth using**: You want to prevent instance-level shadowing (`obj.ATTR = ...`) with an explicit `AttributeError` and keep read-only intent visible inline on each attribute.
- **When it is not worth using**: Plain constants guarded by `read_only_vars` on `make_enforcer_meta` or `@enforce_class` (plus `Final` typing) are already sufficient.
- **Rule of thumb**: Default to `make_enforcer_meta` or `@enforce_class` with `read_only_vars=(...)` for simple constants; add `ReadOnlyClassAttr` when instance-write blocking and inline opt-in matter.

## pyutils_generic.colored

### cprint

This is an alternative to python-native print function, for printing coloured outputs on console/stdout.

Drawbacks :

- only allows some limited (yet standard) colors.
- converts entire output in one color.
- does not allow bold with colors.
- limited extra options.

Usage :

- [Refer : examples](./examples/printing_coloured.py)

```python
from pyutils_generic.printing import cprint

cprint("This is a blue message.").style(Palette.BLUE)
cprint("Hello, World!").style(B=True)
cprint("This is a heading \n\n").style(B=True, U=True)
```

- [Refer : docs :: colored](./docs/colored.md)

## pyutils_generic.typecheck

### @strict

Argument checking decorator with precomputed positional/keyword parameter maps, type hints, and return-type validation in `0.2.0` to avoid per-call `inspect.Signature.bind` overhead. Also fixes keyword-argument validation, unexpected keyword rejection, and positional argument count checks.

Usage :

```python
from pyutils_generic.typecheck import strict


@strict
def sum(a: int, b: int) -> int:
    return a + b


print(sum(1, 3.8))  # raises type error
```

### TypeCheck

Base class for defining schema dataclasses with precomputed/inherited schema metadata (`_finalize_typecheck_schema`), PEP 604 `X | Y` union support, generic container fallbacks (`list[T]`, `set[T]`, `tuple[T, ...]`, fixed-length `tuple[T1, T2, ...]`, `dict[K, V]` after `registry` lookups), Python 3.10+ `GenericAlias` `issubclass` guards, stricter `bool` vs `int` rejection (including in unions), `(bool, reason)` validator returns, and `MissingFieldError` (with `missing_fields`) for omitted required fields.

Note: Only callable `*_validator` attributes are registered; non-callable attributes (such as lists or tuples) are ignored.

Usage :

```python
import dataclasses
from pyutils_generic.printing import cprint
from pyutils_generic.typecheck import TypeCheck, strict


@dataclasses.dataclass(frozen=True)
class User(TypeCheck):
    name: str
    age: int
    contacts: tuple = (...,)

    name_validator = staticmethod(lambda value: value.islower())
    contacts_validator = staticmethod(
        lambda value: (
            True
            if all(v.isdigit() and len(v) == 10 for v in value)
            else (False, "each contact must be a 10-digit string")
        )
    )

    def max_contacts_validation(self) -> None:
        if len(self.contacts) > 3:
            raise ValueError("user contact must have 10 digits")


@strict
def print_user_info(user: list):
    validated_user = User(*user)
    validated_user.max_contacts_validation()
    cprint(
        f"""
        User : {validated_user.name} ( {validated_user.age} )
        Contacts : {",".join([f'*{a_contact}' for a_contact in validated_user.contacts])}
    """
    ).bold()
```

#### Custom Exception Handling

Supports `validator_exception`, `type_exception`, and `missing_field_exception` as exception classes or callbacks (inherited across subclasses). In `0.2.0`:
- `*_validator` callables can return either a `bool` or a `(bool, reason)` tuple. On failure, `Reason: <reason>` is appended to the fallback `ValueError` message.
- Custom `validator_exception` handlers/callbacks receive `(field_name, value, validator_name, reason)` when `reason` is present, falling back to `(field_name, value, validator_name)` if the constructor/callback only accepts 3 arguments.
- Custom exception classes that subclass `TypeError` are instantiated before raising so constructor-fallback handling does not swallow them.

### CoercedType

Base class for defining custom type objects with coercion rules (`0.2.0` rejects `bool` as `int` during coercion validation).

### CustomType & Registering `typing.*` Typeguards

Abstract base class and `registry` mappings for custom type guards.

### Python Version Compatibility Notes

- Tested across Python 3.10–3.12 in CI (with 3.13/3.14 compatibility verified for core `strict`, `TypeCheck`, and `CoercedType` flows; Python 3.9 was removed from the GitHub Actions matrix).
- PEP 695 `type Alias = ...` (`TypeAliasType`) and newer typing forms (`Annotated`, `Unpack`, `Required`/`NotRequired`) are not yet special-cased in `_matches_type` unless registered in `registry`.

## pyutils_generic.schema

### JsonDictValidator

Lightweight schema validator for JSON/dict payloads. In `0.2.0`, `ValidatorMeta` fixes inherited `validate` checks and precompiles `VALIDATION_SPECIFICATION` and `FORMATTERS` into `_COMPILED_SPEC` (with `frozenset` allowed-key checks, early extra-key rejection, and no per-key `lambda` allocations) to improve throughput on large, nested dicts.

For very deep nesting or high-volume streams where Python dict traversal is still a bottleneck, consider iterative stack-based traversal, precompiled field validators, or external decoders such as `msgspec` / `pydantic` v2.

Usage :

```python
from typing import ClassVar
from pyutils_generic.schema import JsonDictValidator


class IngestionMessage(JsonDictValidator):
    VALIDATION_SPECIFICATION: ClassVar[dict] = {
        "eventId": (True, str, None),
        "username": (True, str, None),
        "url": (True, str, None),
        "orgId": (True, str, None),
        "tenancy": (True, str, None),
        "orgName": (
            True,
            dict,
            None,
            {
                "max_length": (False, int, 100),
                "min_length": (False, int, 0),
                "pattern": (False, str, r"^[a-zA-Z0-9_]+$"),
            },
        ),
        "user": (
            True,
            list,
            None,
            [
                {
                    "first_name": (True, str, None),
                    "age": (True, int, None),
                    "email": (False, str, ""),
                }
            ],
        ),
    }
    ALLOWED_EXTRA_KEYS: ClassVar[bool] = False
    FORMATTERS: ClassVar[dict] = {
        "url": lambda value: value.lstrip("/"),
    }

    def validate(self, json_payload: dict, message_id: str) -> None:
        super().validate(json_payload)
```

---

## Local Development

Setup :
```bash
python3 -m venv .venv
source .venv/bin/activate

pip install -e ".[dev]"
```

Executing Tests :
```shell
python -m unittest discover -s pyutils_generic/tests -p 'test_*.py' -v
```

Benchmarking (`typecheck`) :
```shell
python -m pyutils_generic.tests.benchmark_typecheck
```

Creating a Build :

> All packaging metadata now lives in `pyproject.toml` (PEP 517/621). `setup.py`
> is kept only as a legacy shim (`setup()` with no args) — prefer `python -m build`
> over `python setup.py bdist_wheel`.

```shell
pip install build
python -m build
```

Checking the correctness of a Build :
```shell
pip install check-wheel-contents twine

check-wheel-contents dist/*.whl
twine check dist/*
```

> Verified: `python -m build` produces both wheel + sdist cleanly,
> `check-wheel-contents` reports `OK`, and `twine check` reports `PASSED` for
> both artifacts. The wheel includes the `py.typed` marker (PEP 561) and
> correctly excludes the `pyutils_generic.tests` package.

Coverage :

```bash
python3 -m coverage run -m unittest discover -s pyutils_generic/tests -p 'test_*.py'
python3 -m coverage report -m
python3 -m coverage html   # -> htmlcov/index.html
```