"""
Shared pytest fixtures for Lambda API handler tests.
"""
import json
import os
import sys
from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import pytest

from shared.test.prompt_window import pinned_prompt_window  # noqa: F401 - an autouse fixture, by its name

# Add lambda directory to path for shared module imports
# and lambda/api directory for handler imports
lambda_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
api_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, lambda_dir)
sys.path.insert(0, api_dir)
# This directory too, so helper modules beside the tests (plugin_manifests.py) are
# importable from conftest as well as from the test files — pytest adds it when it
# imports a TEST module, but conftest.py is imported before that happens.
#
# APPENDED, not inserted at 0: this directory holds files named for what they test,
# so putting it first would let a future `json.py` or `logging.py` beside these tests
# shadow the stdlib for the whole suite. Appending cannot shadow anything, and still
# resolves plugin_manifests, which nothing else provides.
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set environment variables BEFORE importing handlers
os.environ['FEEDBACK_TABLE'] = 'test-feedback'
os.environ['AGGREGATES_TABLE'] = 'test-aggregates'
os.environ['CONVERSATIONS_TABLE'] = 'test-conversations'
os.environ['PROJECTS_TABLE'] = 'test-projects'
os.environ['JOBS_TABLE'] = 'test-jobs'
os.environ['AWS_DEFAULT_REGION'] = 'us-east-1'
os.environ['POWERTOOLS_SERVICE_NAME'] = 'test-voc-api'
os.environ['POWERTOOLS_METRICS_NAMESPACE'] = 'TestVoC'
os.environ['ALLOWED_ORIGIN'] = 'http://localhost:5173'
os.environ['SECRETS_ARN'] = 'arn:aws:secretsmanager:us-east-1:123456789012:secret:test-secrets'
os.environ['RAW_DATA_BUCKET'] = 'test-raw-data-bucket'
os.environ['PROCESSING_QUEUE_URL'] = 'https://sqs.us-east-1.amazonaws.com/123456789012/test-queue'
os.environ['USER_POOL_ID'] = 'us-east-1_testpool'


@pytest.fixture(autouse=True)
def _fresh_response_cache():
    """Empty the warm-container read memo (shared/response_cache.py) around every test.

    The memo is process-wide by design, so without this one test's answer could be
    served to the next test that asks the same question with unchanged versions.
    """
    from shared.response_cache import DEFAULT_CACHE
    DEFAULT_CACHE.clear()
    yield
    DEFAULT_CACHE.clear()


@pytest.fixture(autouse=True)
def _handlers_without_the_write_audit(monkeypatch):
    """The handler suites as they were written: no write audit row (shared/write_audit.py, 8.00.00) lands in the tables
    they read whole, and none goes to a table no test made. The audit itself is pinned by
    shared/test/test_write_audit.py (the middleware, behind a resolver) and api/test/test_write_audit_contract.py."""
    from shared import write_audit

    monkeypatch.setattr(write_audit, 'record_write', lambda **_row: None)


@pytest.fixture(autouse=True)
def _users_api_without_workspaces(monkeypatch):
    """The users API as these suites were written for it: no voc-workspaces (a deleted user's memberships are read
    only in test_users_delete_memberships.py, which wires its own table). lambda/conftest.py sets WORKSPACES_TABLE for
    the processor and the aggregator, which require it, so users_handler would otherwise bind a real table."""
    import users_handler  # imported here first, so a test that imports it later never sees the real table

    monkeypatch.setattr(users_handler, 'workspaces_table', None)


@pytest.fixture(autouse=True)
def held_leases():
    """The leases (shared/leases.py, 8.00.00) the users routes and the shared secret's writes hold around a check and
    its write, kept in memory instead of voc-aggregates, with the same rule: one holder per name, a second take a 409
    until the first is given back. So the suites that predate them never reach DynamoDB. Yields the held names (name ->
    holder): a test puts one in to stand for another request holding it. A test of the real rows takes
    ``real_leases``."""
    from shared import leases
    from shared.exceptions import ConflictError

    held: dict[str, str] = {}

    def take(_table, name, *, busy, **_clock):
        if name in held:
            raise ConflictError(busy)
        held[name] = f'holder-{len(held) + 1}'
        return held[name]

    def release(_table, name, holder, **_clock):
        if held.get(name) == holder:
            del held[name]

    with patch.object(leases, 'take', side_effect=take), patch.object(leases, 'release', side_effect=release):
        yield held


@pytest.fixture
def real_leases():
    """The leases as deployed: their rows in the table the route was handed (a nested patch wins over
    ``held_leases``)."""
    from shared import leases

    with patch.object(leases, 'take', _REAL_LEASE_TAKE), patch.object(leases, 'release', _REAL_LEASE_RELEASE):
        yield


def _real_lease_functions():
    from shared import leases
    return leases.take, leases.release


