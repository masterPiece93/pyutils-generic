"""
Unit tests for `pyutils_generic.typecheck`.

Covers:
- strict decorator (positional/keyword arg, unexpected kwargs, too many positional args,
  *args/**kwargs, and return type enforcement)
- ArgumentTypeError / ReturnTypeError messages
- TypeCheck builtin/bool-vs-int checking, Any, CustomType, registry guards,
  Union/Optional, and generic container fallbacks (list, tuple, set, dict)
- TypeCheck missing required fields (including default_factory) -> MissingFieldError
- TypeCheck inheritance of exception callbacks & validators
- TypeCheck field validators (default, (bool, reason) tuples, non-callable ignored,
  and 3-arg/4-arg custom exceptions)
- TypeCheck custom `type_exception`
- CoercedType coercion and its error branches
"""
import dataclasses
import unittest
from typing import Any, Callable, Dict, Generic, List, Optional, Tuple, TypeVar, Union

from pyutils_generic.typecheck import (
    ArgumentTypeError,
    CoercedType,
    CustomType,
    MissingFieldError,
    ReturnTypeError,
    TypeCheck,
    registry,
    strict,
)


class TestStrictDecorator(unittest.TestCase):
    """Tests for the `strict` decorator."""

    def test_valid_call_passes(self):
        @strict
        def add(a: int, b: int) -> int:
            return a + b

        self.assertEqual(add(2, 3), 5)
        self.assertEqual(add(a=2, b=3), 5)

    def test_wrong_argument_type_raises(self):
        @strict
        def add(a: int, b: int) -> int:
            return a + b

        with self.assertRaises(ArgumentTypeError):
            add("2", 3)

        with self.assertRaises(ArgumentTypeError):
            add(a=2, b="3")

    def test_too_many_positional_arguments_raises(self):
        @strict
        def add(a: int, b: int) -> int:
            return a + b

        with self.assertRaises(TypeError):
            add(1, 2, 3)  # type: ignore[misc]

    def test_unexpected_keyword_argument_raises(self):
        @strict
        def add(a: int, b: int) -> int:
            return a + b

        with self.assertRaises(TypeError):
            add(1, 2, c=3)  # type: ignore[call-arg]

    def test_varargs_and_varkwargs_accepted(self):
        @strict
        def variadic(a: int, *args: Any, **kwargs: Any) -> int:
            return a + len(args) + len(kwargs)

        self.assertEqual(variadic(1, "x", 2, tag="v1"), 4)

        with self.assertRaises(ArgumentTypeError):
            variadic("bad", 1)  # type: ignore[arg-type]

    def test_wrong_return_type_raises(self):
        @strict
        def bad_return(a: int) -> int:
            return "not an int"  # type: ignore[return-value]

        with self.assertRaises(ReturnTypeError):
            bad_return(1)

    def test_unannotated_argument_is_skipped(self):
        @strict
        def mixed(a: int, b) -> int:
            return a

        self.assertEqual(mixed(1, "anything"), 1)

    def test_missing_return_annotation_is_allowed(self):
        @strict
        def no_return_hint(a: int):
            return "whatever"

        self.assertEqual(no_return_hint(1), "whatever")

    def test_argument_type_error_message(self):
        err = ArgumentTypeError("fn", "a", int, str)
        self.assertIn("Argument `a`", str(err))
        self.assertIn("fn", str(err))

    def test_return_type_error_message(self):
        err = ReturnTypeError("fn", int, str)
        self.assertIn("Return Value", str(err))
        self.assertIn("fn", str(err))


