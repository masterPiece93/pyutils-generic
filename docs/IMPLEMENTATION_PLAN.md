# pyutils_generic: Implementation Plan

> Snapshot taken from `develop` @ `b308ebd` (2026-12-31). Line numbers refer to that commit
> and will drift as work lands. Re-check them before starting an item.

## How to use this document

- **Tracking:** every work item below is a GitHub issue (linked in its heading); the roadmap issue [#89](https://github.com/masterPiece93/pyutils-generic/issues/89) has the full checklist, and milestones `v0.2.1` … `v1.0.0` group issues by target release.
- Work through the phases **in order**. Each phase lists its dependencies; items within a phase can
  usually be done in any order or in parallel.
- Each work item has an **ID** (e.g. `P2.4`). Open one GitHub issue per ID, keeping your existing
  `feat/I<issue>-<slug>` branch convention, and **one PR per item**. Small, reviewable PRs.
- Every PR must include:
  - tests that fail before the change and pass after it (for bugs: a regression test),
  - a `CHANGELOG.md` entry under `[Unreleased]`,
  - README/docs updates **only for code that is actually in the PR** (see P0.7).
- Tick the checkboxes as you go.
- Sizes: **S** ≈ under half a day, **M** ≈ 1–2 days, **L** ≈ 3–5 days, **XL** ≈ more than a week.

## Roadmap at a glance

| Phase | Theme | Target version | Depends on | Size |
|---|---|---|---|---|
| **P0** | Release hygiene: make the docs match the code | `0.2.1` | — | M |
| **P1** | Tooling & guardrails | `0.2.1` / `0.2.2` | — (can run alongside P0) | M |
| **P2** | Bug fixes in existing modules | `0.2.2` (non-breaking) + `0.3.0` (breaking) | P1 | L |
| **P3** | Core foundations: type engine, error model, schema rework | `0.3.0` | P2 | XL |
| **P4** | New modules for services and pub/sub workers | `0.4.0` → `0.6.0` | P3 | XL (split up) |
| **P5** | Better versions of solved problems + deprecation cleanup | `0.4.0` → `1.0.0` | P3 | L |

Versioning rule while below `1.0`: **behaviour-breaking changes bump the minor** (`0.x.0`), fixes
and additions bump the patch (`0.x.y`). Every breaking change gets a `### Changed` entry with
migration notes.

---

## Phase 0: Release hygiene (target `0.2.1`)

**Goal:** what the README and CHANGELOG promise for `0.2.0` actually exists and works.

> **Status (2027-01-01):** implemented on branch `fix/phase-0-release-hygiene` (PR into `develop`); coverage raised to 100 % line + branch and enforced in CI. Decisions taken: `enforce_class` recovered and fixed (not removed); subclasses **inherit** locks; `elf` deprecated in favour of `functools.partial` (option a); Python 3.10 kept for `0.2.x`, dropping it is planned for `0.3.0`. Also fixed along the way: broken README snippets and examples, and class keyword arguments crashing `make_enforcer_meta`.

### P0.1 Recover `enforce_class` / `ReadOnlyClassAttr` (M) · [#46](https://github.com/masterPiece93/pyutils-generic/issues/46)

**Situation:** four commits that implement them exist **only on your local branch**
`feat/I38-class-enforcer-utility` and were never pushed: `44fdd34` (implementation), `65459d6` and
`dfbf0f2` (examples), `3f62510` (developer guide). PR #39 merged without them.

> ⚠️ **Do not merge that branch.** It forked before the schema/typecheck work, and
> `git diff develop feat/I38-class-enforcer-utility` shows it would revert about 1,500 lines
> (schema.py, typecheck.py, tests, benchmarks). **Cherry-pick only.**

- [x] Branch from `develop` (done on `fix/phase-0-release-hygiene`, together with the rest of Phase 0)
- [x] `git cherry-pick 44fdd34 65459d6 dfbf0f2 3f62510`. Resolve conflicts in `immutables.py`
      by keeping develop's version of everything except the new code.
- [x] Fix the **confirmed** bug before shipping: `enforce_class` rebuilds the class through
      `GuardedMeta(cls.__name__, cls.__bases__, namespace)`, so methods using zero-argument
      `super()` still hold a `__class__` cell pointing at the *old* class:
      ```python
      class Base:
          def run(self): return "base"

      @enforce_class(required_instance_methods=("run",))
      class Child(Base):
          def run(self): return super().run() + "-child"

      Child().run()  # TypeError: super(type, obj): obj must be an instance or subtype of type
      ```
      **Fix:** after building `guarded_cls`, rewrite the `__class__` closure cells, the same way
      `attrs` handles slotted classes. For every function in the namespace (unwrap `staticmethod`,
      `classmethod`, `property.fget/fset/fdel`), scan `fn.__closure__` alongside
      `fn.__code__.co_freevars`. Where the free var is `"__class__"` and
      `cell.cell_contents is cls`, set `cell.cell_contents = guarded_cls`.
- [x] Fix the inherited-staticmethod check in both `make_enforcer_meta`
      ([immutables.py:122](../pyutils_generic/immutables.py#L122)) and `enforce_class`. Replace
      `getattr(b, name)` with an MRO walk using `inspect.getattr_static(cls, name)`. Today an
      inherited `@staticmethod run()` satisfies "required *instance* method".
- [x] Remove the manual `__set_name__` loop in `enforce_class` if `type.__new__` already calls it
      (it does, since 3.6). Confirm with a test that it's not called twice.
- [x] Tests (new `test_enforcer.py`):
  - zero-arg `super()` works in a decorated class; `isinstance(Child(), Base)` holds
  - inherited staticmethod/classmethod is rejected; inherited instance method is accepted
  - `ReadOnlyClassAttr`: class-level set/delete blocked, instance-level set blocked
  - works with `use_abc=True` and an existing ABC base (metaclass conflict avoided)
  - works with a `@dataclass`-decorated class (decorator order documented)
  - subclass of an enforced class: are parent locked attrs protected on the child? Decide the
    rule, document it, and test it.
- **Done when:** every README snippet in the `immutables` section runs unchanged (see P1.5).

> **Alternative, if you'd rather not ship it now:** delete `enforce_class`, `ReadOnlyClassAttr`
> and `GuardedMeta` from the README and CHANGELOG and move them to `[Unreleased]`. Pick one; don't
> leave them documented-but-missing.

### P0.2 Remove the `schema` claims that never existed (S) · [#47](https://github.com/masterPiece93/pyutils-generic/issues/47)

`FieldSpec`, `DictSchema` and `@schema_validator` are in the 0.2.0 CHANGELOG but **not in any
commit** (checked with `git log -S`).

- [x] Remove the line from `CHANGELOG.md` `[0.2.0] → Added`. Add a `[0.2.1] → Fixed` note:
      "Removed changelog entries for APIs that were not shipped."
- [x] Remove them from the README if they appear there. If you still want them, they become part
      of P3.3.

### P0.3 One source of truth for the version (S) · [#48](https://github.com/masterPiece93/pyutils-generic/issues/48)

- [x] Replace `__version__ = '0.1.0'` ([__init__.py:9](../pyutils_generic/__init__.py#L9)) with:
      ```python
      from importlib.metadata import PackageNotFoundError, version
      try:
          __version__ = version("pyutils_generic")
      except PackageNotFoundError:  # running from a source checkout without install
          __version__ = "0.0.0+unknown"
      ```
- [x] Test: `pyutils_generic.__version__ == importlib.metadata.version("pyutils_generic")`.

### P0.4 Fix the classifiers and Python support policy (S) · [#49](https://github.com/masterPiece93/pyutils-generic/issues/49)

- [x] Remove `Programming Language :: Python :: 3.9`. Add `3.13` (CI already tests it).
- [x] **Decide on 3.10:** CPython 3.10 reached end-of-life in October 2026. Recommendation: keep
      `>=3.10` for `0.2.x`, then raise to `>=3.11` in `0.3.0`. That unlocks `ExceptionGroup`,
      `asyncio.timeout`, `typing.Self` and `enum.StrEnum`, which P3/P4 benefit from. Add 3.14 to
      CI now (you have 3.14.4 locally), and 3.15 once it's available on `setup-python`.
- [ ] Note: the local `venv3-12` actually runs Python 3.11.11. Rename it, or recreate it on 3.12,
      to avoid confusion.

### P0.5 Clean the shipped docs (S) · [#50](https://github.com/masterPiece93/pyutils-generic/issues/50)

- [x] [docs/read_only_class.md](read_only_class.md): remove the pasted review text ("**Yes, with one
      subtle difference…**", "**Bug in your `ReadOnlyMeta` snippet**…") and the duplicated
      "Using `make_enforcer_meta` Directly" block. Rewrite as a short migration guide.
- [x] README: remove the internal note *"Your badges link to … Confirm which repo slug is
      canonical…"*. Then **settle the slug**: the badges use `pyutils-generic` and the install
      URLs use `pyutils_generic.git`. Use one everywhere.
- [x] README Docker example: rename the image tag `datti:latest` to something generic.
- [x] README "What's New in 0.2.0": remove internal details (`GuardedMeta`, `_is_locked`) unless
      they're public API.

### P0.6 `__init__.py` cleanup (S) · [#51](https://github.com/masterPiece93/pyutils-generic/issues/51)

- [x] Delete the Python 2 `__builtin__` shim and the `__package__ = __name__` override.
- [x] `__all_builtin_types__` duplicates `typecheck.BUILTIN_TYPES`. Remove it, or alias it with a
      deprecation warning (module `__getattr__`).
- [x] `elf`: decide now. It is `functools.partial` with an unused `*options` hook. Either:
  - (a) deprecate it in favour of `functools.partial` (recommended), or
  - (b) give it a real purpose ("deferred call with captured exception"), name it accordingly and
    test it. Either way, add a test, since it currently has none.

### P0.7 Release process guardrail (S) · [#52](https://github.com/masterPiece93/pyutils-generic/issues/52)

So the phantom-API problem can't happen again:

- [x] Add a `RELEASING.md` checklist:
  1. `git log origin/<branch>..<branch>` is empty for every merged feature branch.
  2. CI is green on `develop`, including the docs test (P1.5).
  3. Version bumped in `pyproject.toml` only.
  4. CHANGELOG `[Unreleased]` → `[x.y.z] - date`, compare links updated.
  5. Tag `vX.Y.Z` → GitHub Release → `release.yml` publishes.
- [x] Merge `main` back into `develop` after each release so they don't diverge.

**P0 exit criteria:** `0.2.1` tagged; every README code block imports and runs; CHANGELOG lists
only shipped APIs; `__version__` is correct.

---

## Phase 1: Tooling & guardrails (`0.2.1` / `0.2.2`)

Do this before P2 so every bug fix lands with good tests and type checking.

### P1.1 Move to pytest (keep the unittest tests) (S) · [#53](https://github.com/masterPiece93/pyutils-generic/issues/53)

> **Partly done in Phase 0:** doctests already run in CI through `pyutils_generic/tests/test_doctests.py` (unittest `load_tests`), and coverage is configured in `pyproject.toml` (package code only, branch coverage, `fail_under = 100`). When moving to pytest, switch to `--doctest-modules` and delete `test_doctests.py`.

- [ ] Add `pytest`, `pytest-cov` and `hypothesis` to the `dev` extra. pytest runs the existing
      `unittest.TestCase` classes unchanged.
- [ ] Add `[tool.pytest.ini_options]` with `testpaths = ["pyutils_generic/tests"]` and
      `addopts = "--doctest-modules --doctest-glob='*.md'"`, scoped so colored.py's doctests run.
- [ ] CI: replace `python -m unittest discover …` with `pytest --cov=pyutils_generic`.

### P1.2 Type checking in CI (M) · [#54](https://github.com/masterPiece93/pyutils-generic/issues/54)

The package ships `py.typed`, so its annotations are a public promise.

- [ ] Add `mypy` (or `pyright`) to `dev`. Add `[tool.mypy] strict = true`, `files = ["pyutils_generic"]`.
- [ ] First pass: fix or explicitly `# type: ignore[code]` every error. Record the ignore count
      as a number to drive down over time.
- [ ] CI job `typecheck` on the lowest and highest supported Python.

### P1.3 Lint and format (S) · [#55](https://github.com/masterPiece93/pyutils-generic/issues/55)

- [ ] Add `ruff` (lint + format) with a `pyproject.toml` config and a `pre-commit` config.
- [ ] Remove the **duplicate pylint run**: `tests.yml` → `lint` and `pylint.yml` both run pylint.
      Keep one. If ruff covers your rules, drop pylint, update the README badge and delete
      `.pylintrc`.

### P1.4 Repo housekeeping (S) · [#56](https://github.com/masterPiece93/pyutils-generic/issues/56)

- [ ] `requirements.txt` lists `setuptools wheel check-wheel-contents`, which are build tools, not
      runtime dependencies. Delete it (the runtime has no dependencies) or rename it
      `requirements-dev.txt`.
- [ ] Decide whether `setup.py` is still needed. pip ≥ 21.3 does editable installs from
      `pyproject.toml` alone, so it can probably go.
- [ ] Check that `.coverage`, `dist/`, `*.egg-info/` and `venv*/` are in `.gitignore`. They're
      untracked today; keep it that way.

### P1.5 Docs and examples as tests (S) · [#57](https://github.com/masterPiece93/pyutils-generic/issues/57)

- [ ] Add `tests/test_docs.py`: extract every ```` ```python ```` block from `README.md` and
      `docs/*.md` and `exec` each one in a fresh namespace. Mark intentionally failing snippets
      with an HTML comment `<!-- skip-test -->` on the line above.
- [ ] Add a CI step that runs every `examples/*.py` as a smoke test.
- [ ] Add `tests/test_public_api.py`: every name in each module's `__all__` is importable, and
      `__all__` lists exactly the public names.

**P1 exit criteria:** CI runs pytest (with doctests), mypy, ruff, the docs test and the examples
smoke test on every PR.

---

## Phase 2: Bug fixes in existing modules

Each item below was **reproduced** on `develop` @ `b308ebd`. The repro snippet is also the
regression test. Items marked **(breaking)** change observable behaviour and go to `0.3.0`; the
rest can ship in `0.2.2`.

### `immutables`

#### P2.1 `ReadOnlyMeta` is not a metaclass (S) · [#58](https://github.com/masterPiece93/pyutils-generic/issues/58)

[immutables.py:58](../pyutils_generic/immutables.py#L58): `class ReadOnlyMeta:` doesn't inherit
from `type`, so:
```python
class X(metaclass=ReadOnlyMeta): A = 1
isinstance(X, type)  # False: X is an *instance* of ReadOnlyMeta
```
- [ ] Make it `class ReadOnlyMeta(type)`. Move the deprecation warning into `__new__` with
      `stacklevel=2` so it points at the user's class definition.
- [ ] Better: implement it as `ReadOnlyMeta = make_enforcer_meta(name="ReadOnlyMeta")` plus a
      warning wrapper, so there's only one implementation.
- [ ] Set a removal version (suggest `0.5.0`) and state it in the warning text and CHANGELOG.

#### P2.2 `imdict` isn't immutable or correctly hashable (M) **(breaking)** · [#59](https://github.com/masterPiece93/pyutils-generic/issues/59)

[immutables.py:38](../pyutils_generic/immutables.py#L38). All three reproduced:
```python
d = imdict(a=1); d |= {"b": 2}        # mutates: __ior__ is not blocked
a, b = imdict(x=1), imdict(x=1)
a == b, hash(a) == hash(b)            # (True, False): breaks the hash/eq contract
len({a, b})                           # 2
copy.copy(a)                          # TypeError: object is immutable
```
- [ ] Block `__ior__` as well.
- [ ] `__hash__`: hash by value, `hash(frozenset(self.items()))`, cached on first use. Raise
      `TypeError` if a value is unhashable (same behaviour as `tuple`).
- [ ] Add `__copy__` (return `self`), `__deepcopy__`, `__reduce__` (pickle support) and
      `__repr__` → `imdict({...})`.
- [ ] Longer-term this type is superseded by `freeze()` (P5.1). Fix it here, deprecate it there.

#### P2.3 `ReadOnlyDictWrapper` is only shallowly read-only (S) **(breaking)** · [#60](https://github.com/masterPiece93/pyutils-generic/issues/60)

```python
r = ReadOnlyDictWrapper({"a": [1]}); r["a"].append(2); dict(r)  # {'a': [1, 2]}
```
- [ ] Raise `TypeError` instead of a bare `Exception` ([immutables.py:22](../pyutils_generic/immutables.py#L22)).
      Accept any `Mapping`, not only `dict`.
- [ ] Add `__repr__`, and `__hash__` if all values are hashable.
- [ ] Document that it's shallow, or make it deep by building it on `freeze()` (P5.1). The deep
      version is breaking, so it goes to `0.3.0`.

### `typecheck`

#### P2.4 `@strict` rejects valid arguments (M) **(breaking, but it only relaxes)** · [#61](https://github.com/masterPiece93/pyutils-generic/issues/61)

[typecheck.py:159](../pyutils_generic/typecheck.py#L159), [:165](../pyutils_generic/typecheck.py#L165),
[:173](../pyutils_generic/typecheck.py#L173) use `type(value) is not expected`. All reproduced:

| Annotation | Value | Today | Expected |
|---|---|---|---|
| `list[int]` | `[1]` | ❌ raises | ✅ |
| `Optional[int]` | `1` | ❌ raises | ✅ |
| `float` | `1` | ❌ raises | ✅ (PEP 484 numeric tower) |
| `str` | `MyStr("a")` (subclass) | ❌ raises | ✅ |

- [ ] Move `TypeCheck._matches_type` ([typecheck.py:338](../pyutils_generic/typecheck.py#L338)) to a
      module-level `_matches(value, hint) -> bool`. Have both `TypeCheck` and `@strict` call it.
      P3.1 later replaces it with the compiled engine.
- [ ] Precompute one checker per parameter at decoration time (you already precompute the
      parameter maps).
- [ ] Policy decisions to document and test:
  - `int` accepted for `float` (yes, per PEP 484), `bool` **rejected** for `int` (matches `TypeCheck`).
  - Exact-type mode stays available: `@strict(exact=True)` for anyone relying on the old behaviour.
- [ ] Keep the benchmark ([benchmarks/benchmark_typecheck.py](../benchmarks/benchmark_typecheck.py))
      and record before/after numbers in the PR.

#### P2.5 Custom `TypeError` subclasses get swallowed (S) · [#62](https://github.com/masterPiece93/pyutils-generic/issues/62)

[typecheck.py:103-108](../pyutils_generic/typecheck.py#L103-L108) and
[:116-120](../pyutils_generic/typecheck.py#L116-L120): `raise exc from cause` sits inside
`try: … except TypeError: pass`, so a `validator_exception` that subclasses `TypeError` is caught
by its own handler. Reproduced:
```python
class MyErr(TypeError):
    def __init__(self, field, value, vname, reason): super().__init__(f"{field}: {reason}")

@dataclasses.dataclass(frozen=True)
class V(TypeCheck):
    age: int
    validator_exception = MyErr
    @staticmethod
    def age_validator(v): return (v > 0, "must be positive")

V(-1)  # TypeError: MyErr.__init__() missing 3 required positional arguments …
```
- [ ] Only wrap the **construction** in `try/except TypeError`, then raise outside it:
      ```python
      try:
          exc = handler(*callback_args, reason)
      except TypeError:
          exc = None
      if exc is not None:
          raise exc from cause
      ```
- [ ] Better: stop guessing arity at runtime. Check the handler's signature once, in
      `_finalize_typecheck_schema`, with `inspect.signature(handler).bind(...)`. A bad handler then
      fails at class definition, not at the first validation failure.
- [ ] Regression tests for each combination: {exception class, callable} × {3-arg, 4-arg} ×
      {`TypeError` subclass, `ValueError` subclass}.

#### P2.6 Common annotations aren't supported (M) · [#63](https://github.com/masterPiece93/pyutils-generic/issues/63)

Reproduced: `Literal["a","b"]` and `Sequence[int]` raise *"not a supported type"*.
- [ ] Add to `_matches` (and later to the P3.1 engine):
  - `Literal[...]`: `value in args`, with `bool` vs `int` distinguished (`True == 1`!)
  - `Annotated[T, ...]`: check `T` (metadata hooks come in P3.1)
  - `frozenset[T]`
  - `collections.abc.Sequence/MutableSequence/Mapping/MutableMapping/Set/Iterable/Collection`:
    `isinstance` against the ABC, plus element checks for `Sequence`, `Set` and `Mapping` only.
    Never iterate a generic `Iterable`, because that would consume generators.
  - nested dataclasses (`TypeCheck` subclasses validate themselves; plain dataclasses use `isinstance`)
  - `NewType` (check the supertype) and `TypeVar` (check the bound, otherwise accept anything)
  - `None` / `type(None)` as a bare annotation
- [ ] Test table: one row per supported form × {matching, non-matching, edge}.

#### P2.7 Small `typecheck` fixes (S) · [#64](https://github.com/masterPiece93/pyutils-generic/issues/64)

- [ ] Rename `CoercedType.CoersionError` → `CoercionError`
      ([typecheck.py:421](../pyutils_generic/typecheck.py#L421)). Keep `CoersionError` as a
      deprecated alias.
- [ ] `_TypeCheckMeta.__setattr__` and `_finalize_typecheck_schema` look up `TypeCheck` through
      `globals().get("TypeCheck")` ([:196](../pyutils_generic/typecheck.py#L196), [:262](../pyutils_generic/typecheck.py#L262))
      on every class attribute write. Replace that with a module-level sentinel set right after
      the class is defined.
- [ ] Validator discovery uses `dir(cls)` plus the `*_validator` suffix. Keep it for
      compatibility, but also offer an explicit `@field_validator("age")` decorator. Magic names
      are easy to typo silently: `ag_validator` is ignored without any error. At minimum, warn
      when a `*_validator` method matches no field.

### `schema`

#### P2.8 `validate()` mutates the caller's payload (M) **(breaking)** · [#65](https://github.com/masterPiece93/pyutils-generic/issues/65)

[schema.py:173](../pyutils_generic/schema.py#L173) (defaults) and
[:198](../pyutils_generic/schema.py#L198) (formatter output) write back into the input dict.
- [ ] `validate()` returns a **new** dict containing defaults and formatter output, and leaves
      the input untouched.
- [ ] Transition: add `validate(..., inplace=True)` in `0.2.2` with a `DeprecationWarning` when
      left unset. Switch the default to `inplace=False` in `0.3.0`.

#### P2.9 `bool` accepted as `int` (S) **(breaking)** · [#66](https://github.com/masterPiece93/pyutils-generic/issues/66)

[schema.py:177](../pyutils_generic/schema.py#L177): `isinstance(True, int)` is `True`, so
`{"n": True}` passes for `int`. `typecheck` rejects it, so the two modules disagree.
- [ ] Use the shared matcher (P2.4). Add `STRICT_BOOL: ClassVar[bool] = True` to opt out.

#### P2.10 Logging that fits services (S) · [#67](https://github.com/masterPiece93/pyutils-generic/issues/67)

- [ ] Remove the `print()` fallback ([schema.py:136](../pyutils_generic/schema.py#L136)). Use
      `logging.getLogger("pyutils_generic.schema")` by default. A library should never print.
- [ ] Accept a `logging.Logger` (or anything with `.error()`) as `logger=`. The current
      `logger(msg, level=...)` call ([:134](../pyutils_generic/schema.py#L134)) doesn't match the
      stdlib API. Keep supporting the old callable form for one minor version, with a deprecation
      warning.

#### P2.11 Wrong type in an error message (S) · [#68](https://github.com/masterPiece93/pyutils-generic/issues/68)

- [ ] [schema.py:186](../pyutils_generic/schema.py#L186) reports `type(value)` (the list) where it
      means `type(item)`. Include the index: `items[3]`.

### `colored`

#### P2.12 `cprint` prints from `__del__` (M) **(breaking)** · [#69](https://github.com/masterPiece93/pyutils-generic/issues/69)

[colored.py:359](../pyutils_generic/colored.py#L359): output happens when the object is garbage
collected. That timing isn't deterministic (PyPy, reference cycles), and in a REPL the object is
held by `_`, so output appears late or out of order.
- [ ] Replace it with explicit calls: `cprint("x")` prints immediately, and styled output becomes
      `cprint("x", style=Style(bold=True, fg=Palette.RED))` or `cprint.styled(...)`. Keep
      `.style()` chaining for one minor version with a deprecation warning, and stop relying on
      `__del__`.

#### P2.13 Terminal capability detection (S) · [#70](https://github.com/masterPiece93/pyutils-generic/issues/70)

- [ ] Respect `NO_COLOR` (no-color.org), `FORCE_COLOR`, and `stream.isatty()`. When colour is off,
      `colorize()` returns the plain text. This stops escape codes leaking into log files and CI
      logs.

#### P2.14 Smaller `colored` fixes (S) · [#71](https://github.com/masterPiece93/pyutils-generic/issues/71)

- [ ] `Palette.register` changes a global enum through `_member_map_`
      ([colored.py:221-251](../pyutils_generic/colored.py#L221-L251)). Prefer a separate
      `CustomStyles` registry, or document clearly that registration is process-global.
- [ ] `ForegroundHexANSI` and `ForegroundHslANSI` ([:142](../pyutils_generic/colored.py#L142)
      onwards) are copies of the RGB values. Replace them with helper functions:
      `rgb(r, g, b)`, `hex_color("#ff8800")`, `hsl(h, s, l)`, each with `bg=True`.
- [ ] Move the module-level demo/CLI (`main`, `_run_demo`) into `examples/` or
      `python -m pyutils_generic.colored`.

**P2 exit criteria:** every repro above is a passing test; `0.2.2` ships the non-breaking fixes;
breaking fixes are merged to `develop` behind deprecation warnings, ready for `0.3.0`.

---

## Phase 3: Core foundations (`0.3.0`)

These are what P4 and P5 build on. They also remove the duplication behind several P2 bugs.

### P3.1 One compiled type engine: `pyutils_generic/_types.py` (XL) · [#72](https://github.com/masterPiece93/pyutils-generic/issues/72)

**Problem:** `@strict`, `TypeCheck` and `JsonDictValidator` each check types their own way, which
is why they disagree on `bool`, unions, generics and subclasses.

**Design:**
```python
# private module, re-exported selectively
def compile_checker(hint: Any, *, strict_bool: bool = True) -> Callable[[Any], bool]: ...
def explain(value: Any, hint: Any, *, path: str = "$") -> list[ValidationError]: ...
def register(hint: Any, checker: Callable[[Any], bool]) -> None: ...   # replaces bare `registry` dict
```
- **Two paths for speed.** `compile_checker` returns a closure that only answers yes/no: no
  allocation, no messages. Only when it returns `False` do you call `explain()`, which re-walks
  the value to build detailed errors with paths. Valid inputs (the common case) stay fast.
- **Compile once, cache.** Use `functools.lru_cache` on hashable hints, with a fallback for
  unhashable `Annotated` metadata. Checkers are built recursively: `list[dict[str, int]]` becomes
  a closure over the `dict[str, int]` checker, so there's no `get_origin` call per value.
- **Supported forms:** everything in P2.6, plus `TypedDict` (required and optional keys), `Final`,
  `ClassVar` (skipped), and `Annotated[T, Check(...)]` metadata for constraints
  (`Annotated[int, Ge(0), Le(150)]`).
- **Extension points:** `CustomType.guard` (keep) and `register()` (keep `registry` as a
  deprecated alias).
- **Benchmarks:** add an engine benchmark next to the existing ones. Target: no slower than
  today's `_matches_type` on valid input.
- **Tests:** a property-based Hypothesis suite. Generate (hint, value) pairs and compare against a
  slow reference implementation; `explain(v, h) == []` iff `compile_checker(h)(v)`.

Then migrate the three consumers:
- [ ] `TypeCheck.__post_init__` uses compiled per-field checkers stored at class finalisation.
- [ ] `@strict` uses compiled per-parameter checkers.
- [ ] `JsonDictValidator` (P3.3) uses it for `expected_type`.

### P3.2 Error model: `pyutils_generic/errors.py` (M) · [#73](https://github.com/masterPiece93/pyutils-generic/issues/73)

```python
@dataclass(frozen=True, slots=True)
class ValidationError:
    path: str          # JSON Pointer ("/items/3/price") or "$.items[3].price"; pick one and use it everywhere
    code: str          # "type", "missing", "extra", "literal", "constraint", "custom"
    message: str
    expected: Any = None
    got: Any = None

class ValidationErrors(ValueError):     # raised when one or more errors are collected
    errors: tuple[ValidationError, ...]
    def to_list(self) -> list[dict]: ...
```
- [ ] Recommend **JSON Pointer (RFC 6901)** for `path`: it's a standard and works directly with
      Problem Details (P4.6) and JSON Patch (P4.7).
- [ ] With `>=3.11` you could use `ExceptionGroup`, but a plain exception carrying a tuple is
      simpler for API users. Keep that.
- [ ] Existing exceptions (`ArgumentTypeError`, `MissingFieldError`, `SchemaViolation`) gain an
      `.errors` attribute so callers can switch over gradually.

### P3.3 `schema` v2: collect every error, stay pure (L) · [#74](https://github.com/masterPiece93/pyutils-generic/issues/74)

- [ ] `JsonDictValidator.validate(payload, *, collect=True) -> dict`:
  - returns a new dict (P2.8)
  - with `collect=True` (new default), walks the whole payload and raises a single
    `SchemaViolation(ValidationErrors)` listing **every** problem with its path
  - `collect=False` keeps fail-fast behaviour for hot paths
- [ ] Keep the tuple spec format (`(required, type, default[, nested])`) for compatibility. Add an
      optional **declarative** form built on dataclasses/`TypedDict` + `Annotated` that compiles
      to the same internal representation. If you still want `FieldSpec`/`DictSchema` (P0.2),
      this is where they belong.
- [ ] Replace recursion with an explicit stack for deep payloads (avoids `RecursionError` on
      hostile input). Add a `max_depth` guard.
- [ ] Benchmarks: reuse `benchmarks/schema_json_dict_validator/` and compare against
      msgspec/pydantic as you already do. Publish the numbers honestly in the README.

### P3.4 Package layout and extras (S) · [#75](https://github.com/masterPiece93/pyutils-generic/issues/75)

Decide this now, before P4 adds modules:
```
pyutils_generic/
  _types.py            # P3.1 (private)
  errors.py            # P3.2
  typecheck.py  schema.py  immutables.py  colored.py
  deadline.py          # P4.1
  retry.py             # P4.2
  context.py           # P4.3
  idempotency/         # P4.4  (__init__, memory.py, redis.py, sql.py)
  messaging/           # P4.5  (worker.py, testing.py, adapters/gcp.py, adapters/sqs.py)
  http/problem.py      # P4.6
  patch.py             # P4.7
  events.py            # P4.8
```
- [ ] **The core stays dependency-free.** Backends go in extras:
      `pyutils-generic[redis]`, `[sql]`, `[gcp]`, `[sqs]`. Optional modules import their
      third-party dependency lazily and raise a helpful `ImportError` naming the extra.
- [ ] **Async:** every P4 primitive offers both sync and async (`call` / `acall`, a decorator that
      detects `inspect.iscoroutinefunction`). Settle this convention once and write it down in
      `CONTRIBUTING.md`.

**P3 exit criteria:** one type engine used everywhere; validation errors are structured and
collected; `0.3.0` released with migration notes for every breaking change from P2.

---

## Phase 4: New modules for services and pub/sub workers (`0.4.0` → `0.6.0`)

Recommended build order (each one builds on the ones before):

```
P4.1 deadline ─┬─> P4.2 retry ─┐
P4.3 context ──┼───────────────┼─> P4.5 worker runtime
P4.4 idempotency ──────────────┘
P4.6 problem details   (independent; uses P3.2)
P4.7 PATCH semantics   (independent; uses P3.1/P3.2)
P4.8 event versioning  (independent; pairs well with P4.5)
```
Suggested releases: `0.4.0` = P4.1 + P4.2 + P4.3 + P4.6 · `0.5.0` = P4.4 + P4.7 · `0.6.0` = P4.5 + P4.8.

Every module: design doc in the PR description → implementation → tests → a doc page in
`docs/` → an example in `examples/`.

### P4.1 Deadline propagation: `deadline.py` (M) · [#76](https://github.com/masterPiece93/pyutils-generic/issues/76)

**Problem:** timeouts stack up. A handler with a 2 s SLA calls a client that retries 3× with a
5 s timeout each. gRPC solves this with deadlines; Python HTTP and DB code mostly doesn't.

**API sketch:**
```python
with deadline(2.0):                      # sets a contextvar; nesting keeps the *earlier* deadline
    remaining()                          # float seconds, or None when there's no deadline
    timeout_for(5.0)                     # min(5.0, remaining()) for passing to clients
    check()                              # raises DeadlineExceeded when expired

async with deadline(2.0): ...            # same thing for async; cancels the task on expiry (opt-in)

headers = to_headers()                   # {"X-Request-Timeout-Ms": "1834"}
with from_headers(request.headers): ...  # resume on the next hop
```
**Design notes:**
- Use `time.monotonic()` internally. Monotonic clocks **can't be compared across processes**, so
  propagate the *remaining duration* across hops, never an absolute timestamp.
- Subtract a configurable safety margin when propagating, to account for network time.
- Inject the clock for tests (`deadline(2.0, clock=fake)`).
- Asyncio: `asyncio.timeout()` on 3.11+, `asyncio.wait_for` on 3.10.

**Tests:** nesting takes the minimum; thread pools (needs P4.3's context-aware executor); asyncio
tasks inherit it; header round-trip; fake clock.

### P4.2 Retry policy: `retry.py` (M) · [#77](https://github.com/masterPiece93/pyutils-generic/issues/77)

**Problem:** `tenacity` is good but per-call and unaware of deadlines. Services want *one* policy
object shared by HTTP clients and consumers, with explicit exception classification.

**API sketch:**
```python
policy = RetryPolicy(
    max_attempts=5,
    backoff=Exponential(base=0.1, cap=10.0, jitter="full"),   # AWS "full jitter"
    retry_on=(ConnectionError, TimeoutError, Retryable),
    give_up_on=(Poison, ValueError),
    respect_deadline=True,         # stop when the P4.1 budget can't fit the next attempt
    respect_retry_after=True,      # honour Retry-After from an exception attribute
    on_retry=lambda attempt, exc, delay: log.warning(...),
)

policy.call(fn, *args)             # sync
await policy.acall(afn, *args)     # async
@policy                            # decorator; detects sync vs async
def fetch(): ...
```
**Design notes:**
- Shared exceptions `Retryable(delay: float | None = None)` and `Poison` live in `errors.py` and
  are reused by P4.5.
- Backoff strategies as small classes: `Constant`, `Linear`, `Exponential`, `DecorrelatedJitter`.
- Seedable RNG for deterministic tests.
- Hooks rather than built-in logging or metrics.
- Optional later: `CircuitBreaker` and token-bucket `RateLimiter` in the same module, using the
  same policy style.

**Tests:** exact delay sequences with a seeded RNG and fake sleep; deadline stops retries early;
`give_up_on` wins over `retry_on`; async cancellation isn't retried.

### P4.3 Context propagation: `context.py` (M) · [#78](https://github.com/masterPiece93/pyutils-generic/issues/78)

**Problem:** request and correlation IDs live in `contextvars`, which **don't flow into
`ThreadPoolExecutor`** automatically or across a pub/sub hop. OpenTelemetry solves this, but it's
heavy for small services.

**API sketch:**
```python
with bind(request_id="abc", tenant="t1"): ...       # layered contextvar map
current() -> Mapping[str, str]

ContextThreadPoolExecutor(...)    # submit() wraps the call in contextvars.copy_context().run

inject(carrier: dict)             # into HTTP headers or message attributes
with extract(carrier): ...        # on the receiving side

logging.getLogger().addFilter(ContextLogFilter())   # adds the context fields to every LogRecord
```
**Design notes:**
- Use a configurable key prefix for carriers (`x-ctx-`).
- Optionally read and write W3C `traceparent` so it works alongside OpenTelemetry instead of
  competing with it.
- Carriers must stay strings only, because pub/sub attributes are string maps.

**Tests:** thread pool propagation; asyncio `create_task` propagation (inherited by default:
test it); `inject` → `extract` round-trip; the log filter adds fields.

### P4.4 Idempotency: `idempotency/` (L) · [#79](https://github.com/masterPiece93/pyutils-generic/issues/79)

**Problem:** at-least-once delivery and client retries cause duplicate processing. Teams hand-roll
dedupe tables and get the concurrent in-flight duplicate case wrong.

**API sketch:**
```python
store = RedisIdempotencyStore(redis_client, prefix="idem:")    # or MemoryStore() / SqlStore(engine)

@idempotent(
    key=lambda msg: msg.attributes["event_id"],
    store=store,
    ttl=timedelta(hours=24),             # how long a completed result is remembered
    lease=timedelta(seconds=30),         # how long an in-flight claim lasts before others can take it
    fingerprint=lambda msg: msg.data,    # same key with a different payload is an error
    on_in_flight="raise",                # "raise" (→ Retryable / HTTP 409) | "wait"
)
def handle(msg): ...
```
**State machine per key:**
```
(absent) ──claim (atomic set-if-absent)──> IN_PROGRESS(owner, lease_until, fingerprint)
IN_PROGRESS ──success──> COMPLETED(result, fingerprint)    # stored for ttl
IN_PROGRESS ──failure──> (absent)                           # retry allowed; configurable
IN_PROGRESS ──lease expired──> claimable by another worker  # crash recovery
COMPLETED ──same key, same fingerprint──> return stored result
COMPLETED ──same key, different fingerprint──> IdempotencyKeyReused (HTTP 422)
```
**Design notes:**
- Atomic claims:
  - Redis: `SET key val NX PX <lease>`, plus a Lua script for compare-and-set on completion
    (owner check).
  - SQL: `INSERT … ON CONFLICT DO NOTHING`, then `UPDATE … WHERE owner = :me`.
- Results must be serialisable. Default to JSON, with a pluggable `serializer=`.
- Store protocol: `claim`, `complete`, `release`, `get`. `MemoryStore` is for tests and single
  processes.
- Study prior art: Stripe's idempotency-key behaviour and AWS Lambda Powertools' idempotency
  utility (it's Lambda-specific; yours is framework-agnostic).

**Tests:** two threads/tasks racing on one key (exactly one runs); lease expiry hands over to a
second worker; fingerprint mismatch; failure releases the key; the store protocol test suite runs
against every backend (Redis and SQL via testcontainers or fakeredis/sqlite, marked as
integration tests).

### P4.5 Broker-agnostic worker runtime: `messaging/` (XL, split into PRs) · [#80](https://github.com/masterPiece93/pyutils-generic/issues/80)

**Problem:** every GCP Pub/Sub, SQS or Kafka worker reimplements the same loop: concurrency
limits, retry vs poison classification, dead-letter routing, keeping messages leased during long
work, and graceful SIGTERM drain.

**API sketch:**
```python
class Message(Protocol):
    id: str
    data: bytes
    attributes: Mapping[str, str]
    delivery_attempt: int | None
    def ack(self) -> None | Awaitable[None]: ...
    def nack(self, delay: float | None = None) -> None | Awaitable[None]: ...

class Source(Protocol):              # adapter boundary
    def receive(self) -> AsyncIterator[Message]: ...
    async def extend_lease(self, msg: Message, seconds: float) -> None: ...
    async def close(self) -> None: ...

worker = Worker(
    handler=handle,                  # sync (run in executor) or async
    source=SqsSource(queue_url),
    concurrency=16,
    retry=RetryPolicy(...),          # in-process retries before nack
    max_deliveries=5,                # then dead-letter
    dead_letter=SqsSink(dlq_url),    # for brokers without native DLQ
    idempotency=IdempotencyConfig(...),
    shutdown_timeout=30.0,
)
worker.run()                         # installs SIGTERM/SIGINT handlers, drains in-flight work, exits
```
**Behaviour:**
- Handler returns → `ack`. `Retryable(delay)` → `nack(delay)`. `Poison` or `max_deliveries`
  exceeded → dead-letter then `ack`. Any other exception → the policy decides (default
  `Retryable`).
- Every message runs inside `extract(msg.attributes)` (P4.3) and an optional `deadline` (P4.1).
- Lease extension: a background heartbeat while the handler runs. **Check each broker:**
  - **GCP Pub/Sub:** the official streaming-pull client already manages leases. Don't duplicate
    it; the adapter only maps ack/nack and `delivery_attempt`.
  - **SQS:** needs a `ChangeMessageVisibility` heartbeat. That's the adapter's job.
  - **Kafka:** no per-message ack. Commit offsets in order and watch `max.poll.interval.ms`
    (pause/resume). Hardest adapter, so do it last.

**Split into PRs:**
1. Core `Worker` + `Message`/`Source` protocols + `InMemorySource` (`messaging/testing.py`), fully
   tested with no broker.
2. Graceful shutdown + signal handling + concurrency limits.
3. DLQ + `max_deliveries` + retry integration.
4. `[gcp]` adapter. 5. `[sqs]` adapter. 6. (optional) `[kafka]` adapter.

**Tests:** all core behaviour against `InMemorySource`, including SIGTERM during in-flight work
(nothing lost, nothing acked twice). Broker adapters get integration tests with emulators (the
Pub/Sub emulator, LocalStack for SQS), marked so they don't run by default.

### P4.6 RFC 9457 Problem Details: `http/problem.py` (S) · [#81](https://github.com/masterPiece93/pyutils-generic/issues/81)

**Problem:** every service invents its own error JSON.

```python
class Problem(Exception):
    def __init__(self, status: int, title: str, *, type: str = "about:blank",
                 detail: str | None = None, instance: str | None = None, **extensions): ...
    def to_dict(self) -> dict: ...
    media_type = "application/problem+json"

class ValidationProblem(Problem):    # status 422, extension "errors": [ValidationError.to_dict(), ...]
    @classmethod
    def from_errors(cls, errors: ValidationErrors) -> "ValidationProblem": ...

NotFound, Conflict, TooManyRequests(retry_after=...), ...   # thin subclasses
```
- [ ] No framework dependency. Put 10-line handler recipes for FastAPI, Flask and Django in the
      docs instead.
- [ ] `TooManyRequests.retry_after` is read by `RetryPolicy(respect_retry_after=True)` (P4.2) on
      the client side.

### P4.7 PATCH semantics: `patch.py` (M) · [#82](https://github.com/masterPiece93/pyutils-generic/issues/82)

**Problem:** for PATCH requests, "field not sent" (leave it alone) and "field sent as null"
(clear it) mean different things, and most validators make that awkward.

```python
UNSET: Final = _Unset()              # singleton, falsy, repr "UNSET", pickles to itself

@dataclass
class UserPatch(TypeCheck):
    name: str | UnsetType = UNSET
    nickname: str | None | UnsetType = UNSET      # null allowed → clears the field

changes = present_fields(patch)      # only the fields the client actually sent
apply_merge_patch(target: dict, patch: dict) -> dict     # RFC 7396 exactly
```
- [ ] RFC 7396 rules: `null` deletes, objects merge recursively, arrays and scalars replace. Test
      against the RFC's own examples (Appendix A).
- [ ] `null` for a non-`Optional` field is a validation error (with a path, via P3.2).
- [ ] Optional later: RFC 6902 JSON Patch (`add/remove/replace/move/copy/test`) using the JSON
      Pointer helpers from P3.2.

### P4.8 Event schema versioning: `events.py` (L) · [#83](https://github.com/masterPiece93/pyutils-generic/issues/83)

**Problem:** old-format messages stay in queues and DLQs after the schema changes. pydantic and
msgspec validate *shape* but don't handle *versions*.

```python
@event("order.created", version=3)
@dataclass(frozen=True)
class OrderCreated(TypeCheck):
    order_id: str
    amount_minor: int
    currency: str

@upcaster("order.created", from_version=1)        # v1 → v2
def _(data: dict) -> dict: return {**data, "currency": "USD"}

@upcaster("order.created", from_version=2)        # v2 → v3
def _(data: dict) -> dict:
    d = dict(data); d["amount_minor"] = round(d.pop("amount") * 100); return d

envelope = encode(OrderCreated(...))   # {"type": "order.created", "version": 3, "data": {...}}
obj = decode(envelope)                 # applies v1→v2→v3 as needed, then validates into OrderCreated
registry.check()                       # call at startup: fails if any upcaster in a chain is missing
```
- [ ] Upcasters are pure `dict → dict` functions. Never downcast implicitly.
- [ ] An unknown `type` or a future `version` raises a clear error. A worker can then treat that
      as `Retryable` during a rolling deploy.
- [ ] Pairs with P4.5: `Worker(handler=..., decoder=registry.decode)`.

**P4 exit criteria (per release):** module documented with an example; integration tests for
every backend in the extras; README "What's New" lists only shipped APIs (enforced by P1.5).

---

## Phase 5: Better versions of solved problems + cleanup (`0.4.0` → `1.0.0`)

### P5.1 `freeze()` / `thaw()` replaces `imdict` and `ReadOnlyDictWrapper` (M) · [#84](https://github.com/masterPiece93/pyutils-generic/issues/84)

```python
cfg = freeze({"db": {"hosts": ["a", "b"]}, "flags": {"x"}})
# dict → FrozenMap (Mapping, hashed by value), list → tuple, set → frozenset, recursively
cfg["db"]["hosts"]       # ('a', 'b')
hash(cfg)                # works (all leaves hashable)
thaw(cfg)                # back to plain dict/list/set
```
- [ ] `FrozenMap`: `Mapping` subclass with `__slots__`, cached value-based hash, `__or__`
      returning a new `FrozenMap`, plus pickle, copy and repr support.
- [ ] Dataclasses: `freeze()` on a dataclass instance → `dataclasses.replace` with frozen fields,
      or a clear error if the class isn't `frozen=True`.
- [ ] Deprecate `imdict` and `ReadOnlyDictWrapper`, pointing at `freeze()`. Remove them in `1.0`.

### P5.2 Position `@strict` as boundary validation (S) · [#85](https://github.com/masterPiece93/pyutils-generic/issues/85)

Competing with `beartype` on speed or with `typeguard` on coverage isn't worth it. Instead:
- [ ] Document `@strict` as "validate inputs at public entry points (service handlers, SDK
      methods)", sharing the P3.1 engine and producing the P3.2 errors.
- [ ] Add a global switch (`PYUTILS_STRICT=0` env var / `strict.disable()`) to skip the checks in
      production when wanted.

### P5.3 `colored` → development log formatter (M), or drop it · [#86](https://github.com/masterPiece93/pyutils-generic/issues/86)

`colored` is off-mission for an API/service toolkit, and rich/colorama already cover terminal
styling. Two options:
- **(a) Recommended:** keep the small core (P2.12–P2.14) and add `ColorFormatter(logging.Formatter)`:
  level-coloured, key=value context fields (from P4.3), respects `NO_COLOR`. That's something
  service developers actually use day to day.
- **(b)** Deprecate `colored` in `0.5.0` and remove it in `1.0`.

### P5.4 Deprecation removals before `1.0` (S) · [#87](https://github.com/masterPiece93/pyutils-generic/issues/87)

| API | Deprecated in | Removed in | Replacement |
|---|---|---|---|
| `ReadOnlyMeta` | 0.2.0 (fixed in P2.1) | 0.5.0 | `make_enforcer_meta()` |
| `elf` | 0.2.1 (P0.6) | 0.5.0 | `functools.partial` |
| `__all_builtin_types__` | 0.2.1 | 0.5.0 | — |
| `registry` dict | 0.3.0 | 1.0.0 | `register()` |
| `CoersionError` | 0.2.2 | 1.0.0 | `CoercionError` |
| `schema` callable `logger(msg, level=)` | 0.2.2 | 0.4.0 | `logging.Logger` |
| `validate(..., inplace=True)` default | 0.2.2 | 0.3.0 (default flips) | return value |
| `cprint(...).style(...)` | 0.3.0 | 0.5.0 | `cprint(..., style=...)` |
| `imdict`, `ReadOnlyDictWrapper` | 0.4.0 | 1.0.0 | `freeze()` |

- [ ] Every deprecation uses `warnings.warn(..., DeprecationWarning, stacklevel=2)` and names the
      removal version.
- [ ] Test suite runs with `-W error::DeprecationWarning` for the package's own code, so internal
      code never uses deprecated paths.

### P5.5 `1.0.0` readiness checklist · [#88](https://github.com/masterPiece93/pyutils-generic/issues/88)

- [ ] Public API frozen and documented (every name in `__all__` has a docs entry).
- [ ] mypy strict with zero ignores in the public API.
- [x] Coverage: 100 % line + branch coverage enforced in CI since Phase 0 (keep it there).
- [ ] Benchmarks published for the type engine, schema and freeze.
- [ ] Development Status classifier → `5 - Production/Stable`.

---

## Appendix A: Reproduce all P2 bugs on `develop` @ `b308ebd`

Save as a scratch file and run with the project venv. Each line should print the "today" result
described in P2. After the fixes, turn each one into a test asserting the corrected behaviour.

```python
import copy, dataclasses, warnings
from typing import Literal, Optional, Sequence
from pyutils_generic import __version__
from pyutils_generic.immutables import ReadOnlyMeta, imdict, ReadOnlyDictWrapper, make_enforcer_meta
from pyutils_generic.typecheck import strict, TypeCheck
from pyutils_generic.schema import JsonDictValidator

def t(label, fn):
    try: print(f"{label:45} -> {fn()!r}")
    except Exception as e: print(f"{label:45} -> RAISES {type(e).__name__}: {str(e)[:70]!r}")

warnings.simplefilter("ignore")
print("__version__", __version__)                                     # P0.3: 0.1.0

class X(metaclass=ReadOnlyMeta): A = 1
t("P2.1 ReadOnlyMeta yields a class", lambda: isinstance(X, type))      # False

d = imdict(a=1)
def ior():
    global d; d |= {"b": 2}; return d
t("P2.2 imdict |= mutates", ior)
a, b = imdict(x=1), imdict(x=1)
t("P2.2 imdict eq/hash", lambda: (a == b, hash(a) == hash(b)))           # (True, False)
t("P2.2 copy.copy(imdict)", lambda: copy.copy(a))                       # RAISES

r = ReadOnlyDictWrapper({"a": [1]}); r["a"].append(2)
t("P2.3 wrapper nested mutation", lambda: dict(r))                      # {'a': [1, 2]}

@strict
def f(x: list[int]) -> None: return None
t("P2.4 strict list[int]", lambda: f([1]))                              # RAISES
@strict
def g(x: Optional[int] = None) -> None: return None
t("P2.4 strict Optional[int]", lambda: g(1))                            # RAISES
@strict
def h(x: float) -> None: return None
t("P2.4 strict float <- int", lambda: h(1))                             # RAISES

class MyErr(TypeError):
    def __init__(self, field, value, vname, reason): super().__init__(f"{field}: {reason}")
@dataclasses.dataclass(frozen=True)
class V(TypeCheck):
    age: int
    validator_exception = MyErr
    @staticmethod
    def age_validator(v): return (v > 0, "must be positive")
t("P2.5 TypeError-subclass handler", lambda: V(-1))                     # wrong TypeError

@dataclasses.dataclass(frozen=True)
class L(TypeCheck): mode: Literal["a", "b"]
t("P2.6 Literal", lambda: L("a"))                                       # RAISES
@dataclasses.dataclass(frozen=True)
class S(TypeCheck): items: Sequence[int]
t("P2.6 Sequence[int]", lambda: S([1]))                                 # RAISES

class Base:
    @staticmethod
    def run(): pass
M = make_enforcer_meta(required_instance_methods=("run",))
def mk():
    class C(Base, metaclass=M): pass
    return "accepted"
t("P0.1 inherited staticmethod accepted", mk)                           # accepted (wrong)

class Val(JsonDictValidator):
    VALIDATION_SPECIFICATION = {"n": (True, int, ...), "tag": (False, str, "x")}
    def validate(self, p, **kw): return super().validate(p, **kw)
p = {"n": True}
t("P2.8/P2.9 bool-as-int + mutation", lambda: (Val().validate(p), p))   # (None, {'n': True, 'tag': 'x'})
```

## Appendix B: Git state at the time of writing

- `develop` (`b308ebd`) has the same content as `origin/main` (`d13884b`, release PR #44).
  Your **local** `main` is stale, 10 commits behind `origin/main`; run `git switch main && git pull`.
- `feat/I37-schema-enhancements` and `feat/I41-typecheck-validator-enhancements` are fully merged.
- `feat/I38-class-enforcer-utility` has **4 unpushed, unmerged commits** (see P0.1). Cherry-pick,
  don't merge. *Update:* applied with `git cherry-pick -n` on `fix/phase-0-release-hygiene`; the local branch can be deleted once that work is merged.
- The `v0.2.0` tag (the published GitHub Release) contains neither `enforce_class` nor
  `ReadOnlyClassAttr`, so the 0.2.0 docs promised APIs that were not shipped. No yank is needed:
  0.2.0 works, its docs were just wrong. `0.2.1` adds the APIs and corrects the docs.
