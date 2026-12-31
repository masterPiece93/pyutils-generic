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

> **Note:** If you install from a private fork, authenticate with a Personal Access Token (PAT) or SSH key.

#### 1. Editable install (`-e`)

Use this when actively developing alongside the package:

```bash
pip install -e "git+https://github.com/masterPiece93/pyutils-generic.git#egg=pyutils_generic"
```

Or in `requirements.txt`:

```txt
-e git+https://github.com/masterPiece93/pyutils-generic.git#egg=pyutils_generic
```

`pip freeze` will record the pinned commit (for example):

```text
-e git+https://github.com/masterPiece93/pyutils-generic.git@<commit-sha>#egg=pyutils_generic
```

#### 2. Direct URL (latest branch)

```bash
pip install "git+https://github.com/masterPiece93/pyutils-generic.git"
```

Or in `requirements.txt`:

```txt
git+https://github.com/masterPiece93/pyutils-generic.git
```

#### 3. Direct URL pinned to a tag

```bash
pip install "git+https://github.com/masterPiece93/pyutils-generic.git@v0.2.0"
```

Or in `requirements.txt`:

```txt
git+https://github.com/masterPiece93/pyutils-generic.git@v0.2.0
```

### Docker (Private Repo via BuildKit Secret)

```dockerfile
FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

RUN --mount=type=secret,id=api_key,target=/run/secrets/api_key_file \
    API_KEY="$(cat /run/secrets/api_key_file)" && \
    pip install --no-cache-dir "git+https://masterPiece93:${API_KEY}@github.com/masterPiece93/pyutils-generic.git@v0.2.0"
```

Build with:

```bash
DOCKER_BUILDKIT=1 docker build --secret id=api_key,src=./PAT.txt -t myapp:latest .
```

</details>

---

## What's New

### Unreleased (0.2.1)

- **`pyutils_generic.immutables`**: `@enforce_class` decorator and `ReadOnlyClassAttr` descriptor (documented for 0.2.0 but not included in that release). `make_enforcer_meta` now keeps locks across subclasses and rejects inherited static/class methods as "required instance methods".
- `pyutils_generic.__version__` now reports the installed version.
- `elf` and `__all_builtin_types__` are deprecated.

### 0.2.0

- **`pyutils_generic.immutables`**: `make_enforcer_meta`, a metaclass factory that enforces required instance methods and read-only class attributes.
- **`pyutils_generic.typecheck`**: PEP 604 `X | Y` unions, generic containers (`list[T]`, `set[T]`, `tuple[...]`, `dict[K, V]`), `(bool, reason)` validator results, `MissingFieldError`, faster `@strict` dispatch, and stricter `bool` vs `int` checks.
- **`pyutils_generic.schema`**: fixed inherited `validate` checks; specs are precompiled for faster validation of large, nested payloads.

## Library Usage 

### elf

> **Deprecated since 0.2.1**; it will be removed in 0.5.0. Use `functools.partial(func, *args)` instead, which behaves the same way.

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
from pyutils_generic import elf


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