class TestTypeCheckBuiltins(unittest.TestCase):
    """Tests for builtin-type checking and structural checks in TypeCheck."""

    def test_valid_builtin_passes(self):
        @dataclasses.dataclass(frozen=True)
        class Person(TypeCheck):
            name: str
            age: int
            nickname: Optional[str] = None
            meta: Any = None

        p = Person(name="alice", age=30, meta={"role": "admin"})
        self.assertEqual(p.name, "alice")
        self.assertIsNone(p.nickname)
        self.assertEqual(p.meta, {"role": "admin"})

    def test_wrong_builtin_type_raises(self):
        @dataclasses.dataclass(frozen=True)
        class Person(TypeCheck):
            name: str
            age: int

        with self.assertRaises(TypeError):
            Person(name="alice", age="thirty")  # type: ignore[arg-type]

    def test_bool_rejected_as_int(self):
        @dataclasses.dataclass(frozen=True)
        class Person(TypeCheck):
            age: int

        with self.assertRaises(TypeError):
            Person(age=True)  # type: ignore[arg-type]

    def test_union_with_none_and_bool_rejection(self):
        @dataclasses.dataclass(frozen=True)
        class Flags(TypeCheck):
            maybe_flag: Optional[bool] = None
            count_or_none: Optional[int] = None

        ok = Flags(maybe_flag=True, count_or_none=None)
        self.assertTrue(ok.maybe_flag)

        with self.assertRaises(TypeError):
            Flags(count_or_none=False)  # type: ignore[arg-type]

    def test_generic_container_fallbacks(self):
        @dataclasses.dataclass(frozen=True)
        class Containers(TypeCheck):
            names: list[str]
            pair: tuple[str, int]
            scores: tuple[int, ...]
            tags: set[str]
            meta: dict[str, int]

        ok = Containers(
            names=["a", "b"],
            pair=("x", 1),
            scores=(1, 2, 3),
            tags={"t1"},
            meta={"k": 10},
        )
        self.assertEqual(ok.meta["k"], 10)

        with self.assertRaises(TypeError):
            Containers(
                names=["a", 1],  # type: ignore[list-item]
                pair=("x", 1),
                scores=(1, 2),
                tags={"t1"},
                meta={"k": 10},
            )

        with self.assertRaises(TypeError):
            Containers(
                names=["a"],
                pair=("x", "bad"),  # type: ignore[arg-type]
                scores=(1, 2),
                tags={"t1"},
                meta={"k": 10},
            )

        with self.assertRaises(TypeError):
            Containers(
                names=["a"],
                pair=("x", 1),
                scores=(1, 2),
                tags={"t1"},
                meta={"k": "bad"},  # type: ignore[dict-item]
            )

    def test_missing_required_field_raises_missing_field_error(self):
        @dataclasses.dataclass(frozen=True)
        class Person(TypeCheck):
            name: str
            age: int
            tags: list = dataclasses.field(default_factory=list)

        with self.assertRaises(MissingFieldError) as ctx:
            Person(name="alice")  # type: ignore[call-arg]

        self.assertEqual(ctx.exception.missing_fields, ["age"])

    def test_custom_missing_field_exception_callback(self):
        captured: list[tuple[str, list[str]]] = []

        class CustomMissingError(Exception):
            pass

        def on_missing(schema_name: str, missing_fields: list[str]):
            captured.append((schema_name, missing_fields))
            raise CustomMissingError(f"{schema_name}: {missing_fields}")

        @dataclasses.dataclass(frozen=True)
        class Person(TypeCheck):
            name: str
            age: int
            missing_field_exception = staticmethod(on_missing)

        with self.assertRaises(CustomMissingError):
            Person(name="alice")  # type: ignore[call-arg]

        self.assertEqual(captured, [("Person", ["age"])])

    def test_inherited_exception_callbacks(self):
        class BaseTypeErr(TypeError):
            def __init__(self, name, current_type, field_type):
                super().__init__(f"{name}: {current_type} != {field_type}")

        @dataclasses.dataclass(frozen=True)
        class BaseSchema(TypeCheck):
            type_exception = BaseTypeErr

        @dataclasses.dataclass(frozen=True)
        class ChildSchema(BaseSchema):
            count: int

        with self.assertRaises(BaseTypeErr):
            ChildSchema(count="bad")  # type: ignore[arg-type]

    def test_custom_type_and_registry_guard(self):
        class EvenInt(CustomType):
            @staticmethod
            def guard(value: Any) -> bool:
                return isinstance(value, int) and not isinstance(value, bool) and value % 2 == 0

        registry[List[str]] = lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v)

        @dataclasses.dataclass(frozen=True)
        class Payload(TypeCheck):
            even: EvenInt
            tags: List[str]
            note: Union[str, None] = None

        ok = Payload(even=4, tags=["a", "b"], note=None)
        self.assertEqual(ok.even, 4)

        with self.assertRaises(TypeError):
            Payload(even=3, tags=["a"])

        with self.assertRaises(TypeError):
            Payload(even=4, tags=["a", 123])  # type: ignore[list-item]


