"""
Json Data Validator
===================

- Simple Schema based validator for Json type data
- efficient for basic straightforward usecases

* Class:JsonDictValidator - is developed as a reusable
  validator meta class for validating a python dict 
  against a schema .
  The schema can be defined declaratively in a sub class 
  that uses JsonDictValidator as a metaclass .
"""
from copy import deepcopy
from inspect import getattr_static
from typing import Any, Callable, ClassVar, Optional


class ValidatorMeta(type):
    """Metaclass that prevents class attribute reassignment and precompiles specs."""

    def __new__(mcs, name: str, bases: tuple[type, ...], dct: dict[str, Any]):
        cls = super().__new__(mcs, name, bases, dct)

        validate = getattr_static(cls, "validate", None)
        if (
            validate is None
            or isinstance(validate, (classmethod, staticmethod))
            or not callable(validate)
        ):
            raise TypeError(f"Class '{name}' must define a callable instance 'validate' method")

        raw_spec = dct.get("VALIDATION_SPECIFICATION", getattr(cls, "VALIDATION_SPECIFICATION", {}))
        formatters = dct.get("FORMATTERS", getattr(cls, "FORMATTERS", {}))
        compiled = mcs._compile_spec(raw_spec, formatters)
        super().__setattr__(cls, "_COMPILED_SPEC", compiled)
        return cls

    @classmethod
    def _compile_spec(mcs, specs: dict[str, tuple], formatters: dict[str, Callable]):
        if not isinstance(specs, dict):
            raise TypeError("VALIDATION_SPECIFICATION must be a dictionary")
        if not isinstance(formatters, dict):
            raise TypeError("FORMATTERS must be a dictionary")
        if any(not callable(formatter) for formatter in formatters.values()):
            raise TypeError("Every formatter must be callable")

        compiled_fields = []
        for key, spec in specs.items():
            if not isinstance(spec, (tuple, list)) or len(spec) not in (3, 4):
                raise ValueError(f"Invalid spec for key '{key}': expected 3 or 4 elements")

            if len(spec) == 4:
                is_required, expected_type, default_value, nested_constraints = spec
            else:
                is_required, expected_type, default_value = spec
                nested_constraints = None

            if not isinstance(is_required, bool):
                raise TypeError(f"Required flag for key '{key}' must be bool")
            try:
                isinstance(None, expected_type)
            except TypeError as exc:
                raise TypeError(f"Expected type for key '{key}' is invalid") from exc

            has_default = default_value is not ...
            if not is_required and has_default and not isinstance(default_value, expected_type):
                raise TypeError(
                    f"Default for key '{key}' is expected of type {expected_type}, "
                    f"got {type(default_value)}"
                )

            nested_compiled = None
            nested_kind = None  # None | "dict" | "list_of_dicts"

            if nested_constraints is not None:
                if isinstance(nested_constraints, dict):
                    if not isinstance({}, expected_type):
                        raise TypeError(f"Nested dict specification for key '{key}' requires a dict-compatible type")
                    nested_kind = "dict"
                    nested_compiled = mcs._compile_spec(nested_constraints, formatters)
                elif (
                    isinstance(nested_constraints, list)
                    and len(nested_constraints) == 1
                    and isinstance(nested_constraints[0], dict)
                ):
                    if not isinstance([], expected_type):
                        raise TypeError(f"Nested list specification for key '{key}' requires a list-compatible type")
                    nested_kind = "list_of_dicts"
                    nested_compiled = mcs._compile_spec(nested_constraints[0], formatters)
                else:
                    raise TypeError(
                        f"Nested constraints for key '{key}' must be a dict or a one-item list containing a dict"
                    )

            compiled_fields.append((
                key,
                is_required,
                expected_type,
                has_default,
                deepcopy(default_value) if has_default else None,
                nested_compiled,
                nested_kind,
                formatters.get(key),
            ))

        return frozenset(specs.keys()), tuple(compiled_fields)

    def __setattr__(cls, name: str, value: Any):
        if name in cls.__dict__:
            raise AttributeError(f"Cannot modify constant '{name}' on ReadOnly Class {cls.__qualname__}")
        super().__setattr__(name, value)


class JsonDictValidator(metaclass=ValidatorMeta):
    class SchemaViolation(Exception):
        """Indicates violation of validation specification."""

    SCHEMA_VIOLATION_EXCEPTION: ClassVar[type[Exception]] = SchemaViolation
    ALLOWED_EXTRA_KEYS: ClassVar[bool] = False
    FORMATTERS: ClassVar[dict[str, Callable]] = {}
    VALIDATION_SPECIFICATION: ClassVar[dict[str, tuple]] = {}
    _COMPILED_SPEC: ClassVar[tuple[frozenset, tuple]]

    def validate(
        self,
        json_payload: dict,
        logger: Optional[Callable] = None,
        message_wrapper: Optional[Callable] = None,
    ) -> None:
        def do_logging(msg: str, level: str = "error") -> None:
            formatted = message_wrapper(msg) if message_wrapper else msg
            if logger:
                logger(formatted, level=level)
            else:
                print(f"{level.upper()} : {formatted}")

        self._check_compiled(
            json_payload,
            self._COMPILED_SPEC,
            allow_extra_keys=self.ALLOWED_EXTRA_KEYS,
            do_logging=do_logging,
        )

    def _fail(self, msg: str, do_logging: Callable) -> None:
        do_logging(msg, "error")
        raise self.SCHEMA_VIOLATION_EXCEPTION(msg)

    def _check_compiled(
        self,
        payload: dict,
        compiled_spec: tuple[frozenset, tuple],
        allow_extra_keys: bool,
        do_logging: Callable,
    ) -> None:
        if not isinstance(payload, dict):
            self._fail(f"Payload is not a dictionary. Got {type(payload)}", do_logging)

        allowed_keys, fields = compiled_spec

        if not allow_extra_keys:
            extra_keys = set(payload.keys()) - allowed_keys
            if extra_keys:
                self._fail(f"Extra Key : {extra_keys} Not Allowed", do_logging)

        for key, is_required, expected_type, has_default, default_value, nested_compiled, nested_kind, formatter in fields:
            if key not in payload:
                if is_required:
                    self._fail(f"{self.SCHEMA_VIOLATION_EXCEPTION.__name__}:`{key}` Key Required", do_logging)
                if not has_default:
                    continue
                value = deepcopy(default_value)
                payload[key] = value
            else:
                value = payload[key]

            if not isinstance(value, expected_type):
                self._fail(f"`{key=}` is expected of type {expected_type}, got {type(value)}", do_logging)

            if nested_kind == "dict":
                self._check_compiled(value, nested_compiled, allow_extra_keys, do_logging)
            elif nested_kind == "list_of_dicts":
                for item in value:
                    if not isinstance(item, dict):
                        self._fail(
                            f"`Nested List of Dicts Expected : {key=}` is expected of type {list} of {dict}, got {type(value)}",
                            do_logging,
                        )
                    self._check_compiled(item, nested_compiled, allow_extra_keys, do_logging)

            if formatter is not None:
                value = formatter(value)
                if not isinstance(value, expected_type):
                    self._fail(
                        f"Formatter for `{key}` returned {type(value)}, expected {expected_type}",
                        do_logging,
                    )
                payload[key] = value
