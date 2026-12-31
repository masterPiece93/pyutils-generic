# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.1] - 2027-01-01

### Added
- `pyutils_generic.immutables`: `@enforce_class` decorator and `ReadOnlyClassAttr` descriptor. Both were listed under 0.2.0 but were not included in that release ([#46](https://github.com/masterPiece93/pyutils-generic/issues/46)). Compared with the original design, `enforce_class` also accepts `allow_inherited_methods` and `block_delete`, supports zero-argument `super()`, `__slots__`, ABC bases and frozen dataclasses, and no longer calls `__set_name__` twice.
- `RELEASING.md` release checklist ([#52](https://github.com/masterPiece93/pyutils-generic/issues/52)).
- Python 3.13 and 3.14 classifiers; Python 3.14 added to the CI test matrix ([#49](https://github.com/masterPiece93/pyutils-generic/issues/49)).
- Test suite: doctests in module docstrings now run with the unittest suite (and therefore in CI); unit tests for `pyutils_generic.colored`, which previously had none.

### Changed
- CI coverage gate: coverage now measures package code only (previously test files were counted and modules no test imported were left out), includes branch coverage, and requires 100% (previously 80%). Configuration lives in `pyproject.toml`.

### Deprecated
- `pyutils_generic.elf`: use `functools.partial` instead. Removal planned for 0.5.0 ([#51](https://github.com/masterPiece93/pyutils-generic/issues/51)).
- `pyutils_generic.__all_builtin_types__`: use `pyutils_generic.typecheck.BUILTIN_TYPES`. Removal planned for 0.5.0.

### Removed
- Python 2 compatibility shim and the `__package__` override in `pyutils_generic/__init__.py`.
- Python 3.9 classifier (the package has required Python 3.10+ since 0.2.0).

### Fixed
- `pyutils_generic.__version__` reported `0.1.0`; it is now read from the installed distribution metadata ([#48](https://github.com/masterPiece93/pyutils-generic/issues/48)).
- `make_enforcer_meta`: subclasses could reassign attributes locked by a base class (`Child.LIMIT = ...` succeeded even though the base locked `LIMIT`). Locks are now inherited, including `ReadOnlyClassAttr` attributes defined on a base; a subclass may still redefine the name in its own class body. `_locked_attrs` itself can no longer be reassigned.
- `make_enforcer_meta`: an inherited `@staticmethod` or `@classmethod` (or a property) no longer satisfies a required *instance* method, and requirements are checked against the full inheritance chain.
- `make_enforcer_meta`: class keyword arguments (`class C(Base, tag="x")`) are forwarded to `__init_subclass__` instead of raising `TypeError`.
- `make_enforcer_meta`: a class rejected for a missing method no longer triggers its parents' `__init_subclass__`.
- `pyutils_generic.colored`: `main(["--mode", "doctest"])` now tests the `colored` module itself; it previously tested whatever `__main__` was, so it only worked when the file was run as a script.
- Documentation: removed the 0.2.0 changelog entry for `@schema_validator`, `FieldSpec` and `DictSchema`, which were never released ([#47](https://github.com/masterPiece93/pyutils-generic/issues/47)); fixed broken README snippets (`pyutils_generic.printing` imports, `.bold()`, the benchmark command) and examples (`immutables_eg1.py`, `schema_eg1.py`, `typecheck_schema_eg1.py`); rewrote `docs/read_only_class.md` as a migration guide; unified the repository URL ([#50](https://github.com/masterPiece93/pyutils-generic/issues/50)).

## [0.2.0] - 2026-12-24

### Added
- `pyutils_generic.immutables`: Add `make_enforcer_meta` parameterized metaclass factory to dynamically enforce required instance methods (with optional `allow_inherited_methods` and `use_abc` support), read-only class attributes, and deletion blocking (`block_delete`).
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
- `pyutils_generic.typecheck`: Fix custom exception raising so `TypeError` subclasses are instantiated before raising and not swallowed by constructor-fallback handling. *(Incomplete: the 4-argument `reason` path still swallows them; see [#62](https://github.com/masterPiece93/pyutils-generic/issues/62).)*

## [0.1.0] - 2026-09-09

### Added
- Initial public release on PyPI under the distribution name `pyutils_generic`.
- `pyutils_generic.colored` — ANSI terminal styling (`Palette`, `Effects`, `Styleit`, `cprint`).
- `pyutils_generic.immutables` — `ReadOnlyMeta`, `ReadOnlyDictWrapper`, `imdict`.
- `pyutils_generic.typecheck` — `strict` decorator, `TypeCheck`, `CoercedType`, custom types registry.
- `pyutils_generic.schema` — `JsonDictValidator` for lightweight JSON dict validation.
- `py.typed` marker for PEP 561 typing support.

[Unreleased]: https://github.com/masterPiece93/pyutils-generic/compare/v0.2.1...HEAD
[0.2.1]: https://github.com/masterPiece93/pyutils-generic/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/masterPiece93/pyutils-generic/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/masterPiece93/pyutils-generic/releases/tag/v0.1.0