"""Test fixtures for document generator job."""

from unittest.mock import patch

import pytest

# Import shared fixtures
from jobs.conftest import *  # noqa: F403 — every shared job fixture

# The 200 K-token window every allowlisted model has (shared/model_config.py).
TEST_CONTEXT_WINDOW_TOKENS = 200_000


@pytest.fixture(autouse=True)
def fixed_context_window():
    """Pin the feedback budget's model window so no test resolves the live model.

    `_feedback_context` sizes the fetch from the 'documents' surface's model,
    which otherwise reads the settings item from DynamoDB with real credentials.
    """
    with patch('jobs.document_generator.handler.surface_context_window_tokens',
               return_value=TEST_CONTEXT_WINDOW_TOKENS):
        yield


@pytest.fixture(autouse=True)
def project_reads_by_prefix(request):
    """The shared table mock answers a ``begins_with`` query as DynamoDB does: of the rows a test set as the query's
    answer, those under its prefix (the job reads one query per prefix, handler ``_project_rows``), so a row with an
    ``sk`` comes back for its own prefix only. A row with no ``sk`` is kept for every query (the prototype tests' rows
    carry none, and the handler reads them by ``sk``); a test that sets its own ``side_effect`` replaces this."""
    if 'mock_dynamodb' not in request.fixturenames:
        yield
        return
    from shared.test.prefix_reads import sk_prefix

    table = request.getfixturevalue('mock_dynamodb')['table']

    def answer(**kwargs):
        given = table.query.return_value
        condition = kwargs.get('KeyConditionExpression')
        prefix = sk_prefix(condition) if condition is not None else ''
        if not prefix or not isinstance(given, dict):
            return given
        items = [row for row in given.get('Items', []) if 'sk' not in row or str(row['sk']).startswith(prefix)]
        return {**given, 'Items': items}

    table.query.side_effect = answer
    yield


@pytest.fixture(autouse=True)
def no_company_knowledge():
    """No test reads company context or memories from a real table: the shared
    grounding answers empty unless a test patches it (test_company_knowledge.py)."""
    from shared.grounding import Grounding
    with patch('jobs.document_generator.handler.shared_grounding', return_value=Grounding()) as grounding:
        yield grounding


@pytest.fixture
def one_review():
    """One review in the job's feedback window: a document that keeps the feedback on and reads nothing else is
    refused when none is found (7.617.00), so a test of the generation itself has one."""
    from jobs.test.project_tables_fixtures import negative_webscraper_reviews
    with patch('jobs.document_generator.handler.query_feedback_by_date',
               return_value=negative_webscraper_reviews(1)) as fetch:
        yield fetch


@pytest.fixture
def prd_generation_event(sample_job_event):
    """Sample PRD generation job event."""
    return {
        **sample_job_event,
        'doc_config': {
            'doc_type': 'prd',
            'title': 'Test PRD',
            'feature_idea': 'Improve user onboarding flow',
            'data_sources': {
                'feedback': True,
                'personas': True,
                'documents': False,
            },
            'days': 30,
        }
    }


@pytest.fixture
def prfaq_generation_event(sample_job_event):
    """Sample PR-FAQ generation job event."""
    return {
        **sample_job_event,
        'doc_config': {
            'doc_type': 'prfaq',
            'title': 'Test PR-FAQ',
            'feature_idea': 'New mobile app feature',
            'data_sources': {
                'feedback': True,
                'personas': True,
            },
            'customer_questions': [
                'Small business owners',
                'They struggle with inventory management',
                'Save 10 hours per week',
                'Customer interviews and feedback',
                'Simple mobile-first experience',
            ],
            'days': 30,
        }
    }
