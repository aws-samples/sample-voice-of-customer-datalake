"""
Root pytest configuration for Lambda tests.

This conftest sets up the environment consistently for all tests,
preventing conflicts between different test directories.
"""
import json
import os
import sys
from typing import Any
from unittest.mock import patch

import pytest

# Remove the repo's layer build output (lambda/layers/*/python, from scripts/build-layers.sh) from sys.path:
# it holds Linux/arm64 builds (pydantic_core etc.) that would shadow the venv. Only paths INSIDE this repo's
# lambda/layers directory: a substring test also dropped the venv's site-packages whenever the checkout path
# itself contained "layers/" (e.g. a worktree named "k1-layers").
_LAYERS_DIR = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'layers'))


def without_layer_builds(paths: list[str], layers_dir: str) -> list[str]:
    """``paths`` minus the entries inside ``layers_dir`` (by real path, never by substring)."""
    return [p for p in paths if os.path.commonpath([os.path.realpath(p or '.'), layers_dir]) != layers_dir]


sys.path = without_layer_builds(sys.path, _LAYERS_DIR)

# Set environment variables BEFORE any module imports
# These are the common environment variables needed by all handlers
os.environ.setdefault('AWS_DEFAULT_REGION', 'us-east-1')

# NEVER reach a real AWS account from a unit test. A fixture that runs before
# moto's mock starts (or a client cached from outside it) would otherwise sign
# requests with the developer's own credentials — that once created a real SQS
# queue. Forced, not setdefault: the developer's shell credentials must lose.
for _credential in ('AWS_PROFILE', 'AWS_DEFAULT_PROFILE', 'AWS_SESSION_TOKEN', 'AWS_SECURITY_TOKEN'):
    os.environ.pop(_credential, None)
os.environ['AWS_ACCESS_KEY_ID'] = 'testing'
os.environ['AWS_SECRET_ACCESS_KEY'] = 'testing'
os.environ['AWS_CONFIG_FILE'] = os.devnull
os.environ['AWS_SHARED_CREDENTIALS_FILE'] = os.devnull
os.environ['AWS_EC2_METADATA_DISABLED'] = 'true'
os.environ.setdefault('POWERTOOLS_SERVICE_NAME', 'test-voc')
os.environ.setdefault('POWERTOOLS_METRICS_NAMESPACE', 'TestVoC')
os.environ.setdefault('FEEDBACK_TABLE', 'test-feedback')
os.environ.setdefault('AGGREGATES_TABLE', 'test-aggregates')
# Required by the processor and the aggregator (a workspace's status check, lambda/shared/ws_repo.py
# workspace_is_active); their suites stand in for the check (processor/test, aggregator/test conftest.py).
os.environ.setdefault('WORKSPACES_TABLE', 'test-workspaces')
os.environ.setdefault('CONVERSATIONS_TABLE', 'test-conversations')
os.environ.setdefault('PROJECTS_TABLE', 'test-projects')
os.environ.setdefault('JOBS_TABLE', 'test-jobs')
os.environ.setdefault('ALLOWED_ORIGIN', 'http://localhost:5173')
os.environ.setdefault('SECRETS_ARN', 'arn:aws:secretsmanager:us-east-1:123456789012:secret:test-secrets')
os.environ.setdefault('RAW_DATA_BUCKET', 'test-raw-data-bucket')
os.environ.setdefault('PROCESSING_QUEUE_URL', 'https://sqs.us-east-1.amazonaws.com/123456789012/test-queue')
os.environ.setdefault('USER_POOL_ID', 'us-east-1_testpool')
# What the processing stack renders from the manifests' `capabilities.updatesItems`
# (pinned against plugins/*/manifest.json by shared/test/test_source_update_capability.py).
os.environ.setdefault('UPDATE_CAPABLE_SOURCES', '["github_issues"]')

# Add lambda directory to path for shared module imports
lambda_dir = os.path.dirname(os.path.abspath(__file__))
if lambda_dir not in sys.path:
    sys.path.insert(0, lambda_dir)


# ── CloudFront URL signing (issue #229) ──────────────────────────────────────
# `/avatars/*` and `/prototypes/*` are restricted by a trusted key group, so
# every URL handed to a browser is signed. Signing FAILS CLOSED: with no key
# configured the helpers return None rather than an unsigned URL. Tests that
# expect a URL therefore have to opt in via the `cdn_signing_configured`
# fixture; tests that omit it are exercising the fail-closed path, which is the
# behavior worth defaulting to.
SIGNING_PARAMETER = '/voc/cdn/signing-key'
SIGNING_KEY_PAIR_ID = 'K2TESTKEYPAIRID'


