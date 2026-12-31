# Read-only classes: migrating from `ReadOnlyMeta` to `make_enforcer_meta`

`ReadOnlyMeta` is deprecated. Use `make_enforcer_meta()` (or the `@enforce_class` decorator)
instead. It covers the same use case and adds required-method checks, ABC support and
`ReadOnlyClassAttr` detection.

> `ReadOnlyMeta` does not currently work as a metaclass: it doesn't inherit from `type`, so
> `class X(metaclass=ReadOnlyMeta)` produces an instance rather than a class. This is tracked
> in [#58](https://github.com/masterPiece93/pyutils-generic/issues/58).

## Drop-in replacement

```python
from pyutils_generic.immutables import make_enforcer_meta

ReadOnly = make_enforcer_meta(name="ReadOnly")  # read_only_vars=None: lock every name in the class body


class Settings(metaclass=ReadOnly):
    LIMIT = 10

    def run(self) -> int:
        return self.LIMIT


try:
    Settings.LIMIT = 20
except AttributeError as exc:
    print(exc)  # Cannot modify read-only attribute 'LIMIT' on 'Settings'.
```

If the class already has a metaclass (for example it derives from `abc.ABC`), use the decorator:

```python
import abc
from pyutils_generic.immutables import enforce_class


class Base(abc.ABC):
    @abc.abstractmethod
    def run(self) -> int: ...


@enforce_class()
class Settings(Base):
    LIMIT = 10

    def run(self) -> int:
        return self.LIMIT
```

## Behaviour differences

| | `ReadOnlyMeta` (intended behaviour) | `make_enforcer_meta()` |
|---|---|---|
| What is locked | Any name already in the class `__dict__`, checked at assignment time | Names defined in the class body, recorded when the class is created (or only `read_only_vars`, if given) |
| Names added after creation | Locked from their second assignment onwards | Stay mutable unless listed in `read_only_vars` |
| Methods | Locked | Locked by default; pass `read_only_vars=("LIMIT", ...)` to lock only specific names |
| Subclasses | Locks the subclass's own `__dict__` | Inherit the parent's locks; may redefine a name in their own class body |
| `del Cls.NAME` | Allowed | Blocked (`block_delete=False` to allow) |
| Instance writes (`obj.NAME = ...`) | Allowed (creates an instance attribute) | Allowed, unless the attribute is a `ReadOnlyClassAttr` |

To lock only specific constants and leave everything else mutable:

```python
from pyutils_generic.immutables import make_enforcer_meta

ConstantsMeta = make_enforcer_meta(name="ConstantsMeta", read_only_vars=("LIMIT", "TIMEOUT"))


class Settings(metaclass=ConstantsMeta):
    LIMIT = 10
    TIMEOUT = 5.0
    retries = 3  # still mutable


Settings.retries = 5
```

For more detail, see the
[class enforcement guide](class_enforcement_read_only_attributes_developer_guide.md).