class TestTypeCheckValidators(unittest.TestCase):
    """Tests for the field `*_validator` mechanism."""

    def test_validator_failure_raises_value_error(self):
        @dataclasses.dataclass(frozen=True)
        class Person(TypeCheck):
            age: int

            age_validator = staticmethod(lambda value: value >= 0)

        with self.assertRaises(ValueError):
            Person(age=-1)

    def test_validator_success_passes(self):
        @dataclasses.dataclass(frozen=True)
        class Person(TypeCheck):
            age: int

            age_validator = staticmethod(lambda value: value >= 0)

        self.assertEqual(Person(age=10).age, 10)

    def test_validator_tuple_failure_appends_reason_to_value_error(self):
        @dataclasses.dataclass(frozen=True)
        class BucketConfig(TypeCheck):
            location: str

            location_validator = staticmethod(
                lambda v: True if v.startswith("gs://") else (False, "Must start with gs://")
            )

        with self.assertRaises(ValueError) as ctx:
            BucketConfig(location="http://example.com")

        self.assertIn("Must start with gs://", str(ctx.exception))

    def test_validator_tuple_success_passes(self):
        @dataclasses.dataclass(frozen=True)
        class BucketConfig(TypeCheck):
            location: str

            location_validator = staticmethod(lambda v: (True, "ok"))

        cfg = BucketConfig(location="gs://bucket")
        self.assertEqual(cfg.location, "gs://bucket")

    def test_custom_validator_exception_is_raised(self):
        class MyValidationError(Exception):
            def __init__(self, param, value, validator_name):
                self.param = param
                self.value = value
                self.validator_name = validator_name
                super().__init__(f"{param}={value} failed {validator_name}")

        @dataclasses.dataclass(frozen=True)
        class Person(TypeCheck):
            age: int

            age_validator = staticmethod(lambda value: value >= 0)
            validator_exception = MyValidationError

        with self.assertRaises(MyValidationError) as ctx:
            Person(age=-5)

        self.assertEqual(ctx.exception.param, "age")
        self.assertEqual(ctx.exception.value, -5)
        self.assertEqual(ctx.exception.validator_name, "age_validator")

    def test_custom_validator_exception_receives_reason_when_supported(self):
        class DetailedValidationError(Exception):
            def __init__(self, name, value, validator_name, reason=None):
                self.name = name
                self.value = value
                self.validator_name = validator_name
                self.reason = reason
                super().__init__(f"{name}: {reason}")

        @dataclasses.dataclass(frozen=True)
        class BucketConfig(TypeCheck):
            location: str
            validator_exception = DetailedValidationError

            location_validator = staticmethod(
                lambda v: (False, "Must be empty or start with gs://")
            )

        with self.assertRaises(DetailedValidationError) as ctx:
            BucketConfig(location="  ")

        self.assertEqual(ctx.exception.reason, "Must be empty or start with gs://")

    def test_custom_3arg_validator_exception_still_raises_on_tuple_result(self):
        class LegacyValidationError(Exception):
            def __init__(self, name, value, validator_name):
                self.name = name
                super().__init__(f"{name} failed {validator_name}")

        @dataclasses.dataclass(frozen=True)
        class BucketConfig(TypeCheck):
            location: str
            validator_exception = LegacyValidationError

            location_validator = staticmethod(lambda v: (False, "ignored by 3-arg ctor"))

        with self.assertRaises(LegacyValidationError):
            BucketConfig(location="bad")

    def test_non_callable_validator_attribute_is_ignored(self):
        @dataclasses.dataclass(frozen=True)
        class Config(TypeCheck):
            location: str
            location_validator = ("not", "callable")  # type: ignore[assignment]

        cfg = Config(location="anything")
        self.assertEqual(cfg.location, "anything")