_REAL_LEASE_TAKE, _REAL_LEASE_RELEASE = _real_lease_functions()


@pytest.fixture
def deployment_wide_metrics_request():
    """For cases that call metrics_handler's data helpers directly, outside a request: stand in for what its
    `_workspace_first` middleware sets for a request with no X-Workspace-Id (deployment-wide), since `_ws_scope`
    fails closed when nothing set it. A routed request overwrites the value and Powertools clears it afterwards."""
    import metrics_handler

    metrics_handler.app.append_context(**{metrics_handler.WORKSPACE_CONTEXT_KEY: None})
    yield
    metrics_handler.app.context.pop(metrics_handler.WORKSPACE_CONTEXT_KEY, None)


@pytest.fixture(autouse=True)
def _no_circuit_store():
    """`GET /sources/status`, enable and reset read/clear plugin circuit rows
    (shared/plugin_circuit.py). Default them to "no table" — every circuit closed,
    a clear is a no-op — so the integrations suites that predate the circuit never
    reach DynamoDB. A test that needs rows patches
    `shared.plugin_circuit.get_aggregates_table` itself (a nested patch wins)."""
    with patch('shared.plugin_circuit.get_aggregates_table', return_value=None):
        yield


@pytest.fixture(autouse=True)
def import_run_rows():
    """The import-history rows (shared/import_runs.py) the routes write, captured instead of
    reaching DynamoDB. A test that asserts on the record a route wrote takes this fixture."""
    rows: list[dict] = []
    with patch('shared.import_runs._put_rows', side_effect=lambda _table, items: rows.extend(items)):
        yield rows


def _real_get_ai_mode():
    from shared import ai_mode
    return ai_mode.get_ai_mode


#: The real mode read, taken at import (before any case runs): ``_ai_driven_by_default`` replaces
#: ``ai_mode.get_ai_mode`` with a mock answering the default for every case.
_REAL_GET_AI_MODE = _real_get_ai_mode()


@pytest.fixture
def real_ai_modes(monkeypatch):
    """The way-of-working reads are real: each person's stored ``USERFLAGS#{sub}`` row, in the case's own moto table.
    The autouse mock below (never the module's attribute, which only its own patch sets and restores) answers through
    the real read; monkeypatch puts the mock's ``side_effect`` back after the case, whichever of the two is undone
    first, so nothing outlives it (ai_mode keeps no cache)."""
    from shared import ai_mode

    monkeypatch.setattr(ai_mode.get_ai_mode, 'side_effect', _REAL_GET_AI_MODE)


@pytest.fixture(autouse=True)
def _ai_driven_by_default():
    """The PR/FAQ / PRD AI-writing gate (shared/ai_writing.py) reads the caller's way of
    working from the aggregates table and FAILS CLOSED when it cannot. Default every caller
    to the no-row answer (AI-driven, today's behaviour) so the projects suites that predate
    the gate never reach DynamoDB. A test about the gate patches
    `shared.ai_mode.get_ai_mode` itself (a nested patch wins)."""
    from shared import ai_mode

    with patch('shared.ai_mode.get_ai_mode', return_value=ai_mode.DEFAULT_AI_MODE):
        yield


@pytest.fixture(autouse=True)
def _no_requester_mode_by_default():
    """(8.00.00) A job's start stamps its caller's way of working on the job's config (shared/artifact_ai_mode.py), for
    the leadership view's With AI split. Default it to "not recorded" so the suites that compare a job's config or its
    event field for field keep their shape; test_artifact_ai_mode_routes.py patches it back to the real reader."""
    with patch('shared.artifact_ai_mode.requester_mode', return_value=None):
        yield


@pytest.fixture(autouse=True)
def _fresh_plugin_secret_defaults():
    """Drop `integrations_handler._plugin_secret_defaults`'s process-wide cache after each test.

    monkeypatch restores PLUGIN_SECRET_DEFAULTS when a test ends, but not the parse
    cached from it, so a test that parsed its own value left that plugin list for the
    next test on the worker (a later 400 "not a configured plugin" depended on test
    order). Only cleared when the handler is already imported: importing it here
    would run its module setup for every API test.
    """
    yield
    handler = sys.modules.get('integrations_handler')
    if handler is not None:
        handler._plugin_secret_defaults.cache_clear()
        handler._write_only_fields.cache_clear()


@pytest.fixture(autouse=True)
def _plugin_secret_keys_env(monkeypatch):
    """PLUGIN_SECRET_KEYS as CDK sets it on the integrations Lambda (from the same manifests).

    The credentials GET fails closed without it (500, never a value), so every test sees the
    deployed shape unless it sets its own.
    """
    from plugin_manifests import PLUGIN_SECRET_KEYS
    monkeypatch.setenv('PLUGIN_SECRET_KEYS', json.dumps(PLUGIN_SECRET_KEYS))


