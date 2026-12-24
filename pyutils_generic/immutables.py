import warnings
import collections
import copy
import abc
from typing import Any, Iterable


__all__ = [
    'ReadOnlyDictWrapper',
    'imdict',
    'ReadOnlyMeta',
    'make_enforcer_meta'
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
    Factory function to create a dynamic metaclass that enforces read-only class variables
    and required instance methods.

    Parameters:
        name (str): Name of the generated metaclass.
        use_abc (bool): Whether to use abc.ABCMeta as the base metaclass.
        required_instance_methods (Iterable[str]): List of required instance method names.
        read_only_vars (Iterable[str] | None): List of read-only class variable names.
        allow_inherited_methods (bool): Whether inherited methods satisfy the requirement.
        block_delete (bool): Whether to block deletion of class attributes.

    Returns:
        type: The generated metaclass.
    """
    base_meta: type = abc.ABCMeta if use_abc else type
    required = tuple(required_instance_methods)
    explicit_readonly = None if read_only_vars is None else frozenset(read_only_vars)

    class DynamicMeta(base_meta):  # type: ignore[valid-type, misc]
        _locked_attrs: frozenset[str]

        def __new__(mcs, cls_name: str, bases: tuple[type, ...], dct: dict[str, Any]):
            for method_name in required:
                if method_name in dct:
                    raw = dct[method_name]
                    if not callable(raw) or isinstance(raw, (classmethod, staticmethod)):
                        raise TypeError(
                            f"'{cls_name}.{method_name}' must be a regular instance method."
                        )
                elif allow_inherited_methods:
                    inherited = next(
                        (getattr(b, method_name) for b in bases if hasattr(b, method_name)),
                        None,
                    )
                    if not callable(inherited) or isinstance(
                        getattr(inherited, "__func__", inherited), (classmethod, staticmethod)
                    ):
                        raise TypeError(
                            f"'{cls_name}' must define or inherit instance method '{method_name}'."
                        )
                else:
                    raise TypeError(
                        f"'{cls_name}' must directly define instance method '{method_name}'."
                    )

            cls = super().__new__(mcs, cls_name, bases, dct)
            cls._locked_attrs = (
                frozenset(k for k in dct if not k.startswith("__"))
                if explicit_readonly is None
                else explicit_readonly
            )
            return cls

        def __setattr__(cls, attr_name: str, value: Any) -> None:
            if attr_name != "_locked_attrs" and attr_name in getattr(cls, "_locked_attrs", ()):
                raise AttributeError(
                    f"Cannot modify read-only attribute '{attr_name}' on '{cls.__qualname__}'."
                )
            super().__setattr__(attr_name, value)

        def __delattr__(cls, attr_name: str) -> None:
            if block_delete and attr_name in getattr(cls, "_locked_attrs", ()):
                raise AttributeError(
                    f"Cannot delete read-only attribute '{attr_name}' on '{cls.__qualname__}'."
                )
            super().__delattr__(attr_name)

    DynamicMeta.__name__ = name
    DynamicMeta.__qualname__ = name
    return DynamicMeta