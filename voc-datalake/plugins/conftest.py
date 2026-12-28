"""
Root conftest for all plugin tests.
Sets up paths before any imports happen.
"""
import os
import sys
from unittest.mock import patch

import pytest

# Add lambda directory to path for shared module imports FIRST
# This must happen before any plugin modules are imported
lambda_dir = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'lambda'
)
plugins_dir = os.path.dirname(os.path.abspath(__file__))

# Insert at beginning of path
sys.path.insert(0, lambda_dir)
sys.path.insert(0, plugins_dir)

# Set environment variables BEFORE any imports
os.environ.setdefault('WATERMARKS_TABLE', 'test-watermarks')
os.environ.setdefault('PROCESSING_QUEUE_URL', 'https://sqs.us-east-1.amazonaws.com/123456789/test-queue')
os.environ.setdefault('RAW_DATA_BUCKET', '')
# The deployment-wide runs' and webhooks' shared secret; a run or a delivery in a workspace reads its own plugin's
# parameter, `{WORKSPACE_PARAMETER_PREFIX}/{ws}/credentials/{plugin}`, and config row (decision 19).
# (WORKSPACES_TABLE, the scheduled tick's, is not set here: the users and workspaces APIs read it too in the same
# session; the tick's tests patch base_ingestor's.)
os.environ.setdefault('SECRETS_ARN', 'arn:aws:secretsmanager:us-east-1:123456789:secret:test')
os.environ.setdefault('WORKSPACE_PARAMETER_PREFIX', '/voc/ws')
os.environ.setdefault('BRAND_NAME', 'TestBrand')
os.environ.setdefault('SOURCE_PLATFORM', 'test_source')
os.environ.setdefault('AWS_DEFAULT_REGION', 'us-east-1')
os.environ.setdefault('POWERTOOLS_SERVICE_NAME', 'test-service')
os.environ.setdefault('POWERTOOLS_METRICS_NAMESPACE', 'TestVoC')
os.environ.setdefault('WEBHOOK_SECRET', 'test-webhook-secret')

# Credentials that cannot resolve to a real account, ASSIGNED rather than
# `setdefault`: a developer's or CI runner's exported keys would survive a
# `setdefault`, which is exactly when this belt is needed. Environment keys come
# first in botocore's credential chain, so with these in place nothing later in
# the chain (profile, web identity, container or instance metadata) is consulted.
# Belt to the braces of the fixture below: if a call somehow escapes it, the
# request is signed with these placeholders, never with live credentials. `moto`
# expects exactly these placeholder values.
os.environ.update({
    'AWS_ACCESS_KEY_ID': 'testing',
    'AWS_SECRET_ACCESS_KEY': 'testing',
    'AWS_SESSION_TOKEN': 'testing',
    'AWS_SECURITY_TOKEN': 'testing',
    # Stops botocore reading an EC2/ECS metadata endpoint, which can supply real
    # credentials the four above do not cover.
    'AWS_EC2_METADATA_DISABLED': 'true',
})
# `pop`, not `setdefault`: the point is to DISCARD a value inherited from the
# developer's shell. Emptying the config file while leaving AWS_PROFILE pointing
# into it makes the profile unresolvable, so botocore raises ProfileNotFound the
# first time anything builds a client — and `_shared/audit.py` builds one at
# IMPORT time via Powertools' Tracer, which turns that into collection errors and
# zero tests run. CI never sets a profile, so this lands only on developers.
os.environ.pop('AWS_PROFILE', None)
os.environ.pop('AWS_DEFAULT_PROFILE', None)
os.environ['AWS_CONFIG_FILE'] = os.devnull
os.environ['AWS_SHARED_CREDENTIALS_FILE'] = os.devnull


