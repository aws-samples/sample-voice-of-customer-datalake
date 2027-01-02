"""botocore errors in DynamoDB's own shapes, for the suites that make a fake or a patched call fail."""
from __future__ import annotations

from botocore.exceptions import ClientError


def transaction_cancelled(*codes: str) -> ClientError:
    """A ``TransactWriteItems`` refused: ``TransactionCanceledException`` with one cancellation reason per item, each
    of ``codes`` (``'None'`` for an item that did not fail)."""
    return ClientError({'Error': {'Code': 'TransactionCanceledException', 'Message': 'cancelled'},
                        'CancellationReasons': [{'Code': code} for code in codes]}, 'TransactWriteItems')
