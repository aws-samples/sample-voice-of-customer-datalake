"""A PR/FAQ's or a PRD's feedback filters are read once (7.617.00, shared/document_feedback.py): the route's pre-check
and the job's read take the same sources, categories, window, date basis and captured scope from one doc_config, so
an input cannot reach one and not the other; and the job bounds the window as the route does.
"""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest

import projects
from jobs.document_generator import handler
from shared import category_access
from shared.feedback import context_query_args
from shared.test.deployment_tables import empty_deployment_tables  # noqa: F401 - a fixture, by its name

pytestmark = pytest.mark.usefixtures('empty_deployment_tables')

#: The 200 K-token window every allowlisted model has (as jobs/document_generator/test/conftest.py pins it).
CONTEXT_WINDOW_TOKENS = 200_000

DOC_CONFIG: dict[str, Any] = {
    'feedback_sources': ['web'], 'feedback_categories': ['delivery'], 'days': 45, 'date_basis': 'REVIEW',
    category_access.SCOPE_CONFIG_KEY: {'all': False, 'categories': ['delivery', 'billing']},
}


def _job_read(doc_config: dict[str, Any]) -> dict[str, Any]:
    """The keyword arguments the job's read sends ``query_feedback_by_date`` (its limit and workspace left out)."""
    with patch.object(handler, 'surface_context_window_tokens', return_value=CONTEXT_WINDOW_TOKENS), \
            patch.object(handler, 'query_feedback_by_date', return_value=[]) as fetch:
        handler._feedback_context(MagicMock(), doc_config, workspace=None)
    kwargs = dict(fetch.call_args.kwargs)
    kwargs.pop('limit')
    kwargs.pop('workspace')
    return kwargs


def _route_filters(doc_config: dict[str, Any]) -> dict[str, Any]:
    """The filters the route's pre-check reads for ``doc_config`` (its probe doubled)."""
    with patch.object(projects, 'feedback_exists', return_value=True) as probe:
        projects.ensure_document_feedback(doc_config, [], workspace=None)
    return probe.call_args.args[0]


@pytest.mark.parametrize('doc_config', [DOC_CONFIG, {}, {'days': '60'}, {'feedback_sources': []}],
                         ids=['every-input', 'none', 'a-string-window', 'no-source'])
def test_the_job_reads_what_the_routes_check_read(doc_config):
    assert _job_read(doc_config) == context_query_args(_route_filters(doc_config))


@pytest.mark.parametrize(('days', 'read'), [('45', 45), (99999, 9999), (None, 30)])
def test_the_job_bounds_its_window_as_the_route_does(days, read):
    """A stored window the route would bound (a string, past the cap, absent) is read bounded: the job no longer passes
    the raw value on."""
    assert _job_read({'days': days})['days'] == read