class TestTypeCheckCustomTypeException(unittest.TestCase):
    """Tests for the custom `type_exception` mechanism."""

    def test_custom_type_exception_is_raised(self):
        class MyTypeError(TypeError):
            def __init__(self, name, current_type, field_type):
                self.name = name
                self.current_type = current_type
                self.field_type = field_type
                super().__init__(f"{name}: {current_type} != {field_type}")

        @dataclasses.dataclass(frozen=True)
        class Person(TypeCheck):
            age: int
            type_exception = MyTypeError

        with self.assertRaises(MyTypeError) as ctx:
            Person(age="not-an-int")  # type: ignore[arg-type]

        self.assertEqual(ctx.exception.name, "age")
        self.assertIs(ctx.exception.current_type, str)
        self.assertIs(ctx.exception.field_type, int)


class TestCoercedType(unittest.TestCase):
    """Tests for CoercedType coercion and its error branches."""

    def test_successful_coercion(self):
        @dataclasses.dataclass(frozen=True)
        class ToInt(CoercedType):
            value: int
            coercion: dict

        result = ToInt(value="5", coercion={str: int})
        self.assertEqual(result.value, 5)
        self.assertEqual(str(result), "5")

    def test_missing_mandatory_key_raises(self):
        @dataclasses.dataclass(frozen=True)
        class MissingCoercion(CoercedType):
            value: int

        with self.assertRaises(CoercedType.MandatoryKeyMissingError):
            MissingCoercion(value=1)  # type: ignore[call-arg]

    def test_extra_annotation_raises(self):
        @dataclasses.dataclass(frozen=True)
        class Extra(CoercedType):
            value: int
            coercion: dict
            extra: str

        with self.assertRaises(TypeError):
            Extra(value="5", coercion={str: int}, extra="boom")

    def test_value_annotated_non_builtin_raises(self):
        class NotBuiltin:
            pass

        @dataclasses.dataclass(frozen=True)
        class BadValue(CoercedType):
            value: NotBuiltin
            coercion: dict

        with self.assertRaises(CoercedType.AnnotationTypeError):
            BadValue(value=NotBuiltin(), coercion={})

    def test_coercion_annotated_non_dict_raises(self):
        @dataclasses.dataclass(frozen=True)
        class BadCoercion(CoercedType):
            value: int
            coercion: list

        with self.assertRaises(CoercedType.AnnotationTypeError):
            BadCoercion(value="5", coercion=[])

    def test_value_type_not_coercible_raises(self):
        @dataclasses.dataclass(frozen=True)
        class ToInt(CoercedType):
            value: int
            coercion: dict

        with self.assertRaises(CoercedType.CoersionError):
            ToInt(value=5.0, coercion={str: int})

    def test_coerced_to_wrong_type_raises(self):
        @dataclasses.dataclass(frozen=True)
        class ToInt(CoercedType):
            value: int
            coercion: dict

        with self.assertRaises(CoercedType.CoersionError):
            ToInt(value="5", coercion={str: float})

    def test_bool_coerced_to_int_rejected(self):
        @dataclasses.dataclass(frozen=True)
        class ToInt(CoercedType):
            value: int
            coercion: dict

        with self.assertRaises(CoercedType.CoersionError):
            ToInt(value=True, coercion={bool: bool})



