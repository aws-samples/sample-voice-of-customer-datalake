"""A stand-in for ``cloudformation.describe_stacks``, shared by the deploy-time seeds' suites (moto cannot hold a stack
mid-create)."""
from datetime import UTC, datetime, timedelta
from typing import Any, ClassVar


class StackDescriptions:
    """``cloudformation.describe_stacks`` answering one stack, ``stack_id`` (set by each suite's subclass), no stack
    (``missing``) or raising ``error``; and the calls it got. A stack made five minutes ago unless ``created`` says
    when."""

    stack_id: ClassVar[str]

    def __init__(self, status: str = 'CREATE_IN_PROGRESS', created: datetime | None = None,
                 error: Exception | None = None, *, missing: bool = False):
        self.status, self.created, self.error, self.missing = status, created, error, missing
        self.calls: list[dict[str, Any]] = []

    def describe_stacks(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        if self.missing:
            return {'Stacks': []}
        created = self.created or datetime.now(UTC) - timedelta(minutes=5)
        return {'Stacks': [{'StackName': 'VocCoreStack', 'StackId': self.stack_id, 'StackStatus': self.status,
                            'CreationTime': created}]}
