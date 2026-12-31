from pyutils_generic.schema import JsonDictValidator

class MyValidator(JsonDictValidator):
    VALIDATION_SPECIFICATION = {
        'name': (True, str, ...),
        'age': (True, int, ...),
    }

    def validate(self, json_payload: dict, logger=None, message_wrapper=None):
        super().validate(json_payload, logger=logger, message_wrapper=message_wrapper)

class MyValidator2(JsonDictValidator):
    VALIDATION_SPECIFICATION = {
        'name': (True, str, ...),
        'age': (True, int, ...),
        'email': (False, str, 'unknown@example.com'),  # optional, with a default
    }

    def validate(self, json_payload: dict, logger=None, message_wrapper=None):
        super().validate(json_payload, logger=logger, message_wrapper=message_wrapper)

class MyValidator3(JsonDictValidator):
    VALIDATION_SPECIFICATION = {
        'name': (True, str, ...),
        'age': (True, int, ...),
        'email': (False, str, ...),
    }

    def validate(self, json_payload: dict, logger=None, message_wrapper=None):
        super().validate(json_payload, logger=logger, message_wrapper=message_wrapper)

class MyValidator4(JsonDictValidator):
    VALIDATION_SPECIFICATION = {
        'name': (True, str, ...),
        'age': (True, int, ...),
        'email': (False, str, ...),
    }

if __name__ == "__main__":

    print('\n','Test-1', 'Starting')
    try:
        validator = MyValidator()
        test_payload = {
            'name': 'Alice',
            # 'age': 30
        }
        validator.validate(test_payload)
    except JsonDictValidator.SchemaViolation as e:
        print('Test-1', f'Validation failed as expected (missing `age`): \n\t{e}')
    else:
        print('Test-1', 'Unexpected: validation succeeded')

    print('\n','Test-2', 'Starting')
    try:
        validator2 = MyValidator2()
        test_payload2 = {
            'name': 'Bob',
            'age': 25,
            # 'email': 'bob@example.com'
        }
        validator2.validate(test_payload2)
    except JsonDictValidator.SchemaViolation as e:
        print('Test-2', f'Validation failed: \n\t{e}')
    else:
        print('Test-2', 'Validation succeeded')
        print('Test-2', 'resultant data (default filled in):', test_payload2)

    print('\n','Test-3', 'Starting')
    try:
        validator3 = MyValidator3()
        test_payload3 = {
            'name': 'Charlie',
            'age': 40,
            # 'email': 'charlie@example.com'
        }
        validator3.validate(test_payload3)
    except JsonDictValidator.SchemaViolation as e:
        print('Test-3', f'Validation failed: \n\t{e}')
    else:
        print('Test-3', 'Validation succeeded')
        print('Test-3', 'resultant data:', test_payload3)

    print('\n','Test-4', 'Starting')
    try:
        validator4 = MyValidator4()
        test_payload4 = {
            'name': 'Diana',
            'age': 28,
        }
        validator4.validate(test_payload4)
    except JsonDictValidator.SchemaViolation as e:
        print('Test-4', f'Validation failed: \n\t{e}')
    else:
        print('Test-4', 'Validation succeeded')
        print('Test-4', 'resultant data:', test_payload4)