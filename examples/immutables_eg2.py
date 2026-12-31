"""
Example usage of ReadOnlyClassAttr from pyutils_generic.immutables
"""

from pyutils_generic.immutables import ReadOnlyClassAttr

class MyClass:
    CONST_VALUE = ReadOnlyClassAttr(42)

# Attempting to modify the read-only attribute will raise an AttributeError
try:
    MyClass().CONST_VALUE = 100
except AttributeError as e:
    print("MyClass | Instance Write",e)

try:
    MyClass.CONST_VALUE = 100
except AttributeError as e:
    print("MyClass | Class Write",e)
else:
    print("MyClass | Class Write succeeded")


class PaymentValidator:
    MAX_AMOUNT = ReadOnlyClassAttr(10_000)
    SUPPORTED_CURRENCIES = ReadOnlyClassAttr(("USD", "EUR", "INR")) # Notice the use of Tuple & not a List

    def validate(self, amount: int, currency: str) -> bool:
        return currency in self.SUPPORTED_CURRENCIES and 0 < amount <= self.MAX_AMOUNT

try:
    PaymentValidator().MAX_AMOUNT = 20_000
except AttributeError as e:
    print("PaymentValidator | Instance Write", e)

try:
    PaymentValidator().SUPPORTED_CURRENCIES = ("GBP",)
except AttributeError as e:
    print("PaymentValidator | Instance Write", e)