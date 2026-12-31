"""
Example for ReadOnlyClassAttr usage with enforce_class and make_enforcer_meta
"""

from pyutils_generic.immutables import ReadOnlyClassAttr, enforce_class, make_enforcer_meta


def test_1() -> None:
    print("-"*10,"Test 1","-"*10)

    @enforce_class(required_instance_methods=("validate",))
    class PaymentValidator:
        MAX_AMOUNT = ReadOnlyClassAttr(10_000)
        SUPPORTED_CURRENCIES = ReadOnlyClassAttr(("USD", "EUR", "INR"))

        def validate(self, amount: int, currency: str) -> bool:
            return currency in self.SUPPORTED_CURRENCIES and 0 < amount <= self.MAX_AMOUNT

    try:
        PaymentValidator.MAX_AMOUNT = 1  # -> raises AttributeError (via GuardedMeta.__setattr__)
    except AttributeError as e:
        print("Class write:", e)

    validator = PaymentValidator()
    try:
        validator.MAX_AMOUNT = 1  # -> raises AttributeError (via ReadOnlyClassAttr.__set__)
    except AttributeError as e:
        print("Instance write:", e)

    try:
        del PaymentValidator.MAX_AMOUNT  # -> raises AttributeError (via GuardedMeta.__delattr__)
    except AttributeError as e:
        print("Class delete:", e)
    try:
        del validator.MAX_AMOUNT  # -> raises AttributeError (via ReadOnlyClassAttr.__delete__)
    except AttributeError as e:
        print("Instance delete:", e)
    print("-"*28)


def test_2() -> None:

    # read_only_vars=() leaves plain attrs unlocked by default, while ReadOnlyClassAttr
    # attributes are automatically detected and locked on both class and instance.
    WorkerMeta = make_enforcer_meta(
        name="WorkerMeta",
        required_instance_methods=("run",),
        read_only_vars=(),
    )


    class SyncWorker(metaclass=WorkerMeta):
        MAX_RETRIES = ReadOnlyClassAttr(3)
        DEFAULT_TIMEOUT = ReadOnlyClassAttr(15.0)
        retry_delay = 1.0  # Plain class attribute: not in read_only_vars and not a descriptor

        def run(self, job_id: str) -> str:
            return f"ran {job_id} (retries={self.MAX_RETRIES}, timeout={self.DEFAULT_TIMEOUT}, delay={self.retry_delay})"
    
    print("-"*10,"Test 2","-"*10)
    worker = SyncWorker()
    print(worker.run("JOB-42"))

    # Unlocked plain class attribute can still be updated
    SyncWorker.retry_delay = 2.5
    print("Updated retry_delay:", SyncWorker.retry_delay)

    # Auto-detected ReadOnlyClassAttr is blocked on the class
    try:
        SyncWorker.MAX_RETRIES = 10  # type: ignore[assignment]
    except AttributeError as exc:
        print("Class write blocked:", exc)

    # Auto-detected ReadOnlyClassAttr is also blocked on an instance
    try:
        worker.DEFAULT_TIMEOUT = 1.0  # type: ignore[misc]
    except AttributeError as exc:
        print("Instance write blocked:", exc)

    # Deleting an auto-detected ReadOnlyClassAttr on the class is blocked
    try:
        del SyncWorker.MAX_RETRIES
    except AttributeError as exc:
        print("Class delete blocked:", exc)
    try:
        del worker.DEFAULT_TIMEOUT
    except AttributeError as exc:
        print("Instance delete blocked:", exc)
    
    print("-"*28)

if __name__ == "__main__":
    print("="*28)
    test_1()
    print("="*28)
    test_2()
    print("="*28)