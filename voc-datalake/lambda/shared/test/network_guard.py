"""A pytest plugin that fails a test whose run sends a real HTTP request through botocore (7.626.00).

validate.sh's pytest step loads it (``PYTEST_PLUGINS=shared.test.network_guard``, the lambda folder on
``PYTHONPATH``), in every xdist worker and in a child pytest that inherits the environment. moto, a ``Stubber`` and
the suite's mocks answer a request before botocore sends it, so a request that reaches ``URLLib3Session.send`` is one
nothing mocked. With the suite's fake key AWS would refuse it, but a unit test makes no AWS call: the request is
refused here, before any socket opens (the caller sees an ``EndpointConnectionError``, as with no network), and the
test's phase (setup, call or teardown) fails, naming each request, whatever the code under test did with the error. A
phase that failed of its own keeps its own error, the guard's words added to it as a note. A request made while a
module is collected (an import-time client call) fails that module's collection.

It sees botocore's sends only: a request through urllib, http.client or a socket of its own is not refused (a
socket-level guard is a follow-up). plugins/conftest.py's ``no_real_aws_calls`` stays the stricter rule for the
plugins' tests (it refuses every botocore call, moto's included, outside a mock).

To fix a test it names: mock the client (moto's ``mock_aws``, a ``Stubber``, ``shared.test.deployment_tables``'
``empty_deployment_tables`` for the deployment's tables, its ``patch_built_clients`` for a client a module built
before moto), or unset the name of the table it reads.
"""
from __future__ import annotations

from collections.abc import Generator
from typing import Any, NoReturn

import botocore.exceptions
import botocore.httpsession
import pytest

#: The requests refused so far in this process, in order: ``"<METHOD> <url without its query>"``.
SENT: list[str] = []


def _refuse(self: Any, request: Any) -> NoReturn:  # noqa: ARG001 - botocore's signature
    SENT.append(f'{request.method} {str(request.url).split("?", 1)[0]}')
    raise botocore.exceptions.EndpointConnectionError(endpoint_url=request.url)


def pytest_configure() -> None:
    botocore.httpsession.URLLib3Session.send = _refuse


def refusal(sent: list[str]) -> str:
    """The words a failed phase carries for the requests ``sent`` in it."""
    shown = '; '.join(sent[:3]) + (f'; and {len(sent) - 3} more' if len(sent) > 3 else '')
    return (f'network guard: this test sent {len(sent)} real HTTP request(s) through botocore that no mock answered '
            f'({shown}). A unit test makes no AWS call: mock the client (mock_aws, a Stubber, '
            'empty_deployment_tables, patch_built_clients) or unset the name of the table it reads.')


def _guarded() -> Generator[None, Any, Any]:
    """A phase's wrapper: the phase's own failure keeps its error (the requests it sent added as a note); a phase that
    passed and sent fails, naming them."""
    start = len(SENT)
    try:
        result = yield
    except BaseException as error:
        if SENT[start:]:
            error.add_note(refusal(SENT[start:]))
        raise
    if SENT[start:]:
        pytest.fail(refusal(SENT[start:]), pytrace=False)
    return result


@pytest.hookimpl(wrapper=True)
def pytest_runtest_setup() -> Generator[None, Any, Any]:
    return (yield from _guarded())


@pytest.hookimpl(wrapper=True)
def pytest_runtest_call() -> Generator[None, Any, Any]:
    return (yield from _guarded())


@pytest.hookimpl(wrapper=True)
def pytest_runtest_teardown() -> Generator[None, Any, Any]:
    return (yield from _guarded())


@pytest.hookimpl(wrapper=True)
def pytest_make_collect_report() -> Generator[None, pytest.CollectReport, pytest.CollectReport]:
    """A collector (a module's import) that sent fails its collection, naming the requests."""
    start = len(SENT)
    report = yield
    if not SENT[start:] or report.failed:
        return report
    return pytest.CollectReport(report.nodeid, 'failed', refusal(SENT[start:]), report.result)
