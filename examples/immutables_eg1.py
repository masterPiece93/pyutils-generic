"""
Example usage of immutables.py
"""

from typing import Any

from pyutils_generic.immutables import make_enforcer_meta


# ===========================================================
# make_enforcer_meta
# * Practical Example for Event Handler Metaclass Enforcement
# ===========================================================

# 1. Create a specialized metaclass for event handlers:
#    - Must define or inherit instance method `handle`
#    - Locks only explicit routing/policy constants (`EVENT_TYPE`, `MAX_RETRIES`)
EventHandlerMeta = make_enforcer_meta(
    name="EventHandlerMeta",
    required_instance_methods=("handle",),
    read_only_vars=("EVENT_TYPE", "MAX_RETRIES"),
    allow_inherited_methods=True,
)


# 2. Define concrete handlers
class OrderCreatedHandler(metaclass=EventHandlerMeta):
    EVENT_TYPE = "order.created"
    MAX_RETRIES = 3

    def __init__(self, mailer: Any) -> None:
        self.mailer = mailer

    def handle(self, event: dict[str, Any]) -> str:
        order_id = event["order_id"]
        self.mailer.send(f"Confirmation sent for order {order_id}")
        return f"processed:{order_id}"


# 3. Runtime usage & enforcement checks
class DummyMailer:
    def send(self, msg: str) -> None:
        print(f"[MAIL] {msg}")


def run_demo() -> None:
    handler = OrderCreatedHandler(DummyMailer())
    print(handler.handle({"order_id": "ORD-1042"}))

    # Accidental runtime mutation of routing constant is caught early
    try:
        OrderCreatedHandler.EVENT_TYPE = "order.cancelled"  # type: ignore[misc]
    except AttributeError as exc:
        print("Blocked mutation:", exc)

    # Misconfigured handler (missing `handle` or using @staticmethod) fails at import/class definition time
    try:
        class BrokenHandler(metaclass=EventHandlerMeta):
            EVENT_TYPE = "order.failed"
            MAX_RETRIES = 1

            @staticmethod
            def handle(event: dict[str, Any]) -> None:
                pass
    except TypeError as exc:
        print("Blocked invalid handler:", exc)


if __name__ == "__main__":
    """
    Why This Fits Real Projects
        - Fail-fast contract checks: Invalid handlers (such as someone accidentally writing @staticmethod def handle(...) or forgetting handle) fail when the module loads rather than failing later when a specific event arrives in production.

        - Protecting routing metadata: Locking EVENT_TYPE and MAX_RETRIES prevents accidental monkey-patching in tests or helper utilities from silently altering dispatch behavior.

        - Instance state stays normal: Locking class attributes does not freeze instance attributes like self.mailer or per-instance counters, so stateful handlers still work naturally.
    """
    run_demo()