# NOTE: shared.avatar's client-cache reset fixture deliberately lives in
# lambda/shared/test/conftest.py, not here. At this level it was autouse for every Python
# test in the repo, so ~1,400 tests imported shared.avatar for the benefit of about ten,
# and any import-time problem in that module would have failed collection for the whole
# suite — which matters because shared.avatar keeps a deliberately narrow import graph
# (it has its own guard test that importing it must not pull in `cryptography`).


@pytest.fixture(autouse=True)
def _strict_dynamodb_queries(monkeypatch):
    """moto made production-faithful for two rules it does not enforce.

    - A Query FilterExpression on a key attribute -> ValidationException (the
      /memory 502). See shared/test/strict_dynamodb.py.
    - A Lambda calling a DynamoDB action its role lacks -> AccessDeniedException
      (the memory-scanner outage), for every Python Lambda role. See shared/test/strict_iam.py.
    """
    from shared.test import strict_dynamodb, strict_iam

    strict_dynamodb.install(monkeypatch)
    strict_iam.install(monkeypatch)


@pytest.fixture(autouse=True)
def _review_date_index_not_ready(monkeypatch):
    """Every scope reads as not backfilled (shared/review_date_index.py ``index_ready``), with no table read.

    The readiness mark is read once per warm container from voc-aggregates; in a test without that table the read
    would go to an endpoint that does not exist. So review-date reads walk the import days, as before 8.00.00, unless
    a test opts in: it seeds the module's ``_ready`` cache or patches ``get_aggregates_table`` itself.
    """
    from shared import review_date_index

    review_date_index._ready.clear()
    monkeypatch.setattr(review_date_index, 'get_aggregates_table', lambda: None)
    yield
    review_date_index._ready.clear()


@pytest.fixture(autouse=True)
def _feedback_rekey_and_brand_caches_cold():
    """What a warm container read of the feedback re-key's marks (shared/feedback_rekey.py) and of the workspaces'
    brands (shared/workspace_brand.py) is forgotten around each test, so none reads another test's tables."""
    from shared import feedback_rekey, workspace_brand

    feedback_rekey._done.clear()
    workspace_brand._cache.clear()
    yield
    feedback_rekey._done.clear()
    workspace_brand._cache.clear()


@pytest.fixture(autouse=True)
def _reset_model_cooldowns():
    """Forget per-container model cooldowns between tests.

    shared.model_fallback remembers a model that failed for capacity for five
    minutes, so one test's throttled model would otherwise be skipped by the
    next. Cleared only when the module is already loaded: importing it here
    would pull powertools into every test's collection for no reason.
    """
    yield
    module = sys.modules.get('shared.model_fallback')
    if module is not None:
        module.cooldown_until.clear()


@pytest.fixture(autouse=True)
def _reset_usage_attribution():
    """Forget the Bedrock calls' attribution (shared/usage_meter.py) between tests.

    A handler run in a workspace attributes its context to it (shared/ws_repo.py); a Lambda invocation resets it at
    its start, a test does not, so the next test's model settings would be read as that workspace's
    (shared/model_config.py ``settings_workspace``). Reset only when the module is already loaded, as above."""
    yield
    module = sys.modules.get('shared.usage_meter')
    if module is not None:
        module.attribute(module.UNATTRIBUTED)


@pytest.fixture(autouse=True)
def _deployment_digest_key(monkeypatch):
    """A fixed deployment digest key (shared/deployment_digest.py, 8.00.00): production reads its SSM SecureString, a
    test never does. shared/test/test_deployment_digest.py reads the real reader against moto."""
    from shared import deployment_digest
    monkeypatch.setattr(deployment_digest, '_key', lambda: bytes(range(32)))


@pytest.fixture(autouse=True)
def _reset_log_group_discovery():
    """Forget shared.system_log_sources' cached log-group listing between tests.

    It is kept 5 minutes per (client, sources) in a warm Lambda, so a test reusing a fake and an env within that
    time would otherwise list nothing. Cleared before and after each test (only when the module is loaded).
    """
    _clear_log_group_discovery()
    yield
    _clear_log_group_discovery()


def _clear_log_group_discovery() -> None:
    module = sys.modules.get('shared.system_log_sources')
    if module is not None:
        module.discovered_log_groups.clear()


@pytest.fixture(autouse=True)
def _reset_categories_cache():
    """Forget shared.api's configured-categories cache between tests.

    It is kept 5 minutes per warm Lambda, so a test that read a categories config without, say, `delivery` left
    it for the next test on the same pytest-xdist worker, which then bucketed every `delivery` review under
    `other` (the order-dependent `/metrics/categories` scan-branch failure). Cleared before and after each test
    (only when the module is loaded).
    """
    _clear_categories_cache()
    yield
    _clear_categories_cache()