@pytest.fixture
def plugin_secret_defaults(monkeypatch):
    """Give the integrations handler the PLUGIN_SECRET_DEFAULTS that CDK sets.

    Any test exercising GET /integrations/status needs this: without it the
    handler knows of no sources and returns {}. The lru_cache is cleared on both
    sides so neither this value nor a previous one leaks between tests.
    """
    # Imported here, after the sys.path setup above has run, which is what
    # makes both resolvable.
    from plugin_manifests import PLUGIN_SECRET_DEFAULTS

    import integrations_handler as h

    monkeypatch.setenv(h.PLUGIN_DEFAULTS_ENV_VAR, json.dumps(PLUGIN_SECRET_DEFAULTS))
    h._plugin_secret_defaults.cache_clear()
    yield PLUGIN_SECRET_DEFAULTS
    h._plugin_secret_defaults.cache_clear()


@pytest.fixture
def feedback_form_handler():
    """The imported `feedback_form_handler` module.

    `sys.path` already carries `lambda/api` (set at the top of this file), so the
    import needs no per-test path juggling. A fixture rather than a module-level
    import so that a test importing it is still what triggers the import, and a
    handler that cannot be imported fails the tests that use it rather than
    collection of the whole file.
    """
    import feedback_form_handler
    return feedback_form_handler


@pytest.fixture
def api_gateway_event():
    """Factory fixture to create API Gateway events."""
    def _create_event(
        method: str = 'GET',
        path: str = '/feedback',
        query_params: dict | None = None,
        body: dict | None = None,
        path_params: dict | None = None,
        headers: dict | None = None,
        resource: str | None = None,
        claims: dict | None = None,
    ):
        # `claims` replaces the authorizer claims wholesale; omitted, the caller
        # is the admin below, so tests that predate per-project permissions are
        # unaffected by the access gate.
        # Auto-generate resource from path if not provided
        # For proxy routes, replace the proxy value with {proxy+}
        if resource is None:
            resource = path
            if path_params and 'proxy' in path_params:
                proxy_value = path_params['proxy']
                resource = path.replace(f'/{proxy_value}', '/{proxy+}')

        return {
            'httpMethod': method,
            'path': path,
            'resource': resource,
            'queryStringParameters': query_params or {},
            'pathParameters': path_params or {},
            'body': json.dumps(body) if body else None,
            'headers': {
                'Content-Type': 'application/json',
                'Authorization': 'Bearer test-token',
                **(headers or {})
            },
            'requestContext': {
                'authorizer': {
                    'claims': claims if claims is not None else {
                        'sub': 'test-user-id',
                        'email': 'test@example.com',
                        'cognito:groups': 'admins'
                    }
                },
                'requestId': 'test-request-id',
                'stage': 'test'
            },
            'isBase64Encoded': False
        }
    return _create_event


@pytest.fixture
def existing_project():
    """`projects_handler` sees exactly one project, `proj-123`, as existing.

    The id every handler test addresses by convention. Tests about a MISSING
    project (404 before any job row) do not use this fixture.
    """
    from handler_events_fixtures import project_meta_table

    with patch('projects_handler.get_projects_table', return_value=project_meta_table('proj-123')):
        yield


@pytest.fixture
def lambda_context():
    """Create a mock Lambda context."""
    context = MagicMock()
    context.function_name = 'test-voc-api'
    context.memory_limit_in_mb = 256
    context.invoked_function_arn = 'arn:aws:lambda:us-east-1:123456789012:function:test-voc-api'
    context.aws_request_id = 'test-request-id-12345'
    context.get_remaining_time_in_millis.return_value = 30000
    return context


@pytest.fixture
def sample_feedback_item():
    """Create a sample feedback item for testing."""
    return {
        'pk': 'SOURCE#webscraper',
        'sk': 'FEEDBACK#test-123',
        'feedback_id': 'test-123',
        'source_platform': 'webscraper',
        'source_id': 'review-456',
        'original_text': 'Great product, love the features!',
        'sentiment_label': 'positive',
        'sentiment_score': 0.85,
        'category': 'product_quality',
        'urgency': 'low',
        'date': datetime.now(UTC).strftime('%Y-%m-%d'),
        'source_created_at': datetime.now(UTC).isoformat(),
        'processed_at': datetime.now(UTC).isoformat(),
    }


@pytest.fixture
def sample_feedback_items(sample_feedback_item):
    """Create multiple sample feedback items."""
    items = [sample_feedback_item]
    items.append({
        **sample_feedback_item,
        'pk': 'SOURCE#manual_import',
        'sk': 'FEEDBACK#test-456',
        'feedback_id': 'test-456',
        'source_platform': 'manual_import',
        'original_text': 'Delivery was slow, disappointed.',
        'sentiment_label': 'negative',
        'sentiment_score': -0.65,
        'category': 'delivery',
        'urgency': 'high',
    })
    return items
