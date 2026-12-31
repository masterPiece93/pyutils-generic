"""
Unit tests for the class-enforcement utilities in `pyutils_generic.immutables`.

Covers:
    * ReadOnlyClassAttr  - read-only data descriptor
    * make_enforcer_meta - metaclass factory (required methods, locked attributes)
    * enforce_class      - decorator equivalent that rebuilds the class with a guarded metaclass
"""
import abc
import dataclasses
import functools
import unittest

from pyutils_generic.immutables import ReadOnlyClassAttr, enforce_class, make_enforcer_meta


class TestReadOnlyClassAttr(unittest.TestCase):

    def test_reads_on_class_and_instance(self):
        class Config:
            LIMIT = ReadOnlyClassAttr(10)

        self.assertEqual(Config.LIMIT, 10)
        self.assertEqual(Config().LIMIT, 10)

    def test_instance_write_and_delete_blocked(self):
        class Config:
            LIMIT = ReadOnlyClassAttr(10)

        obj = Config()
        with self.assertRaisesRegex(AttributeError, "LIMIT"):
            obj.LIMIT = 1
        with self.assertRaisesRegex(AttributeError, "LIMIT"):
            del obj.LIMIT

    def test_class_write_alone_is_not_blocked(self):
        # Documented limitation: class-level writes need a metaclass / enforce_class.
        class Config:
            LIMIT = ReadOnlyClassAttr(10)

        Config.LIMIT = 1
        self.assertEqual(Config.LIMIT, 1)

    def test_repr(self):
        self.assertEqual(repr(ReadOnlyClassAttr((1, 2))), "ReadOnlyClassAttr((1, 2))")


class TestMakeEnforcerMetaRequiredMethods(unittest.TestCase):

    def setUp(self):
        self.Meta = make_enforcer_meta(required_instance_methods=("run",))

    def test_own_instance_method_accepted(self):
        class Job(metaclass=self.Meta):
            def run(self):
                return "ok"

        self.assertEqual(Job().run(), "ok")

    def test_missing_method_rejected(self):
        with self.assertRaisesRegex(TypeError, "run"):
            class Job(metaclass=self.Meta):
                pass

    def test_own_static_and_class_methods_rejected(self):
        with self.assertRaisesRegex(TypeError, "regular instance method"):
            class A(metaclass=self.Meta):
                @staticmethod
                def run():
                    pass
        with self.assertRaisesRegex(TypeError, "regular instance method"):
            class B(metaclass=self.Meta):
                @classmethod
                def run(cls):
                    pass

    def test_inherited_instance_method_accepted(self):
        class Base:
            def run(self):
                return "base"

        class Job(Base, metaclass=self.Meta):
            pass

        self.assertEqual(Job().run(), "base")

    def test_inherited_instance_method_from_grandparent_accepted(self):
        class Grand:
            def run(self):
                return "grand"

        class Parent(Grand):
            pass

        class Job(Parent, metaclass=self.Meta):
            pass

        self.assertEqual(Job().run(), "grand")

    def test_inherited_staticmethod_rejected(self):
        # Regression: `getattr(base, name)` unwraps staticmethod, so it used to pass.
        class Base:
            @staticmethod
            def run():
                pass

        with self.assertRaisesRegex(TypeError, "instance method 'run'"):
            class Job(Base, metaclass=self.Meta):
                pass

    def test_inherited_classmethod_rejected(self):
        class Base:
            @classmethod
            def run(cls):
                pass

        with self.assertRaisesRegex(TypeError, "instance method 'run'"):
            class Job(Base, metaclass=self.Meta):
                pass

    def test_inherited_property_rejected(self):
        class Base:
            @property
            def run(self):
                return 1

        with self.assertRaises(TypeError):
            class Job(Base, metaclass=self.Meta):
                pass

    def test_disallow_inherited(self):
        Meta = make_enforcer_meta(required_instance_methods=("run",), allow_inherited_methods=False)

        class Base:
            def run(self):
                pass

        with self.assertRaisesRegex(TypeError, "directly define"):
            class Job(Base, metaclass=Meta):
                pass

    def test_rejected_class_does_not_trigger_parent_init_subclass(self):
        seen = []

        class Base:
            def __init_subclass__(cls, **kwargs):
                super().__init_subclass__(**kwargs)
                seen.append(cls.__name__)

        with self.assertRaises(TypeError):
            class Job(Base, metaclass=self.Meta):
                pass
        self.assertEqual(seen, [])

    def test_use_abc(self):
        Meta = make_enforcer_meta(use_abc=True, required_instance_methods=("run",))

        class Job(metaclass=Meta):
            @abc.abstractmethod
            def other(self):
                ...

            def run(self):
                pass

        self.assertIsInstance(Job, abc.ABCMeta)
        with self.assertRaises(TypeError):
            Job()  # abstract method still enforced

    def test_class_keyword_arguments_are_forwarded(self):
        Meta = make_enforcer_meta()

        class Base(metaclass=Meta):
            def __init_subclass__(cls, tag=None, **kwargs):
                super().__init_subclass__(**kwargs)
                cls.TAG = tag

        class Child(Base, tag="x"):
            pass

        self.assertEqual(Child.TAG, "x")

    def test_metaclass_name(self):
        Meta = make_enforcer_meta(name="WorkerMeta")
        self.assertEqual(Meta.__name__, "WorkerMeta")
        self.assertEqual(Meta.__qualname__, "WorkerMeta")


