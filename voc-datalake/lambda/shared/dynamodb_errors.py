"""Classify DynamoDB errors. Standard library only (no boto3, no powertools, no other app module), so the
self-contained bundles import it too: the product-doc extractor ships it beside its handler
(lib/stacks/core-stack.ts PRODUCT_DOC_EXTRACTOR_FILES). Everything else reaches it through shared.aws.
"""
from __future__ import annotations


def is_conditional_check_failure(error: Exception) -> bool:
    """True for DynamoDB's ConditionalCheckFailedException, however it arrives.

    The error CODE in the response is the dependable signal — boto3's resource
    layer raises a dynamically-built ClientError subclass, so its type name is a
    botocore implementation detail. The type name is checked as well because a
    test double raises the named exception with no response payload.

    ONE copy, here, because every conditional write in this app needs the same
    predicate and each caller reaches it through a different failure path: a
    refused write is the EXPECTED outcome of a guarded update (a decrement with
    nothing to decrement, a status write against a record already terminal), so
    misclassifying it swallows a real error or raises on a benign one. A second
    copy is how the next arrival path for this exception gets fixed in one place
    and missed in the other.
    """
    response = getattr(error, 'response', None)
    code = (response.get('Error') or {}).get('Code') if isinstance(response, dict) else None
    return (code == 'ConditionalCheckFailedException'
            or type(error).__name__ == 'ConditionalCheckFailedException')
