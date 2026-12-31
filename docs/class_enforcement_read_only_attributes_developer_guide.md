# Class enforcement & read-only attributes

`pyutils_generic.immutables` has three complementary tools for enforcing class contracts and
protecting class attributes:

* **`ReadOnlyClassAttr`**: a data descriptor that makes a single attribute read-only on
  instances, and on the class too when combined with one of the two below.
* **`make_enforcer_meta(...)`**: builds a metaclass (`type` or `abc.ABCMeta`) that enforces
  required instance methods and locks class attributes. Best for a family of classes that
  share the same rules.
* **`@enforce_class(...)`**: the same rules applied to one class through a decorator, without
  declaring a metaclass.

The implementation is in
[`pyutils_generic/immutables.py`](../pyutils_generic/immutables.py) and the tests in
[`pyutils_generic/tests/test_enforcer.py`](../pyutils_generic/tests/test_enforcer.py).

## Quick comparison

| Tool | Best for | Blocks `Cls.X = ...` | Blocks `obj.X = ...` | Blocks `del Cls.X` | Metaclass conflicts |
|---|---|---|---|---|---|
| `ReadOnlyClassAttr` | Individual constants, visible inline | Only with one of the two below | Yes | Only with one of the two below | None |
| `make_enforcer_meta` | Families of classes with shared rules | Yes | Only for `ReadOnlyClassAttr` | Yes (`block_delete`) | Normal metaclass rules apply |
| `enforce_class` | A single class, or one that already has a metaclass | Yes | Only for `ReadOnlyClassAttr` | Yes (`block_delete`) | None (extends the existing metaclass) |

## 1. `ReadOnlyClassAttr`

```python
from pyutils_generic.immutables import ReadOnlyClassAttr


class RateLimiterConfig:
    MAX_REQUESTS = ReadOnlyClassAttr(100)
    WINDOW_SECONDS = ReadOnlyClassAttr(60)


cfg = RateLimiterConfig()
assert RateLimiterConfig.MAX_REQUESTS == 100
assert cfg.WINDOW_SECONDS == 60

try:
    cfg.MAX_REQUESTS = 200
except AttributeError as exc:
    print(exc)  # 'MAX_REQUESTS' is read-only.
```

Because it defines `__set__` and `__delete__`, Python treats it as a *data descriptor*:
assigning on an instance raises instead of creating an instance attribute that shadows the class
value.

Limitations:

* On its own it does **not** block `RateLimiterConfig.MAX_REQUESTS = 200`. Assigning on the
  class goes through the metaclass, not the descriptor. Combine it with `make_enforcer_meta` or
  `enforce_class` for that.
* It prevents re-binding, not mutation. Store immutable values (`tuple`, `frozenset`,
  `types.MappingProxyType`) when the contents must not change either.

**When to use it:** when you want instance writes blocked too, or want the read-only intent
visible on the line that defines the constant. If you only need class-level protection,
`read_only_vars=(...)` plus a `typing.Final` annotation is enough.

## 2. `make_enforcer_meta(...)`

```python
from typing import Any
from pyutils_generic.immutables import ReadOnlyClassAttr, make_enforcer_meta

HandlerMeta = make_enforcer_meta(
    name="HandlerMeta",
    required_instance_methods=("handle",),
    read_only_vars=(),  # lock nothing by name; ReadOnlyClassAttr attributes are still locked
)


class JobHandler(metaclass=HandlerMeta):
    QUEUE_NAME = ReadOnlyClassAttr("default")
    retries = 2

    def handle(self, payload: dict[str, Any]) -> None:
        pass


JobHandler.retries = 3  # allowed
try:
    JobHandler.QUEUE_NAME = "other"
except AttributeError as exc:
    print(exc)
```

| Parameter | Default | Meaning |
|---|---|---|
| `name` | `"EnforcedMeta"` | Name of the generated metaclass |
| `use_abc` | `False` | Base it on `abc.ABCMeta` instead of `type` |
| `required_instance_methods` | `()` | Names that must be regular instance methods. Static methods, class methods, properties and non-callables are rejected, whether defined on the class or inherited |
| `read_only_vars` | `None` | `None` locks every non-dunder name in the class body (methods included). An iterable locks only those names |
| `allow_inherited_methods` | `True` | Whether an inherited method satisfies the requirement |
| `block_delete` | `True` | Whether `del Cls.NAME` is blocked for locked names |

**Inheritance rules**

* A subclass inherits its parents' locks: with `read_only_vars=None`, `Child.LIMIT = ...`
  raises if `Parent` locked `LIMIT`.
* A subclass may still **redefine** a locked name in its own class body. Only assignment and
  deletion after the class is created are blocked.
* `ReadOnlyClassAttr` attributes inherited from a base class are locked too.
* Requirements are checked **before** the class is created, so a rejected class never triggers
  its parents' `__init_subclass__` hooks.

## 3. `@enforce_class(...)`

```python
from pyutils_generic.immutables import ReadOnlyClassAttr, enforce_class


@enforce_class(required_instance_methods=("validate",))
class PaymentValidator:
    MAX_AMOUNT = ReadOnlyClassAttr(10_000)
    SUPPORTED_CURRENCIES = ReadOnlyClassAttr(("USD", "EUR", "INR"))
    FEE_PERCENT = 2  # plain constant: locked because read_only_vars=None

    def validate(self, amount: int, currency: str) -> bool:
        return currency in self.SUPPORTED_CURRENCIES and 0 < amount <= self.MAX_AMOUNT
```

Parameters are the same as `make_enforcer_meta`, except `name` and `use_abc`, which don't
apply. The one difference: with `read_only_vars=None` it locks every non-dunder,
**non-callable** name, so methods stay patchable.

**How it works.** Python can't change the metaclass of an existing class, so the decorator
creates a subclass of the class's current metaclass (`<Meta>Guarded`) and rebuilds the class
with it. Methods that refer to the original class (zero-argument `super()`, or closures such as
a frozen dataclass's generated `__setattr__`) are re-pointed at the rebuilt class. Classes with
`__slots__` and ABC bases are supported.

**Caveats**

1. **It returns a new class object.** Don't keep references to the undecorated class. If a
   parent's `__init_subclass__` registers subclasses, it runs for both the original and the
   rebuilt class.
2. **Apply it as the outermost decorator**, for example above `@dataclass`, so it sees the
   finished class.
3. Subclasses of a decorated class inherit its locks. A subclass's own new attributes are not
   locked unless the subclass is decorated too.

## Best practices

* **Pair runtime locks with static typing.** Annotate constants with `typing.Final` so mypy and
  pyright catch reassignment before the code runs.
* **Keep instance state separate.** Locks protect class attributes. Instance attributes
  (`self.x = ...`) behave normally unless the name is a `ReadOnlyClassAttr`.
* **Prefer `make_enforcer_meta` for hierarchies** you control, and `enforce_class` for one-off
  classes or classes that already have a metaclass.
