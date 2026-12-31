import warnings
import weakref
import collections
import copy
import abc
from typing import Any, Callable, Iterable, Generic, TypeVar


__all__ = [
    'ReadOnlyDictWrapper',
    'imdict',
    'ReadOnlyMeta',
    'make_enforcer_meta',
    'enforce_class',
    'ReadOnlyClassAttr'
]


class ReadOnlyDictWrapper(collections.abc.Mapping):
    """Wraps a dict
    Provides Read-Only Functionalities
    """

    def __init__(self, data: dict):
        if not isinstance(data, dict):
            raise Exception(f"{dict} expected . Got {type(data)}")
        self._data = copy.deepcopy(data)

    def __getitem__(self, key):
        return self._data[key]

    def __len__(self):
        return len(self._data)

    def __iter__(self):
        return iter(self._data)

    def __str__(self):
        return str(self._data)


class imdict(dict):
    """Dict implementation.
    Blocks Mutable Operations
    """

    def __hash__(self):
        return id(self)

    def _immutable(self, *args, **kws):
        raise TypeError("object is immutable")

    __setitem__ = _immutable
    __delitem__ = _immutable
    clear = _immutable
    update = _immutable
    setdefault = _immutable
    pop = _immutable
    popitem = _immutable


class ReadOnlyMeta:
    """
    Abstract Base for ReadOnly Classes

    Prohibits the modification of class
        varibales .
    
    Usage:
        class Xyz(metaclass=ReadOnlyMeta):
            ...
    """
    def __setattr__(cls, name, value):
        if name in cls.__dict__:
            raise AttributeError(f"Cannot modify constant '{name}' on ReadOnly Class {cls.__qualname__}")
        super().__setattr__(name, value)

    def __init__(self, *args, **kwargs):
        warnings.warn(
            "ReadOnlyMeta is deprecated and will be removed in future versions; use make_enforcer_meta instead.",
            category=DeprecationWarning,
            stacklevel=2,
        )

V = TypeVar("V")

T = TypeVar("T", bound=type)

_MISSING: Any = object()

# Attributes a metaclass creates for every class it builds; never copied or locked.
_METACLASS_MANAGED = frozenset({"_abc_impl"})


class ReadOnlyClassAttr(Generic[V]):
    """
    Data descriptor for read-only class attributes.

    Blocks instance-level writes and deletes (``obj.ATTR = ...``, ``del obj.ATTR``).
    Class-level writes (``Cls.ATTR = ...``) go through the metaclass, so pair it with
    :func:`make_enforcer_meta` or :func:`enforce_class` to block those as well; both detect
    ``ReadOnlyClassAttr`` automatically, including on base classes.

    It prevents re-binding, not mutation: store immutable values (``tuple``,
    ``frozenset``, ``types.MappingProxyType``) for full immutability.
    """
    def __init__(self, value: V) -> None:
        self._value = value
        self._name = ""

    def __set_name__(self, owner: type, name: str) -> None:
        self._name = name

    def __get__(self, instance: Any, owner: type | None = None) -> V:
        return self._value

    def __set__(self, instance: Any, value: V) -> None:
        raise AttributeError(f"'{self._name}' is read-only.")

    def __delete__(self, instance: Any) -> None:
        raise AttributeError(f"Cannot delete read-only attribute '{self._name}'.")

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self._value!r})"


def _is_instance_method(raw: Any) -> bool:
    """True for a plain callable class attribute (not a static/class method, not a property)."""
    return not isinstance(raw, (staticmethod, classmethod)) and callable(raw)


def _lookup_in_mro(mro: Iterable[type], name: str) -> Any:
    """Return the raw (unbound, undecorated) attribute ``name`` from the first class in ``mro``."""
    for klass in mro:
        if name in klass.__dict__:
            return klass.__dict__[name]
    return _MISSING


def _bases_mro(bases: tuple[type, ...]) -> Iterable[type]:
    """Approximate the MRO of a class that does not exist yet (each base's MRO, in order).

    Used to validate before the class is created, so parents' ``__init_subclass__`` hooks
    do not run for a class that is about to be rejected.
    """
    for base in bases:
        yield from base.__mro__


def _check_required_methods(
    cls_name: str,
    own: dict[str, Any],
    inherited_mro: Iterable[type],
    required: tuple[str, ...],
    allow_inherited: bool,
) -> None:
    inherited_mro = tuple(inherited_mro)
    for method_name in required:
        if method_name in own:
            if not _is_instance_method(own[method_name]):
                raise TypeError(f"'{cls_name}.{method_name}' must be a regular instance method.")
            continue
        if not allow_inherited:
            raise TypeError(f"'{cls_name}' must directly define instance method '{method_name}'.")
        if not _is_instance_method(_lookup_in_mro(inherited_mro, method_name)):
            raise TypeError(f"'{cls_name}' must define or inherit instance method '{method_name}'.")


