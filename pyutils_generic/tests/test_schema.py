"""Regression tests for the precompiled schema validator."""
import unittest

from pyutils_generic.schema import JsonDictValidator, ValidatorMeta


class TestValidatorMetaV2(unittest.TestCase):
    def test_inherited_instance_validate_is_allowed(self):
        class Validator(JsonDictValidator):
            VALIDATION_SPECIFICATION = {"value": (True, int, None)}

        Validator().validate({"value": 1})

    def test_static_validate_is_rejected(self):
        with self.assertRaises(TypeError):
            class StaticValidator(JsonDictValidator):
                @staticmethod
                def validate(payload):
                    return payload

    def test_class_validate_is_rejected(self):
        with self.assertRaises(TypeError):
            class ClassValidator(JsonDictValidator):
                @classmethod
                def validate(cls, payload):
                    return payload

    def test_specs_are_snapshotted_at_class_creation(self):
        specs = {"value": (True, int, None)}

        class Validator(JsonDictValidator):
            VALIDATION_SPECIFICATION = specs

        specs["late"] = (True, str, None)
        payload = {"value": 1, "late": "ignored?"}
        with self.assertRaises(JsonDictValidator.SchemaViolation):
            Validator().validate(payload)

        Validator().validate({"value": 1})

    def test_invalid_schema_types_fail_at_class_creation(self):
        invalid_specs = (
            {"value": (True, "int", None)},
            {"value": (True, list, None, {"nested": (True, int, None)})},
            {"value": (True, list, None, [str])},
            {"value": (False, list, {})},
        )
        for index, spec in enumerate(invalid_specs):
            with self.subTest(index=index):
                with self.assertRaises((TypeError, ValueError)):
                    ValidatorMeta(f"Invalid{index}", (JsonDictValidator,), {
                        "VALIDATION_SPECIFICATION": spec,
                    })

    def test_non_callable_formatter_fails_at_class_creation(self):
        with self.assertRaises(TypeError):
            ValidatorMeta("BadFormatter", (JsonDictValidator,), {
                "VALIDATION_SPECIFICATION": {"value": (True, str, None)},
                "FORMATTERS": {"value": "not callable"},
            })


class TestCompiledValidationV2(unittest.TestCase):
    def test_mutable_defaults_are_isolated_and_snapshotted(self):
        default = []

        class Validator(JsonDictValidator):
            VALIDATION_SPECIFICATION = {
                "id": (True, int, None),
                "items": (False, list, default),
            }

        default.append("source mutation")
        first = {"id": 1}
        second = {"id": 2}
        Validator().validate(first)
        Validator().validate(second)

        first["items"].append("first only")
        self.assertEqual(first["items"], ["first only"])
        self.assertEqual(second["items"], [])

    def test_ellipsis_omits_missing_optional_key(self):
        class Validator(JsonDictValidator):
            VALIDATION_SPECIFICATION = {
                "required": (True, int, None),
                "omitted": (False, str, ...),
            }

        payload = {"required": 1}
        Validator().validate(payload)
        self.assertNotIn("omitted", payload)

    def test_empty_payload_populates_all_optional_schema(self):
        class Validator(JsonDictValidator):
            VALIDATION_SPECIFICATION = {
                "count": (False, int, 0),
                "name": (False, str, "unknown"),
            }

        payload = {}
        Validator().validate(payload)
        self.assertEqual(payload, {"count": 0, "name": "unknown"})

    def test_empty_payload_still_rejects_required_fields(self):
        class Validator(JsonDictValidator):
            VALIDATION_SPECIFICATION = {"value": (True, int, None)}

        with self.assertRaises(JsonDictValidator.SchemaViolation):
            Validator().validate({})

    def test_formatter_result_is_type_checked(self):
        class Validator(JsonDictValidator):
            VALIDATION_SPECIFICATION = {"value": (True, int, None)}
            FORMATTERS = {"value": lambda value: str(value)}

        with self.assertRaises(JsonDictValidator.SchemaViolation):
            Validator().validate({"value": 1})

    def test_nested_defaults_are_applied(self):
        class Validator(JsonDictValidator):
            VALIDATION_SPECIFICATION = {
                "meta": (True, dict, None, {
                    "tags": (False, list, []),
                    "name": (False, str, ...),
                }),
            }

        payload = {"meta": {}}
        Validator().validate(payload)
        self.assertEqual(payload, {"meta": {"tags": []}})


if __name__ == "__main__":
    unittest.main()
