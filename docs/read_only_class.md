# Read Only Class

The older `ReadOnlyMeta` was supporting this fucntionality. But a similar ( rather better ) results can be aechieved by using `make_enforcer_meta` factory method .

### Utilising `immutables.make_enforcer_meta` in place of `immutables.ReadOnlyMeta`

`make_enforcer_meta` already defaults `required_instance_methods=()` and `read_only_vars=None`, which locks all initial non-dunder attributes defined on the class at creation time. However, `ReadOnlyMeta` checks `if name in cls.__dict__:` dynamically inside `__setattr__`, whereas `make_enforcer_meta` snapshots `_locked_attrs` during `__new__`.

**Using `make_enforcer_meta` Directly**

```python
ReadOnlyMeta = make_enforcer_meta(
    name="ReadOnlyMeta",
    required_instance_methods=(),
    read_only_vars=None,  # Locks all initial class attrs defined in the class body
)


class Xyz(metaclass=ReadOnlyMeta):
    LIMIT = 10

    def run(self) -> int:
        return self.LIMIT


# Xyz.LIMIT = 20 -> raises AttributeError
```
**Yes, with one subtle difference in how new attributes added *after* class creation are handled.**

`make_enforcer_meta` already defaults `required_instance_methods=()` and `read_only_vars=None`, which locks all initial non-dunder attributes defined on the class at creation time. However, `ReadOnlyMeta` checks `if name in cls.__dict__:` dynamically inside `__setattr__`, whereas `make_enforcer_meta` snapshots `_locked_attrs` during `__new__`.

### Using `make_enforcer_meta` Directly

```python
ReadOnlyMeta = make_enforcer_meta(
    name="ReadOnlyMeta",
    required_instance_methods=(),
    read_only_vars=None,  # Locks all initial class attrs defined in the class body
)


class Xyz(metaclass=ReadOnlyMeta):
    LIMIT = 10

    def run(self) -> int:
        return self.LIMIT


# Xyz.LIMIT = 20 -> raises AttributeError

```

- **Key Differences to Watch For**

    * **Adding brand-new attributes later:** In `ReadOnlyMeta`, if you later execute `Xyz.NEW_VAR = 5`, `NEW_VAR` enters `Xyz.__dict__`—and if you assign to `Xyz.NEW_VAR` a *second* time (`Xyz.NEW_VAR = 6`), `ReadOnlyMeta` will block the second write. In `make_enforcer_meta`, `NEW_VAR` was not in `_locked_attrs` at class creation time, so it stays mutable unless explicitly listed in `read_only_vars`.
    * **Methods are also locked by default:** Because `make_enforcer_meta` includes non-dunder items from `dct` when `read_only_vars=None`, monkey-patching a method like `Xyz.run = ...` is also blocked unless you pass explicit variable names via `read_only_vars=("LIMIT",)`.
    * **Bug in your `ReadOnlyMeta` snippet:** Your `ReadOnlyMeta` inherits from `object` instead of `type` (`class ReadOnlyMeta(type):`). Without inheriting from `type`, Python raises a `TypeError` when you use `metaclass=ReadOnlyMeta`.