def _is_read_only_descriptor(cls: type, name: str) -> bool:
    return isinstance(_lookup_in_mro(cls.__mro__, name), ReadOnlyClassAttr)


def make_enforcer_meta(
    *,
    name: str = "EnforcedMeta",
    use_abc: bool = False,
    required_instance_methods: Iterable[str] = (),
    read_only_vars: Iterable[str] | None = None,
    allow_inherited_methods: bool = True,
    block_delete: bool = True,
) -> type:
    """
    Build a metaclass that enforces required instance methods and read-only class attributes.

    Parameters:
        name: Name of the generated metaclass.
        use_abc: Use ``abc.ABCMeta`` instead of ``type`` as the base metaclass.
        required_instance_methods: Names that must be regular instance methods (static and
            class methods, properties and non-callables are rejected).
        read_only_vars: ``None`` locks every non-dunder name defined in the class body;
            an iterable locks only those names. ``ReadOnlyClassAttr`` attributes are always
            locked.
        allow_inherited_methods: Whether an inherited method satisfies the requirement.
        block_delete: Whether ``del Cls.ATTR`` is blocked for locked attributes.

    Locks are inherited: with ``read_only_vars=None`` a subclass also locks every name its
    bases locked. A subclass may still *redefine* a locked name in its own class body;
    only assignment and deletion after class creation are blocked.

    Returns:
        The generated metaclass.
    """
    base_meta: type = abc.ABCMeta if use_abc else type
    required = tuple(required_instance_methods)
    explicit_readonly = None if read_only_vars is None else frozenset(read_only_vars)

    def _is_locked(cls: type, attr_name: str) -> bool:
        # `_locked_attrs` is stored on every class at the end of `__new__`. Until then the
        # class is still being built (base metaclasses such as ABCMeta and parents'
        # `__init_subclass__` may set attributes), so nothing is locked yet.
        locked = cls.__dict__.get("_locked_attrs")
        if locked is None:
            return False
        if attr_name == "_locked_attrs":
            return True
        return attr_name in locked or _is_read_only_descriptor(cls, attr_name)

    class DynamicMeta(base_meta):  # type: ignore[valid-type, misc]
        _locked_attrs: frozenset[str]

        def __new__(mcs, cls_name: str, bases: tuple[type, ...], dct: dict[str, Any], **kwargs: Any):
            _check_required_methods(
                cls_name, dct, _bases_mro(bases), required, allow_inherited_methods
            )
            cls = super().__new__(mcs, cls_name, bases, dct, **kwargs)
            if explicit_readonly is None:
                inherited_locks = frozenset().union(
                    *(getattr(b, "_locked_attrs", frozenset()) for b in bases)
                )
                locked = inherited_locks | {k for k in dct if not k.startswith("__")}
            else:
                locked = explicit_readonly
            type.__setattr__(cls, "_locked_attrs", frozenset(locked))
            return cls

        def __setattr__(cls, attr_name: str, value: Any) -> None:
            if _is_locked(cls, attr_name):
                raise AttributeError(
                    f"Cannot modify read-only attribute '{attr_name}' on '{cls.__qualname__}'."
                )
            super().__setattr__(attr_name, value)

        def __delattr__(cls, attr_name: str) -> None:
            if block_delete and _is_locked(cls, attr_name):
                raise AttributeError(
                    f"Cannot delete read-only attribute '{attr_name}' on '{cls.__qualname__}'."
                )
            super().__delattr__(attr_name)

    DynamicMeta.__name__ = name
    DynamicMeta.__qualname__ = name
    return DynamicMeta


def _closure_functions(value: Any) -> Iterable[Any]:
    """Yield every plain function reachable from a class-namespace value (unwrapping decorators)."""
    if isinstance(value, (staticmethod, classmethod)):
        value = value.__func__
    candidates = (
        [value.fget, value.fset, value.fdel] if isinstance(value, property) else [value]
    )
    for func in candidates:
        seen: set[int] = set()
        while func is not None and id(func) not in seen:
            seen.add(id(func))
            if hasattr(func, "__code__"):
                yield func
            func = getattr(func, "__wrapped__", None)