def _clear_categories_cache() -> None:
    module = sys.modules.get('shared.api')
    if module is not None:
        module.clear_categories_cache()


@pytest.fixture(autouse=True)
def _reset_aggregator_batch_state():
    """Give the aggregator a fresh batch state around every test, in every tree.

    `aggregator.handler.data_changed` collects one "this batch wrote" mark per scope until `lambda_handler`
    flushes it, and `_known_workspace_earliest` remembers each workspace's watermark (and
    `_known_source_counters_from` which scopes' per-source counters' start row is stored): a test that calls
    `record_handler` directly (the rebuild script's, the read APIs' workspace world) would otherwise leave marks
    that the next test's `lambda_handler` flushes as an extra data_version update. Replaced, never flushed, before
    and after each test (only when the module is loaded).
    """
    _reset_aggregator_state()
    yield
    _reset_aggregator_state()


def _reset_aggregator_state() -> None:
    module: Any = sys.modules.get('aggregator.handler')  # its attributes are the handler's, not ModuleType's
    if module is not None:
        module.data_changed = type(module.data_changed)(module.bump_data_version)
        module._known_workspace_earliest.clear()
        module._known_source_counters_from.clear()


def _clear_counted_sources() -> None:
    module = sys.modules.get('shared.source_erasure')
    if module is not None:
        module.counted_sources_cache.clear()


@pytest.fixture(autouse=True)
def _reset_counted_sources():
    """Forget shared.source_erasure's warm-container memo of counted sources.

    Each test builds a fresh moto table under the same name, so a memo from an
    earlier test would answer with that test's sources. Cleared only when the
    module is already loaded, like the model cooldowns above.
    """
    _clear_counted_sources()
    yield
    _clear_counted_sources()


def _clear_source_profiles() -> None:
    module = sys.modules.get('shared.source_profiles')
    if module is not None:
        module.clear_source_profiles_cache()


@pytest.fixture(autouse=True)
def _reset_env_tables():
    """Forget the ``Table``s a test added to shared.tables' warm-container cache (one per env var) when it ends.

    The first ``get_*_table()`` of a worker keeps the table its env var named then: a test that set
    ``WORKSPACES_TABLE=workspaces`` left that table for the next test on the same pytest-xdist worker, whose moto
    table has another name (the retention worker's export close, jobs/retention/exports.py, read a voc-workspaces
    that was not there: ResourceNotFoundException). The entries the test found are kept and put back, so a module that
    bound its table at import still sees the object the accessor answers (test_projects_mutation_1_1265.py
    ``TestModuleWiring``), as shared/test/conftest.py's ``reset_table_cache`` does. Only when the module is loaded.
    """
    module: Any = sys.modules.get('shared.tables')  # its attributes are the module's, not ModuleType's
    saved = dict(module._cache) if module is not None else None
    yield
    module = sys.modules.get('shared.tables')
    if module is not None:
        module._cache.clear()
        module._cache.update(saved or {})


@pytest.fixture(autouse=True)
def _reset_source_profiles():
    """Forget shared.source_profiles' warm-container cache of the source profiles.

    A test whose read fails caches the failure for 30 seconds, and a later test in the
    same worker then answered 503 from `cached_source_profile_strict` (the feedback-form
    submits in api/test/test_prototype_pins.py, under pytest-xdist). Cleared only when the
    module is already loaded, like the memos above.
    """
    _clear_source_profiles()
    yield
    _clear_source_profiles()



@pytest.fixture(autouse=True)
def the_deployment_is_not_frozen(monkeypatch):
    """The migration's freeze is not set: every write the freeze governs (shared/deployment_freeze.py, the API
    resolver's middleware and the row-routed public paths) reads "not frozen" without a voc-workspaces read, as
    before M3-2. A test of the freeze puts its own ``FreezeCache`` there (lambda/shared/test/test_deployment_freeze.py)."""
    from shared import deployment_freeze

    monkeypatch.setattr(deployment_freeze, 'FREEZE', deployment_freeze.FreezeCache(
        lambda: False, read_mark=lambda: None, read_guard=lambda: None))


@pytest.fixture(autouse=True)
def every_engineering_workspace_is_active(monkeypatch):
    """(8.00.00, W7d) The engineering writers' fence (engineering/workspace_fence.py) reads every workspace as
    active without a voc-workspaces read; a test of the fence puts its own ``STATUS`` there
    (lambda/engineering/test/test_workspace_fence.py)."""
    from engineering import workspace_fence

    monkeypatch.setattr(workspace_fence, 'STATUS', lambda _ws: True)