> **Deprecated.** Use `make_enforcer_meta()` instead. See [docs/read_only_class.md](docs/read_only_class.md) for the migration. `ReadOnlyMeta` does not currently work as a metaclass ([#58](https://github.com/masterPiece93/pyutils-generic/issues/58)).

### make_enforcer_meta (0.2.0) & @enforce_class (0.2.1)

Enforce required instance methods (`required_instance_methods`, `allow_inherited_methods`), lock class attributes against reassignment (`read_only_vars`) and deletion (`block_delete`).

- **`make_enforcer_meta(...)`** returns a metaclass (based on `type`, or `abc.ABCMeta` with `use_abc=True`). Use it for a family of classes sharing the same rules. Locks are inherited by subclasses.
- **`@enforce_class(...)`** applies the same rules to a single class without declaring a metaclass, so it works with classes that already have one (e.g. ABCs). It returns a rebuilt class; apply it as the outermost decorator.
- `ReadOnlyClassAttr` attributes are always locked, including ones inherited from a base class.

See the [class enforcement guide](docs/class_enforcement_read_only_attributes_developer_guide.md) for details and caveats.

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

### ReadOnlyClassAttr (New in 0.2.1)

Data descriptor (`__get__`, `__set__`, `__delete__`, `__set_name__`) for read-only class attributes. On its own, `PaymentValidator.MAX_AMOUNT = 1` can still overwrite the class dictionary entry because class-level assignment hits the metaclass's `__setattr__`; pairing it with `make_enforcer_meta` or `@enforce_class` blocks both class-level and instance-level writes/deletions.

- **When it is worth using**: You want to prevent instance-level shadowing (`obj.ATTR = ...`) with an explicit `AttributeError` and keep read-only intent visible inline on each attribute.
- **When it is not worth using**: Plain constants guarded by `read_only_vars` on `make_enforcer_meta` or `@enforce_class` (plus `Final` typing) are already sufficient.
- **Rule of thumb**: Default to `make_enforcer_meta` or `@enforce_class` with `read_only_vars=(...)` for simple constants; add `ReadOnlyClassAttr` when instance-write blocking and inline opt-in matter.

## pyutils_generic.colored

### cprint

A drop-in alternative to `print` for coloured, styled console output (foreground and background colours, bold, underline, italic and other ANSI effects).

Limitations :

- The whole output of one call gets a single style.
- Colour is always emitted; `NO_COLOR` and non-TTY output are not detected yet ([#70](https://github.com/masterPiece93/pyutils-generic/issues/70)).

Usage :

- [Refer : examples](./examples/printing_coloured.py)

```python
from pyutils_generic.colored import Palette, cprint

cprint("This is a blue message.").style(color=Palette.BLUE)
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
def add(a: int, b: int) -> int:
    return a + b


print(add(1, 3))  # 4

try:
    add(1, 3.8)
except TypeError as exc:  # ArgumentTypeError is a TypeError subclass
    print(exc)
```

### TypeCheck

Base class for defining schema dataclasses with precomputed/inherited schema metadata (`_finalize_typecheck_schema`), PEP 604 `X | Y` union support, generic container fallbacks (`list[T]`, `set[T]`, `tuple[T, ...]`, fixed-length `tuple[T1, T2, ...]`, `dict[K, V]` after `registry` lookups), Python 3.10+ `GenericAlias` `issubclass` guards, stricter `bool` vs `int` rejection (including in unions), `(bool, reason)` validator returns, and `MissingFieldError` (with `missing_fields`) for omitted required fields.

Note: Only callable `*_validator` attributes are registered; non-callable attributes (such as lists or tuples) are ignored.

Usage :

```python
import dataclasses
from pyutils_generic.colored import cprint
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
    ).style(B=True)
```

#### Custom Exception Handling

Supports `validator_exception`, `type_exception`, and `missing_field_exception` as exception classes or callbacks (inherited across subclasses). In `0.2.0`:
- `*_validator` callables can return either a `bool` or a `(bool, reason)` tuple. On failure, `Reason: <reason>` is appended to the fallback `ValueError` message.
- Custom `validator_exception` handlers/callbacks receive `(field_name, value, validator_name, reason)` when `reason` is present, falling back to `(field_name, value, validator_name)` if the constructor/callback only accepts 3 arguments.
- **Known issue ([#62](https://github.com/masterPiece93/pyutils-generic/issues/62)):** a `validator_exception` class that subclasses `TypeError` and takes the 4-argument form is currently swallowed and replaced by a constructor `TypeError`. Subclass `ValueError` (or another non-`TypeError` exception) until this is fixed.

### CoercedType

Base class for defining custom type objects with coercion rules (`0.2.0` rejects `bool` as `int` during coercion validation).

### CustomType & Registering `typing.*` Typeguards

Abstract base class and `registry` mappings for custom type guards.

### Python Version Compatibility Notes

- Tested on Python 3.10–3.14 in CI. Python 3.10 reached end-of-life in October 2026; support for it is planned to end in 0.3.0.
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

This also runs the doctests embedded in module docstrings (see `pyutils_generic/tests/test_doctests.py`).

Benchmarking (`typecheck`) :
```shell
python -m benchmarks.benchmark_typecheck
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

The project requires **100% line and branch coverage** of package code. CI fails below that; the
threshold and scope are configured in `pyproject.toml` under `[tool.coverage.*]`.

```bash
pip install "coverage[toml]>=7"   # the [toml] extra is needed on Python 3.10 to read pyproject.toml
python3 -m coverage run -m unittest discover -s pyutils_generic/tests -p 'test_*.py'
python3 -m coverage report        # fails if coverage is below 100%
python3 -m coverage html          # -> htmlcov/index.html
```

New code needs tests for every line and branch. For a branch that genuinely can't run, prefer
removing it over excluding it.