class TestMakeEnforcerMetaLocking(unittest.TestCase):

    def test_default_locks_body_names(self):
        Meta = make_enforcer_meta()

        class Config(metaclass=Meta):
            LIMIT = 10

            def run(self):
                pass

        with self.assertRaises(AttributeError):
            Config.LIMIT = 20
        with self.assertRaises(AttributeError):
            Config.run = lambda self: None
        with self.assertRaises(AttributeError):
            del Config.LIMIT
        Config.NEW = 1  # names added later are not locked
        Config.NEW = 2
        self.assertEqual(Config.NEW, 2)

    def test_explicit_read_only_vars(self):
        Meta = make_enforcer_meta(read_only_vars=("LIMIT",))

        class Config(metaclass=Meta):
            LIMIT = 10
            retries = 1

        Config.retries = 5
        self.assertEqual(Config.retries, 5)
        with self.assertRaises(AttributeError):
            Config.LIMIT = 1

    def test_block_delete_false(self):
        Meta = make_enforcer_meta(block_delete=False)

        class Config(metaclass=Meta):
            LIMIT = 10

        del Config.LIMIT
        self.assertFalse(hasattr(Config, "LIMIT"))

    def test_read_only_class_attr_auto_detected(self):
        Meta = make_enforcer_meta(read_only_vars=())

        class Config(metaclass=Meta):
            LIMIT = ReadOnlyClassAttr(10)
            retries = 1

        Config.retries = 2
        with self.assertRaises(AttributeError):
            Config.LIMIT = 1
        with self.assertRaises(AttributeError):
            del Config.LIMIT
        with self.assertRaises(AttributeError):
            Config().LIMIT = 1

    def test_locks_are_inherited(self):
        Meta = make_enforcer_meta()

        class Parent(metaclass=Meta):
            LIMIT = 10

        class Child(Parent):
            OWN = 1

        with self.assertRaises(AttributeError):
            Child.LIMIT = 20  # inherited lock
        with self.assertRaises(AttributeError):
            Child.OWN = 2
        self.assertEqual(Parent.LIMIT, 10)

    def test_subclass_may_redefine_locked_name_in_body(self):
        Meta = make_enforcer_meta()

        class Parent(metaclass=Meta):
            LIMIT = 10

        class Child(Parent):
            LIMIT = 20

        self.assertEqual(Child.LIMIT, 20)
        with self.assertRaises(AttributeError):
            Child.LIMIT = 30

    def test_inherited_read_only_class_attr_detected(self):
        Meta = make_enforcer_meta(read_only_vars=())

        class Parent(metaclass=Meta):
            LIMIT = ReadOnlyClassAttr(10)

        class Child(Parent):
            pass

        with self.assertRaises(AttributeError):
            Child.LIMIT = 1

    def test_locked_attrs_bookkeeping_is_protected(self):
        Meta = make_enforcer_meta()

        class Config(metaclass=Meta):
            LIMIT = 10

        with self.assertRaises(AttributeError):
            Config._locked_attrs = frozenset()


