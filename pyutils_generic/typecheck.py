from __future__ import annotations

import builtins
import dataclasses
import functools
import inspect
import types
from abc import ABC, abstractmethod
from typing import Any, Callable, List, Union, get_args, get_origin, get_type_hints

__all__ = [
    "ArgumentTypeError",
    "ReturnTypeError",
    "MissingFieldError",
    "strict",
    "TypeCheck",
    "CoercedType",
    "registry",
    "CustomType",
]

BUILTIN_TYPES: frozenset[type] = frozenset(
    obj for obj in vars(builtins).values() if isinstance(obj, type)
)

UNION_ORIGINS: tuple[Any, ...] = tuple(
    origin
    for origin in (Union, getattr(types, "UnionType", None))
    if origin is not None
)

registry: dict[Any, Callable[[Any], bool]] = {}


class ArgumentTypeError(TypeError):
    """Argument value type mismatch against function parameter type-hint."""

    def __init__(self, fn_identifier: str, arg_name: str, arg_type: Any, current_type: Any) -> None:
        self.fn_identifier = fn_identifier
        self.arg_name = arg_name
        self.arg_type = arg_type
        self.current_type = current_type
        self.message = (
            f"\nFunction - {fn_identifier}"
            f"\n Argument `{arg_name}` is typed as {arg_type}, "
            f"but value of type {current_type} is passed"
        )
        super().__init__(self.message)

    def __str__(self) -> str:
        return self.message


class ReturnTypeError(TypeError):
    """Return value type mismatch against function return type-hint."""

    def __init__(self, fn_identifier: str, return_type: Any, current_return_type: Any) -> None:
        self.fn_identifier = fn_identifier
        self.return_type = return_type
        self.current_return_type = current_return_type
        self.message = (
            f"\nFunction - {fn_identifier}"
            f"\n Return Value is typed as {return_type}, "
            f"but value of type {current_return_type} is returned"
        )
        super().__init__(self.message)

    def __str__(self) -> str:
        return self.message


class MissingFieldError(TypeError):
    """Structured exception raised when required dataclass fields are omitted."""

    def __init__(self, schema_name: str, missing_fields: list[str]) -> None:
        self.schema_name = schema_name
        self.missing_fields = missing_fields
        super().__init__(
            f"Schema `{schema_name}` missing required fields: {', '.join(missing_fields)}"
        )


def _normalize_validator_result(outcome: Any) -> tuple[bool, str | None]:
    if isinstance(outcome, tuple) and len(outcome) == 2:
        passed, reason = outcome
        if isinstance(passed, bool):
            return passed, str(reason) if reason is not None else None
    return bool(outcome), None


def _raise_callback_or_exception(
    handler: Any,
    callback_args: tuple[Any, ...],
    fallback_exc: BaseException,
    cause: BaseException | None = None,
    *,
    reason: str | None = None,
) -> None:
    if handler is None:
        raise fallback_exc from cause

    if isinstance(handler, type) and issubclass(handler, BaseException):
        if reason is not None:
            try:
                exc = handler(*callback_args, reason)
                raise exc from cause
            except TypeError:
                pass
        try:
            exc = handler(*callback_args)
        except TypeError:
            raise handler(str(fallback_exc)) from cause
        raise exc from cause

    if callable(handler):
        if reason is not None:
            try:
                raise handler(*callback_args, reason) from cause
            except TypeError:
                pass
        raise handler(*callback_args) from cause

    raise fallback_exc from cause


def strict(func: Callable[..., Any]) -> Callable[..., Any]:
    sig = inspect.signature(func)
    hints = get_type_hints(func)
    code = func.__code__
    fn_id = f"{func.__name__} ({code.co_filename})"

    params = list(sig.parameters.values())
    param_names = [p.name for p in params]
    param_types = {p.name: hints[p.name] for p in params if p.name in hints}
    has_var_positional = any(p.kind is inspect.Parameter.VAR_POSITIONAL for p in params)
    has_var_keyword = any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params)
    positional_names = tuple(
        p.name
        for p in params
        if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
    )
    pos_count = len(positional_names)
    known_param_names = frozenset(param_names)
    return_type = hints.get("return", inspect.Parameter.empty)
    check_return = return_type is not inspect.Parameter.empty

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if param_types:
            n_pos = len(args)
            if n_pos > pos_count and not has_var_positional:
                raise TypeError(
                    f"{func.__name__}() takes at most {pos_count} positional arguments"
                )
            for idx, value in enumerate(args):
                if idx < pos_count:
                    name = positional_names[idx]
                    expected = param_types.get(name)
                    if expected is not None and type(value) is not expected:
                        raise ArgumentTypeError(fn_id, name, expected, type(value))
            if kwargs:
                for name, value in kwargs.items():
                    expected = param_types.get(name)
                    if expected is not None:
                        if type(value) is not expected:
                            raise ArgumentTypeError(fn_id, name, expected, type(value))
                    elif not has_var_keyword and name not in known_param_names:
                        raise TypeError(
                            f"{func.__name__}() got an unexpected keyword argument '{name}'"
                        )

        result = func(*args, **kwargs)
        if check_return and type(result) is not return_type:
            raise ReturnTypeError(fn_id, return_type, type(result))
        return result

    return wrapper