@pytest.fixture(autouse=True)
def no_real_aws_calls():
    """Fail a plugin test that reaches AWS, rather than letting it succeed quietly.

    Every AWS-touching path in this tree swallows its own errors — `record_failure`
    and `_trip_breaker` in `circuit_breaker.py`, `get_secret` in `shared/aws.py`,
    `emit_audit_event` — so a test that misses a patch does not fail: the call goes
    out, the error is logged and discarded, and the assertion still passes. That is
    how three tests came to issue a real `dynamodb.Query` against whatever account
    the runner was credentialed for, invisibly. `AccessDeniedException` is the
    BENIGN outcome; a laptop or a CI role that does grant DynamoDB gets a genuine
    query and `put_item` against a live `test-watermarks`, and at the breaker's
    threshold a genuine `TRIPPED` row put.

    Enforced at `botocore`'s single choke point rather than by patching each
    `get_*_client` accessor, because the accessors are what a test forgets to patch
    — a guard that shares the omission it is meant to catch is no guard. Raising
    (not returning a mock) is deliberate too: a silent mock would let the test pass
    on a code path nobody meant to exercise, which is the defect, one level up.

    The attempt is BOTH refused and recorded, and the recording is what the failure
    is reported from. Refusing alone is not enough to be loud: the very `except
    Exception` blocks that hid the real call would equally hide this AssertionError,
    leaving a green test that reached for AWS and was quietly stopped. Asserting
    after the test body has finished puts the report somewhere no `except` can
    reach.

    NOT compatible with `moto`'s `mock_aws` or `botocore.stub.Stubber`: both
    intercept this same `_make_api_call` seam, so a call they would have faked is
    refused here with a message that says "real", which is the wrong diagnosis to
    hand someone holding a `mock_aws` context. `moto` is already in
    `requirements-dev.txt` and used under `lambda/`, so this is a likely next step
    rather than a hypothetical. The compatible styles — and what every test in
    `plugins/` uses today — are patching the `get_*_client` / `get_dynamodb_resource`
    accessors, or `patch.object` on a specific method such as
    `CircuitBreaker.record_failure`.

    Yields the record of attempts, so a test whose SUBJECT is this guard can make a
    deliberate call, assert on it, and `.clear()` the list to say the attempt was
    intentional. That is the whole escape hatch — deliberately not a marker that
    disarms the patch, because a disarmed test is one that can still reach a real
    account, which is the thing being prevented. See
    `test_plugin_secret_isolation.py::TestNoPluginTestReachesRealAws`.
    """
    import botocore.client

    attempted = []

    def _refuse(self, operation_name, _api_params):
        call = f"{self.meta.service_model.service_name}.{operation_name}"
        attempted.append(call)
        raise AssertionError(
            f"refused real AWS call: {call}. Patch the client accessor the code "
            "under test resolves through (`get_*_client` / `get_dynamodb_resource`) "
            "or the specific method. Note that `moto`'s mock_aws and "
            "botocore.stub.Stubber also route through this same seam, so neither "
            "can be used to fake a call here."
        )

    with patch.object(botocore.client.BaseClient, '_make_api_call', _refuse):
        yield attempted

    assert not attempted, (
        f"This test attempted real AWS calls: {sorted(set(attempted))}. They were "
        'refused, so nothing reached an account — but patch the boundary the code '
        'under test resolves through. Note that `_shared.circuit_breaker` imports '
        '`get_dynamodb_resource` itself, so patching '
        '`_shared.base_ingestor.get_dynamodb_resource` does NOT cover it; patch '
        '`base_ingestor.CircuitBreaker.record_failure` or '
        '`_shared.circuit_breaker.get_dynamodb_resource` as well.'
    )