class TestEnforceClass(unittest.TestCase):

    def test_basic_locking(self):
        @enforce_class(required_instance_methods=("validate",))
        class Validator:
            MAX = 10
            CURRENCIES = ReadOnlyClassAttr(("USD", "EUR"))

            def validate(self, amount):
                return amount <= self.MAX

        self.assertTrue(Validator().validate(5))
        with self.assertRaises(AttributeError):
            Validator.MAX = 1
        with self.assertRaises(AttributeError):
            del Validator.MAX
        with self.assertRaises(AttributeError):
            Validator.CURRENCIES = ()
        with self.assertRaises(AttributeError):
            Validator().CURRENCIES = ()
        Validator.validate = lambda self, amount: True  # callables are not locked by default
        self.assertTrue(Validator().validate(100))

    def test_identity_preserved(self):
        @enforce_class()
        class Thing:
            """Doc."""
            X = 1

        self.assertEqual(Thing.__name__, "Thing")
        self.assertTrue(Thing.__qualname__.endswith("Thing"))
        self.assertEqual(Thing.__module__, __name__)
        self.assertEqual(Thing.__doc__, "Doc.")

    def test_zero_arg_super_works(self):
        # Regression: rebuilding the class left `__class__` cells pointing at the old class.
        class Base:
            def run(self):
                return "base"

            @classmethod
            def make(cls):
                return "made"

        @enforce_class(required_instance_methods=("run",))
        class Child(Base):
            LIMIT = 3

            def run(self):
                return super().run() + "-child"

            @classmethod
            def make(cls):
                return super().make() + "-child"

            @property
            def label(self):
                return super().run().upper()

            @functools.lru_cache(maxsize=None)  # pylint: disable=method-cache-max-size-none
            def cached(self):
                return super().run()

        obj = Child()
        self.assertIsInstance(obj, Base)
        self.assertEqual(obj.run(), "base-child")
        self.assertEqual(Child.make(), "made-child")
        self.assertEqual(obj.label, "BASE")
        self.assertEqual(obj.cached(), "base")

    def test_set_name_called_once(self):
        calls = []

        class Tracking:
            def __set_name__(self, owner, name):
                calls.append(name)

            def __get__(self, instance, owner=None):
                return 1

        @enforce_class()
        class Thing:
            ATTR = Tracking()

        calls.clear()  # first call happened for the undecorated class

        @enforce_class()
        class Other:
            ATTR = Tracking()

        # one call for the original class, one for the rebuilt class - never two for the same class
        self.assertEqual(calls, ["ATTR", "ATTR"])

    def test_inherited_staticmethod_rejected(self):
        class Base:
            @staticmethod
            def validate():
                pass

        with self.assertRaisesRegex(TypeError, "validate"):
            @enforce_class(required_instance_methods=("validate",))
            class Child(Base):
                pass

    def test_inherited_instance_method_accepted(self):
        class Base:
            def validate(self):
                return True

        @enforce_class(required_instance_methods=("validate",))
        class Child(Base):
            pass

        self.assertTrue(Child().validate())

    def test_disallow_inherited(self):
        class Base:
            def validate(self):
                return True

        with self.assertRaisesRegex(TypeError, "directly define"):
            @enforce_class(required_instance_methods=("validate",), allow_inherited_methods=False)
            class Child(Base):
                pass

    def test_block_delete_false(self):
        @enforce_class(block_delete=False)
        class Thing:
            X = 1

        with self.assertRaises(AttributeError):
            Thing.X = 2
        del Thing.X
        self.assertFalse(hasattr(Thing, "X"))

    def test_explicit_read_only_vars(self):
        @enforce_class(read_only_vars=("A",))
        class Thing:
            A = 1
            B = 2

        Thing.B = 3
        with self.assertRaises(AttributeError):
            Thing.A = 0

    def test_keeps_existing_metaclass(self):
        class Base(abc.ABC):
            @abc.abstractmethod
            def run(self):
                ...

        @enforce_class(required_instance_methods=("run",))
        class Impl(Base):
            LIMIT = 1

            def run(self):
                return "ok"

        self.assertIsInstance(Impl, abc.ABCMeta)
        self.assertEqual(Impl().run(), "ok")
        with self.assertRaises(AttributeError):
            Impl.LIMIT = 2

    def test_slots(self):
        @enforce_class()
        class Point:
            __slots__ = ("x", "y")
            ORIGIN = (0, 0)

            def __init__(self, x, y):
                self.x, self.y = x, y

        p = Point(1, 2)
        self.assertEqual((p.x, p.y), (1, 2))
        with self.assertRaises(AttributeError):
            p.z = 3  # pylint: disable=assigning-non-slot  # still slotted
        with self.assertRaises(AttributeError):
            Point.ORIGIN = (1, 1)

    def test_dataclass(self):
        @enforce_class()
        @dataclasses.dataclass
        class Settings:
            retries: int = 3

        s = Settings()
        s.retries = 5  # instance attributes behave normally
        self.assertEqual(s.retries, 5)
        with self.assertRaises(AttributeError):
            Settings.retries = 1

    def test_frozen_dataclass(self):
        # Generated __setattr__ closes over the class; it must point at the rebuilt class.
        @enforce_class()
        @dataclasses.dataclass(frozen=True)
        class Point:
            x: int

        p = Point(1)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            p.x = 2
        with self.assertRaises(dataclasses.FrozenInstanceError):
            p.other = 3

    def test_subclass_of_decorated_class_inherits_locks(self):
        @enforce_class()
        class Parent:
            LIMIT = 10
            LABEL = ReadOnlyClassAttr("p")

        class Child(Parent):
            pass

        with self.assertRaises(AttributeError):
            Child.LIMIT = 1
        with self.assertRaises(AttributeError):
            Child.LABEL = "c"



class TestEnforceClassClosureRebinding(unittest.TestCase):

    def test_empty_closure_cell_is_skipped(self):
        # A free variable that was never assigned leaves an empty cell; reading
        # `cell_contents` raises ValueError, which the rebinding step must tolerate.
        def make_method():
            def method(self):
                return later  # free variable, never assigned
            return method
            later = None  # pylint: disable=unreachable

        @enforce_class()
        class Thing:
            run = make_method()

        with self.assertRaises(NameError):
            Thing().run()

    def test_unrelated_closure_cells_are_left_alone(self):
        sentinel = object()

        def make_method():
            def method(self):
                return sentinel
            return method

        @enforce_class()
        class Thing:
            run = make_method()

        self.assertIs(Thing().run(), sentinel)


if __name__ == "__main__":
    unittest.main()