class CustomType(ABC):
    """Base class for custom schema types with a static TypeGuard."""

    @staticmethod
    @abstractmethod
    def guard(value: Any) -> bool: ...


dataclass_transform_compat = getattr(
    dataclasses, "dataclass_transform", lambda **kw: (lambda cls: cls)
)


class _TypeCheckMeta(type):
    def __setattr__(cls, name: str, value: Any) -> None:
        super().__setattr__(name, value)
        base_cls = globals().get("TypeCheck")
        base_init = getattr(base_cls, "__init__", None)
        if (
            base_cls is not None
            and cls is not base_cls
            and name == "__init__"
            and dataclasses.is_dataclass(cls)
            and value is not base_init
            and not getattr(value, "_typecheck_wrapped", False)
        ):
            finalize = getattr(cls, "_finalize_typecheck_schema", None)
            if callable(finalize):
                finalize()


@dataclasses.dataclass(frozen=True)
class TypeCheck(metaclass=_TypeCheckMeta):
    _schema_hints: dict[str, Any] = dataclasses.field(init=False, repr=False, compare=False)
    _schema_validators: tuple[tuple[str, str, Callable[[Any], Any]], ...] = dataclasses.field(
        init=False, repr=False, compare=False
    )
    _type_exception: Any = dataclasses.field(init=False, repr=False, compare=False)
    _validator_exception: Any = dataclasses.field(init=False, repr=False, compare=False)
    _missing_field_exception: Any = dataclasses.field(init=False, repr=False, compare=False)

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        cls._finalize_typecheck_schema()

    @classmethod
    def _finalize_typecheck_schema(cls) -> None:
        if not dataclasses.is_dataclass(cls):
            return

        try:
            hints = get_type_hints(cls)
        except Exception:
            hints = dict(getattr(cls, "__annotations__", {}))

        # Exclude internal metadata fields from schema validation
        internal_fields = {
            "_schema_hints",
            "_schema_validators",
            "_type_exception",
            "_validator_exception",
            "_missing_field_exception",
        }
        schema_hints = {k: v for k, v in hints.items() if k not in internal_fields}

        validators: list[tuple[str, str, Callable[[Any], Any]]] = []
        for attr_name in dir(cls):
            if not attr_name.endswith("_validator"):
                continue
            field_name = attr_name.removesuffix("_validator")
            if field_name not in schema_hints:
                continue
            attr_val = getattr(cls, attr_name, None)
            if callable(attr_val):
                validators.append((field_name, attr_name, attr_val))

        cls._schema_hints = schema_hints  # type: ignore[assignment]
        cls._schema_validators = tuple(validators)  # type: ignore[assignment]
        cls._type_exception = getattr(cls, "type_exception", None)  # type: ignore[assignment]
        cls._validator_exception = getattr(cls, "validator_exception", None)  # type: ignore[assignment]
        cls._missing_field_exception = getattr(cls, "missing_field_exception", None)  # type: ignore[assignment]

        base_cls = globals().get("TypeCheck")
        if base_cls is None or cls is base_cls:
            return

        orig_init = cls.__dict__.get("__init__", cls.__init__)
        if getattr(orig_init, "_typecheck_wrapped", False):
            return
        if orig_init is base_cls.__init__:
            return

        dc_fields = dataclasses.fields(cls)
        init_field_names = [f.name for f in dc_fields if f.init]
        required_fields = [
            f.name
            for f in dc_fields
            if f.init
            and f.default is dataclasses.MISSING
            and f.default_factory is dataclasses.MISSING
        ]

        def __init__(self: Any, *args: Any, **kwargs: Any) -> None:
            try:
                orig_init(self, *args, **kwargs)
            except TypeError as exc:
                provided = set(kwargs.keys())
                for name, _ in zip(init_field_names, args):
                    provided.add(name)
                missing = [name for name in required_fields if name not in provided]
                if missing:
                    handler = getattr(cls, "missing_field_exception", None)
                    fallback = MissingFieldError(cls.__name__, missing)
                    _raise_callback_or_exception(handler, (cls.__name__, missing), fallback, exc)
                raise

        __init__._typecheck_wrapped = True  # type: ignore[attr-defined]
        cls.__init__ = __init__  # type: ignore[method-assign]

    def __post_init__(self) -> None:
        cls = type(self)
        own_init = cls.__dict__.get("__init__")
        if not hasattr(cls, "_schema_hints") or not getattr(own_init, "_typecheck_wrapped", False):
            cls._finalize_typecheck_schema()

        instance_dict = self.__dict__
        hints: dict[str, Any] = cls._schema_hints  # type: ignore[attr-defined]

        for name, field_type in hints.items():
            if name not in instance_dict:
                continue
            value = instance_dict[name]
            if not self._matches_type(value, field_type):
                msg = (
                    f"Schema Violation : `{cls.__name__}` Schema"
                    f"\nThe field `{name}` is typed as `{field_type}`,"
                    f" but value of type `{type(value)}` is assigned."
                )
                self._raise_type_error(name, type(value), field_type, msg)

        for field_name, validator_name, validator_fn in cls._schema_validators:  # type: ignore[attr-defined]
            value = instance_dict[field_name]
            passed, reason = _normalize_validator_result(validator_fn(value))
            if not passed:
                msg = (
                    f"Schema Validation Fail : `{cls.__name__}` Schema"
                    f"\nThe field validation `{validator_name}` asserts False."
                )
                if reason:
                    msg = f"{msg}\nReason: {reason}"
                fallback = ValueError(msg)
                _raise_callback_or_exception(
                    cls._validator_exception,  # type: ignore[attr-defined]
                    (field_name, value, validator_name),
                    fallback,
                    reason=reason,
                )

    def _matches_type(self, value: Any, field_type: Any) -> bool:
        if field_type is Any:
            return True

        if field_type in BUILTIN_TYPES:
            if field_type is int and isinstance(value, bool):
                return False
            return isinstance(value, field_type)

        origin = get_origin(field_type)
        if origin in UNION_ORIGINS:
            return any(self._matches_type(value, member) for member in get_args(field_type))

        if field_type in registry:
            return bool(registry[field_type](value))

        if origin is not None and origin in registry:
            return bool(registry[origin](value))

        if origin is None and inspect.isclass(field_type):
            try:
                if issubclass(field_type, CustomType):
                    return bool(field_type.guard(value))
            except TypeError:
                pass

        if origin is list:
            if not isinstance(value, list):
                return False
            args = get_args(field_type)
            return True if not args else all(self._matches_type(item, args[0]) for item in value)

        if origin is set:
            if not isinstance(value, set):
                return False
            args = get_args(field_type)
            return True if not args else all(self._matches_type(item, args[0]) for item in value)

        if origin is tuple:
            if not isinstance(value, tuple):
                return False
            args = get_args(field_type)
            if not args:
                return True
            if len(args) == 2 and args[1] is Ellipsis:
                return all(self._matches_type(item, args[0]) for item in value)
            return len(value) == len(args) and all(
                self._matches_type(item, member) for item, member in zip(value, args)
            )

        if origin is dict:
            if not isinstance(value, dict):
                return False
            args = get_args(field_type)
            if len(args) != 2:
                return True
            key_t, val_t = args
            return all(
                self._matches_type(k, key_t) and self._matches_type(v, val_t)
                for k, v in value.items()
            )

        if origin is None and inspect.isclass(field_type):
            try:
                return isinstance(value, field_type)
            except TypeError:
                return False

        raise TypeError(f"The {field_type} is not a supported type.")

    def _raise_type_error(self, name: str, current_type: type, expected_type: Any, message: str) -> None:
        fallback = TypeError(message)
        _raise_callback_or_exception(
            type(self)._type_exception,  # type: ignore[attr-defined]
            (name, current_type, expected_type),
            fallback,
        )