@pytest.fixture(autouse=True)
def workspace_parameters_through_get_secret(monkeypatch):
    """A run in a workspace reads its plugin's own credentials parameter and config row (decision 19,
    `_shared/base_ingestor.py` `read_workspace_values`); the plugin tests feed every run's credentials and configs
    through ONE double, the patched `_shared.plugin_secrets.get_secret`, as `scoped_secret(...)` payloads. So here a
    workspace run's read asks that same double for its credentials parameter's NAME
    (`/voc/ws/{ws}/credentials/{plugin}`: what a test asserts it was called with) and keeps only the plugin's own
    `<plugin>_` keys, bare (its `configs` among them, as the real read merges its row in): another plugin's keys in
    the payload are not there, and nothing of the plugin's is "nothing saved". A payload that is not an object is a
    parameter that is not a JSON object (MalformedCredentials). The real read, over an SSM double and a table, is
    tested in `_shared/test/test_base_ingestor_workspace_parameters.py`."""
    from _shared import base_ingestor, plugin_secrets
    from shared.workspace_credentials import MalformedCredentials
    from shared.workspace_ids import credentials_parameter_name
    from shared.ws_repo import WorkspaceScope

    def an_object(payload: object) -> dict:
        # A test's double may return anything, whatever get_secret's annotation says.
        if not isinstance(payload, dict):
            raise MalformedCredentials('a credentials parameter is not a JSON object')
        return payload

    def read(scope: WorkspaceScope, plugin: str, _configs_table: object) -> dict:
        name = credentials_parameter_name(base_ingestor.WORKSPACE_PARAMETER_PREFIX, scope.ws, plugin)
        payload = an_object(plugin_secrets.get_secret(name))
        prefix = f'{plugin}_'
        return {key[len(prefix):]: value for key, value in payload.items()
                if isinstance(key, str) and key.startswith(prefix) and len(key) > len(prefix)}

    monkeypatch.setattr(base_ingestor, 'read_workspace_values', read)


@pytest.fixture(autouse=True)
def every_workspace_is_active(monkeypatch):
    """Every workspace a run or the tick names is active, and a watermark's directory row (`BaseIngestor.
    _list_watermark`, in voc-aggregates, which these suites do not configure) is taken as written, unless a test
    restores the real ones (`_shared/test/test_base_ingestor_workspace_status.py`): there is no voc-workspaces table
    here, and both have their own tests."""
    from _shared import base_ingestor

    monkeypatch.setattr(base_ingestor, 'workspace_active', lambda _scope: True)
    monkeypatch.setattr(base_ingestor.BaseIngestor, '_list_watermark', lambda _self, _scope, _key: None)


@pytest.fixture(autouse=True)
def workspace_brands_are_unset(monkeypatch):
    """A run or a delivery in a workspace carries the workspace's own brand (8.00.00, G22: shared/workspace_brand.py,
    a voc-aggregates read these suites do not configure): here none is set, unless a test restores the real read
    (`_shared/test/test_workspace_brand_on_messages.py`)."""
    from _shared import base_ingestor, base_webhook

    monkeypatch.setattr(base_ingestor, 'workspace_brand_name', lambda _scope: '')
    monkeypatch.setattr(base_webhook, 'workspace_brand_name', lambda _scope: '')


@pytest.fixture(autouse=True)
def the_deployment_is_not_frozen(monkeypatch):
    """The migration's freeze is not set and the deployment has not moved, so a tick runs its deployment-wide run as
    before and no other deployment-wide run is refused (`_shared/base_ingestor.py` `_deployment_frozen`, which reads
    voc-workspaces: none here), unless a test restores the real one
    (`_shared/test/test_base_ingestor_freeze.py`)."""
    from _shared import base_ingestor

    monkeypatch.setattr(base_ingestor, '_deployment_frozen', lambda: None)
    # The webhooks' and the API's write refusals (shared/deployment_freeze.py) read "not frozen" too, without a
    # voc-workspaces read, unless a test puts its own FreezeCache there (_shared/test/test_base_webhook_freeze.py).
    from shared import deployment_freeze

    monkeypatch.setattr(deployment_freeze, 'FREEZE', deployment_freeze.FreezeCache(
        lambda: False, read_mark=lambda: None, read_guard=lambda: None))


@pytest.fixture(autouse=True)
def no_source_profiles():
    """Every plugin message passes the source policy (`_shared/source_policy_gate.py`);
    serve "no profiles configured" from its cache instead of a DynamoDB read. A test
    that needs a profile nests `seeded_source_profiles([...])` inside."""
    from shared.test.source_profile_fixtures import seeded_source_profiles
    with seeded_source_profiles():
        yield