#: The random tail every `shared.ids.timestamped_id` gets under `fixed_id_suffix`.
FIXED_ID_SUFFIX = 'a1b2c3d4'


@pytest.fixture
def fixed_id_suffix():
    """Pin `shared.ids`' random suffix so a minted id is a literal to compare against.

    Ids are ``<prefix>_<stamp>_<8 hex>``; with the clock pinned too, a test can
    spell the exact id. Yields the suffix.
    """
    from unittest.mock import patch

    with patch('shared.ids.secrets.token_hex', return_value=FIXED_ID_SUFFIX):
        yield FIXED_ID_SUFFIX


def _clear_signer_cache() -> None:
    """Drop shared.cloudfront_signing's per-container key and signer caches.

    Both are `lru_cache`d for the life of the execution environment, so a test
    that configures signing would otherwise be served a signer an earlier test
    built (or keep a stale one after it changes the secret).
    """
    from shared import cloudfront_signing

    cloudfront_signing._load_private_key.cache_clear()
    cloudfront_signing._signer.cache_clear()


@pytest.fixture
def reset_signer_cache():
    """Clear the CloudFront signer caches on the way in and out of one test."""
    _clear_signer_cache()
    yield
    _clear_signer_cache()


@pytest.fixture(scope='session')
def cdn_signing_keypair():
    """A real 2048-bit RSA keypair, generated once per test session.

    Real rather than a canned fixture because the point is to exercise the
    actual RSA-SHA1 signing path; key generation is ~50ms once.
    """
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode('utf-8')
    public_pem = key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode('utf-8')
    return {'privateKeyPem': private_pem, 'publicKeyPem': public_pem}


@pytest.fixture
def cdn_signing_configured(cdn_signing_keypair):
    """Configure CloudFront URL signing for the duration of one test.

    Patches the SSM client the signer reads the key pair's SecureString with
    (8.00.00; a decrypted GetParameter of exactly ``CDN_SIGNING_PARAMETER``),
    and clears the signer's caches on the way in and out — leaking a cached
    signer would let one test silently pass on another's configuration.
    """
    from shared import cloudfront_signing

    def fake_get_parameter(Name=None, WithDecryption=None, **_kwargs):
        assert (Name, WithDecryption) == (SIGNING_PARAMETER, True)
        return {'Parameter': {'Value': json.dumps(cdn_signing_keypair)}}

    _clear_signer_cache()

    env = {
        'CDN_SIGNING_PARAMETER': SIGNING_PARAMETER,
        'CDN_SIGNING_KEY_PAIR_ID': SIGNING_KEY_PAIR_ID,
    }
    with patch.dict(os.environ, env), \
            patch.object(cloudfront_signing, 'get_ssm_client') as mock_client:
        mock_client.return_value.get_parameter.side_effect = fake_get_parameter
        yield cdn_signing_keypair

    _clear_signer_cache()


@pytest.fixture(scope='session')
def imports_cryptography():
    """Return a predicate: does importing `module_name` pull in `cryptography`?

    Shared by the guards in test_avatar.py and test_prototypes.py. Both modules
    keep their `shared.cloudfront_signing` import inside the one function that
    signs, so the avatar/prototype WRITER paths (used by jobs that never mint a
    URL) do not depend on `cryptography` at cold start.

    Runs in a SUBPROCESS deliberately: `cryptography` is already in sys.modules
    for most of this suite — the signing tests and the cdn_signing_keypair
    fixture both use it — so an in-process `'cryptography' in sys.modules` check
    would pass no matter what the import graph looks like.
    """
    import subprocess
    import sys

    # Anchored on this file, never on the caller's cwd: a hardcoded relative cwd
    # made an earlier version of this check fail with FileNotFoundError instead
    # of on the property under test, depending on where pytest was invoked from.
    lambda_dir = os.path.dirname(os.path.abspath(__file__))

    def _check(module_name: str) -> bool:
        code = f"import sys; import {module_name}; print('cryptography' in sys.modules)"
        # check=False on purpose: with check=True, a module that fails to import
        # at all surfaces as an opaque CalledProcessError instead of anything
        # readable, which is the same "fails for the wrong-looking reason" trap
        # the hardcoded cwd used to cause. Surface the child's stderr instead.
        result = subprocess.run(
            [sys.executable, '-c', code],
            capture_output=True, text=True, check=False, cwd=lambda_dir,
        )
        if result.returncode != 0:
            raise AssertionError(
                f'could not import {module_name} in a subprocess '
                f'(exit {result.returncode}):\n{result.stderr.strip()}'
            )
        return result.stdout.strip() == 'True'

    return _check