class TestTypeCheckContainerMismatches(unittest.TestCase):
    """Generic containers reject values of the wrong container type; bare typing aliases accept any."""

    def test_wrong_container_type_rejected(self):
        @dataclasses.dataclass(frozen=True)
        class Containers(TypeCheck):
            items: list[int] = dataclasses.field(default_factory=list)
            tags: set[str] = dataclasses.field(default_factory=set)
            pair: tuple[int, ...] = ()
            mapping: dict[str, int] = dataclasses.field(default_factory=dict)

        Containers()  # defaults are valid
        for field_name, wrong in (("items", (1,)), ("tags", ["a"]), ("pair", [1]), ("mapping", [("a", 1)])):
            with self.subTest(field=field_name), self.assertRaises(TypeError):
                Containers(**{field_name: wrong})

    def test_bare_typing_aliases_accept_any_contents(self):
        @dataclasses.dataclass(frozen=True)
        class Bare(TypeCheck):
            pair: Tuple
            mapping: Dict

        Bare((1, "a", None), {"k": object()})
        with self.assertRaises(TypeError):
            Bare([1], {})
        with self.assertRaises(TypeError):
            Bare((), [])


class TestTypeCheckRegistryAndClassGuards(unittest.TestCase):

    def test_registry_entry_for_generic_origin(self):
        T = TypeVar("T")

        class Box(Generic[T]):
            def __init__(self, value):
                self.value = value

        registry[Box] = lambda value: isinstance(value, Box)
        self.addCleanup(registry.pop, Box)

        @dataclasses.dataclass(frozen=True)
        class Holder(TypeCheck):
            box: Box[int]  # `Box[int]` is not registered; its origin `Box` is

        Holder(Box(1))
        with self.assertRaises(TypeError):
            Holder(1)

    def test_custom_type_subclass_hook_raising_typeerror_is_tolerated(self):
        # A user-defined CustomType whose __subclasshook__ raises TypeError must not
        # break the CustomType check for unrelated classes.
        class Target:
            pass

        class StrictHook(CustomType):  # pylint: disable=unused-variable
            @staticmethod
            def guard(value):
                return False

            @classmethod
            def __subclasshook__(cls, subclass):
                if subclass is Target:
                    raise TypeError("cannot classify Target")
                return NotImplemented

        @dataclasses.dataclass(frozen=True)
        class Holder(TypeCheck):
            target: Target

        Holder(Target())  # falls through to the plain isinstance check
        with self.assertRaises(TypeError):
            Holder(1)

    def test_class_whose_isinstance_check_raises_is_a_mismatch(self):
        class Picky(type):
            def __instancecheck__(cls, instance):
                raise TypeError("isinstance not supported")

        class Opaque(metaclass=Picky):
            pass

        @dataclasses.dataclass(frozen=True)
        class Holder(TypeCheck):
            value: Opaque

        Holder(Opaque())  # exact type match short-circuits __instancecheck__
        with self.assertRaisesRegex(TypeError, "Schema Violation"):
            Holder(1)

    def test_unsupported_annotation_raises(self):
        @dataclasses.dataclass(frozen=True)
        class Holder(TypeCheck):
            callback: Callable[[int], int]

        with self.assertRaisesRegex(TypeError, "not a supported type"):
            Holder(abs)