@dataclasses.dataclass(frozen=True)
class CoercedType:
    class AnnotationTypeError(TypeError): ...
    class MandatoryKeyMissingError(Exception): ...
    class CoersionError(ValueError): ...

    def __post_init__(self) -> None:
        ref = f"CoercedType ({type(self).__name__})"
        mandatory = ("value", "coercion")
        key_val, key_map = mandatory

        hints = get_type_hints(type(self))
        if not all(k in hints for k in mandatory):
            raise self.MandatoryKeyMissingError(f"{ref}\nmissing mandatory keys: {mandatory}")
        if len(hints) > 2:
            raise TypeError(f"{ref}\nCannot specify extra annotated fields beyond {mandatory}")
        if hints[key_val] not in BUILTIN_TYPES:
            raise self.AnnotationTypeError(f"{ref}\n`{key_val}` must be a builtin type")
        if hints[key_map] is not dict:
            raise self.AnnotationTypeError(f"{ref}\n`{key_map}` must be annotated as dict")

        value = object.__getattribute__(self, key_val)
        coercion_map = object.__getattribute__(self, key_map)
        expected_type = hints[key_val]

        converter = coercion_map.get(type(value))
        if converter is None:
            raise self.CoersionError(f"{ref}\nInput value `{value}`<{type(value)}> cannot be coerced.")

        coerced = converter(value)
        if not isinstance(coerced, expected_type) or (
            expected_type is int and isinstance(coerced, bool)
        ):
            raise self.CoersionError(
                f"{ref}\nInput `{value}` must coerce to {expected_type}, got {type(coerced)}"
            )
        object.__setattr__(self, key_val, coerced)

    def __str__(self) -> str:
        return str(self.value)