def _rebind_class_cells(namespace: dict[str, Any], old: type, new: type) -> None:
    """Point closure cells that hold ``old`` at ``new``.

    Zero-argument ``super()`` relies on a ``__class__`` cell, and generated methods
    (e.g. a frozen dataclass's ``__setattr__``) close over the class too. Without this,
    those methods keep referring to the pre-decoration class and fail with
    ``TypeError: super(type, obj): obj must be an instance or subtype of type``.
    The same technique is used by ``attrs`` for slotted classes.
    """
    for value in namespace.values():
        for func in _closure_functions(value):
            for cell in func.__closure__ or ():
                try:
                    if cell.cell_contents is old:
                        cell.cell_contents = new
                except ValueError:  # empty cell
                    continue


def enforce_class(
    *,
    required_instance_methods: Iterable[str] = (),
    read_only_vars: Iterable[str] | None = None,
    allow_inherited_methods: bool = True,
    block_delete: bool = True,
) -> Callable[[T], T]:
    """
    Class decorator: enforce required instance methods and lock class attributes without
    declaring a metaclass (so it cannot conflict with an existing one).

    Parameters:
        required_instance_methods: Names that must be regular instance methods.
        read_only_vars: ``None`` locks every non-dunder, non-callable name defined in the
            class body; an iterable locks only those names. ``ReadOnlyClassAttr``
            attributes are always locked.
        allow_inherited_methods: Whether an inherited method satisfies the requirement.
        block_delete: Whether ``del Cls.ATTR`` is blocked for locked attributes.

    How it works: a subclass of the class's current metaclass (``<Meta>Guarded``) is created
    and the class is rebuilt with it. Methods that close over the original class (including
    zero-argument ``super()``) are re-pointed at the rebuilt class.

    Caveats:
        * The decorator returns a **new** class object. Do not keep references to the
          undecorated class (for example, a registry filled by a parent's
          ``__init_subclass__`` sees both the original and the rebuilt class).
        * Apply ``@enforce_class`` as the **outermost** decorator, e.g. above ``@dataclass``.
    """
    required = tuple(required_instance_methods)
    explicit_readonly = None if read_only_vars is None else frozenset(read_only_vars)

    def decorator(cls: T) -> T:
        _check_required_methods(
            cls.__name__, dict(cls.__dict__), cls.__mro__[1:], required, allow_inherited_methods
        )

        locked = (
            frozenset(
                k for k, v in cls.__dict__.items()
                if not k.startswith("__") and not callable(v) and k not in _METACLASS_MANAGED
            )
            if explicit_readonly is None
            else explicit_readonly
        )

        orig_meta = type(cls)
        # Classes (the rebuilt one and later subclasses) whose construction has finished.
        # Locks apply only to these, so metaclasses and `__init_subclass__` can still set
        # attributes while a class is being built.
        built: "weakref.WeakSet[type]" = weakref.WeakSet()

        class GuardedMeta(orig_meta):  # type: ignore[valid-type, misc]
            def __init__(mcs, *args: Any, **kwargs: Any) -> None:
                super().__init__(*args, **kwargs)
                built.add(mcs)

            def _is_locked(mcs, name: str) -> bool:
                if mcs not in built:
                    return False
                return name in locked or _is_read_only_descriptor(mcs, name)

            def __setattr__(mcs, name: str, value: Any) -> None:
                if mcs._is_locked(name):
                    raise AttributeError(f"'{name}' is read-only on '{mcs.__name__}'.")
                super().__setattr__(name, value)

            def __delattr__(mcs, name: str) -> None:
                if block_delete and mcs._is_locked(name):
                    raise AttributeError(
                        f"Cannot delete read-only attribute '{name}' on '{mcs.__name__}'."
                    )
                super().__delattr__(name)

        GuardedMeta.__name__ = f"{orig_meta.__name__}Guarded"
        GuardedMeta.__qualname__ = GuardedMeta.__name__

        # Copy the namespace, minus what the metaclass recreates itself: the instance
        # `__dict__` / `__weakref__` descriptors, the member descriptors generated for
        # `__slots__`, and metaclass bookkeeping such as ABCMeta's `_abc_impl`.
        slots = cls.__dict__.get("__slots__", ())
        slot_names = {slots} if isinstance(slots, str) else set(slots)
        namespace = {
            k: v
            for k, v in cls.__dict__.items()
            if k not in ("__dict__", "__weakref__") and k not in slot_names
            and k not in _METACLASS_MANAGED
        }

        # `type.__new__` calls `__set_name__` on descriptors in the namespace; no manual call.
        guarded_cls = GuardedMeta(cls.__name__, cls.__bases__, namespace)
        type.__setattr__(guarded_cls, "__module__", cls.__module__)
        type.__setattr__(guarded_cls, "__qualname__", cls.__qualname__)
        _rebind_class_cells(namespace, cls, guarded_cls)

        return guarded_cls  # type: ignore[return-value]

    return decorator