class TestTypeCheckSchemaFinalisation(unittest.TestCase):

    def test_unresolvable_annotation_falls_back_to_raw_annotations(self):
        @dataclasses.dataclass(frozen=True)
        class Forward(TypeCheck):
            count: int
            other: "UndefinedName"  # noqa: F821  # pylint: disable=undefined-variable

        with self.assertRaisesRegex(TypeError, "Schema Violation"):
            Forward("not-an-int", None)  # resolvable fields are still checked
        with self.assertRaisesRegex(TypeError, "UndefinedName"):
            Forward(1, None)  # the raw string annotation cannot be checked

    def test_validator_without_matching_field_is_ignored(self):
        @dataclasses.dataclass(frozen=True)
        class User(TypeCheck):
            name: str
            nickname_validator = staticmethod(lambda value: False)  # no `nickname` field

        self.assertEqual(User("ann").name, "ann")

    def test_base_typecheck_can_be_instantiated(self):
        self.assertIsInstance(TypeCheck(), TypeCheck)

    def test_undecorated_subclass_is_finalised_on_first_instance(self):
        class Plain(TypeCheck):  # not decorated with @dataclass: inherits TypeCheck.__init__
            pass

        self.assertIsInstance(Plain(), Plain)
        self.assertEqual(Plain._schema_hints, {})

    def test_field_without_init_and_default_is_skipped(self):
        @dataclasses.dataclass(frozen=True)
        class Lazy(TypeCheck):
            count: int
            computed: int = dataclasses.field(init=False)

        obj = Lazy(1)
        self.assertFalse(hasattr(obj, "computed"))

    def test_missing_fields_reported_with_positional_arguments(self):
        @dataclasses.dataclass(frozen=True)
        class User(TypeCheck):
            name: str
            age: int
            email: str

        with self.assertRaises(MissingFieldError) as ctx:
            User("ann")
        self.assertEqual(ctx.exception.missing_fields, ["age", "email"])

    def test_finalise_is_a_noop_for_non_dataclasses(self):
        class NotADataclass:
            pass

        TypeCheck._finalize_typecheck_schema.__func__(NotADataclass)
        self.assertFalse(hasattr(NotADataclass, "_schema_hints"))


class TestStrictWithoutParameterAnnotations(unittest.TestCase):

    def test_only_return_type_is_checked(self):
        @strict
        def echo(value) -> int:
            return value

        self.assertEqual(echo(3), 3)
        self.assertEqual(echo(value=4), 4)
        with self.assertRaises(ReturnTypeError):
            echo("3")


class TestValidatorResultNormalisation(unittest.TestCase):

    def test_two_tuple_without_bool_first_item_is_a_plain_truthy_value(self):
        # Only `(bool, reason)` is special. Any other 2-tuple is judged by its own truthiness,
        # so a non-empty tuple passes even if its first item is falsy (documented behaviour).
        @dataclasses.dataclass(frozen=True)
        class Schema(TypeCheck):
            age: int
            age_validator = staticmethod(lambda value: (0, "first item is not a bool"))

        self.assertEqual(Schema(1).age, 1)


class TestTypeCheckExceptionHandlerFallbacks(unittest.TestCase):

    def test_exception_class_with_single_message_argument(self):
        class MessageOnly(Exception):
            def __init__(self, message):
                super().__init__(message)

        @dataclasses.dataclass(frozen=True)
        class Schema(TypeCheck):
            count: int
            type_exception = MessageOnly

        with self.assertRaisesRegex(MessageOnly, "Schema Violation"):
            Schema("x")

    def test_three_argument_callable_used_when_reason_is_present(self):
        class Rejected(ValueError):
            pass

        def on_failure(field_name, value, validator_name):
            return Rejected(f"{field_name}={value} ({validator_name})")

        @dataclasses.dataclass(frozen=True)
        class Schema(TypeCheck):
            age: int
            validator_exception = on_failure
            age_validator = staticmethod(lambda value: (value > 0, "must be positive"))

        with self.assertRaisesRegex(Rejected, r"age=-1 \(age_validator\)"):
            Schema(-1)

    def test_four_argument_callable_receives_reason(self):
        class Rejected(ValueError):
            pass

        def on_failure(field_name, value, validator_name, reason):
            return Rejected(f"{field_name}: {reason}")

        @dataclasses.dataclass(frozen=True)
        class Schema(TypeCheck):
            age: int
            validator_exception = on_failure
            age_validator = staticmethod(lambda value: (value > 0, "must be positive"))

        with self.assertRaisesRegex(Rejected, "age: must be positive"):
            Schema(-1)

    def test_non_callable_handler_falls_back_to_default_exception(self):
        @dataclasses.dataclass(frozen=True)
        class Schema(TypeCheck):
            age: int
            validator_exception = "not a handler"
            age_validator = staticmethod(lambda value: value > 0)

        with self.assertRaisesRegex(ValueError, "age_validator"):
            Schema(-1)


if __name__ == "__main__":
    unittest.main(verbosity=2)