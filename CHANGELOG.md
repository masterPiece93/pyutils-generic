# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.0] - 2026-12-24

### Added
- `pyutils_generic.immutables`: Add `make_enforcer_meta` parameterized metaclass factory to dynamically enforce required instance methods (with optional `allow_inherited_methods` and `use_abc` support), read-only class attributes, and deletion blocking (`block_delete`).
- `pyutils_generic.immutables`: Add `@enforce_class` decorator to enforce required instance methods and lock class attributes without risking metaclass conflicts with existing base classes.
- `pyutils_generic.immutables`: Add `ReadOnlyClassAttr` data descriptor for self-documenting, read-only class attributes that block both instance-level shadowing and deletion (auto-detected by `make_enforcer_meta` and `enforce_class`).
- `pyutils_generic.schema`: Add alternative declarative validation flavors and patterns for large, deeply nested payloads, including `@schema_validator` / `__init_subclass__` hooks, descriptor-based `FieldSpec` / `DictSchema` schemas, iterative stack-based traversal, compiled per-field validators, and `msgspec` / `pydantic` v2 integration guidance.
- `pyutils_generic.typecheck`: Support `(bool, reason)` return values from `*_validator` callables, appending `Reason: <reason>` to fallback `ValueError` messages and forwarding `reason` to 4-arg custom `validator_exception` handlers/callbacks (with fallback to 3-arg constructors).
- `pyutils_generic.typecheck`: Add `MissingFieldError` with `missing_fields` metadata for omitted required dataclass fields.
- `pyutils_generic.typecheck`: Add generic container fallbacks in `TypeCheck._matches_type` for `list[T]`, `set[T]`, `tuple[T, ...]`, fixed-length `tuple[T1, T2, ...]`, and `dict[K, V]` after `registry` lookups.
- `pyutils_generic.typecheck`: Support PEP 604 `types.UnionType` (`X | Y`) alongside `typing.Union` and `Optional`.
- `pyutils_generic.typecheck`: Expand unit tests (`test_typecheck.py`) and add an interleaved, GC-isolated benchmark script (`benchmark_typecheck.py`).

### Changed
- `pyutils_generic.schema`: Precompile `VALIDATION_SPECIFICATION` and `FORMATTERS` into `_COMPILED_SPEC` with cached `frozenset` allowed keys, eliminate per-key `lambda` allocations, check extra keys early, avoid redundant dict writes, and replace generator `all(...)` checks with direct loops in `JsonDictValidator`.
- `pyutils_generic.typecheck`: Precompute positional/keyword parameter maps, type hints, and return-type checks in `@strict` to eliminate per-call `inspect.Signature.bind` overhead.
- `pyutils_generic.typecheck`: Precompute and inherit `TypeCheck` schema metadata (`_finalize_typecheck_schema`), re-finalizing when `__init__` is wrapped or subclassed.
- `pyutils_generic.typecheck`: Reject `bool` as `int` in `TypeCheck` (including unions) and in `CoercedType` coercion validation (stricter enforcement than `0.1.0`).

### Fixed
- `pyutils_generic.schema`: Fix `ValidatorMeta.__new__` validation checks so subclasses inheriting `validate` are not rejected and callable checks work reliably across MRO hierarchies.
- `pyutils_generic.typecheck`: Fix `@strict` keyword-argument validation, unexpected keyword rejection, and positional argument count checks.
- `pyutils_generic.typecheck`: Fix custom exception raising so `TypeError` subclasses are instantiated before raising and not swallowed by constructor-fallback handling.

## [0.1.0] - 2026-09-09

### Added
- Initial public release on PyPI under the distribution name `pyutils_generic`.
- `pyutils_generic.colored` — ANSI terminal styling (`Palette`, `Effects`, `Styleit`, `cprint`).
- `pyutils_generic.immutables` — `ReadOnlyMeta`, `ReadOnlyDictWrapper`, `imdict`.
- `pyutils_generic.typecheck` — `strict` decorator, `TypeCheck`, `CoercedType`, custom types registry.
- `pyutils_generic.schema` — `JsonDictValidator` for lightweight JSON dict validation.
- `py.typed` marker for PEP 561 typing support.

[Unreleased]: https://github.com/masterPiece93/pyutils-generic/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/masterPiece93/pyutils-generic/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/masterPiece93/pyutils-generic/releases/tag/v0.1.0