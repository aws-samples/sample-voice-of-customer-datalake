"""A test's own DynamoDB call made while a Lambda's handler is on the stack (a patched step of a job, an API route or
a worker that seeds a late row, reads what it has written so far, or removes a row meanwhile), without being judged as
that Lambda's role.

lambda/shared/test/strict_iam.py judges a call by the Lambda entry module on the Python stack. A test that patches a
step of the handler and calls DynamoDB inside it is on the handler's stack, so its call is judged as the handler's
role: a write that stands for another Lambda landing meanwhile, or the test's own look at the table, then answers
``AccessDeniedException`` though the handler never makes it. ``as_the_test`` runs the call on a thread of its own, whose
stack holds no entry frame, so it is not judged, and hands back its result (or raises its error on the test's thread).
"""
from __future__ import annotations

import threading
from collections.abc import Callable

__all__ = ['as_the_test']


def as_the_test[T](call: Callable[[], T]) -> T:
    """``call()`` on a thread of its own (not judged as the job's role); its result, or its exception re-raised."""
    results: list[T] = []
    failures: list[Exception] = []

    def run() -> None:
        try:
            results.append(call())
        except Exception as error:  # noqa: BLE001 - handed back and re-raised on the test's own thread below
            failures.append(error)

    thread = threading.Thread(target=run)
    thread.start()
    thread.join()
    if failures:
        raise failures[0]
    return results[0]
