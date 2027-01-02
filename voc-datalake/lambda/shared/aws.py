"""
Shared AWS client utilities for VoC Lambda functions.
Provides pre-configured clients with connection reuse.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import lru_cache
from typing import Any, Final

import boto3
from botocore.exceptions import ClientError

from shared import dynamodb_fast_items
from shared.concurrency import MAX_IN_FLIGHT_READS
from shared.dynamodb_errors import is_conditional_check_failure
from shared.exceptions import ServiceUnavailableError, TooManyRequestsError, ValidationError
from shared.logging import logger
from shared.update_expressions import NEW_ITEM_CONDITION

# Module-level clients for connection reuse across invocations
_dynamodb_resource = None
_s3_client = None
_sqs_client = None
_secrets_client = None
_ssm_client = None
_ssm_run_client = None
_bedrock_client = None
_lambda_client = None
_eventbridge_client = None
_cognito_idp_client = None
_dynamodb_client = None

# One pooled connection per read a request can have in flight on the shared DynamoDB client
# (shared/concurrency.py). Below that, botocore discards the surplus connections after each fan-out
# and logs "Connection pool is full", and the next fan-out pays for fresh TLS handshakes.
DYNAMODB_MAX_POOL_CONNECTIONS: Final = MAX_IN_FLIGHT_READS
#: The SSM client of a request-serving Lambda (get_ssm_client): 2 quick attempts with short timeouts, so a route of
#: two SSM calls (a credentials save reads then writes) answers within API Gateway's 29 s.
SSM_REQUEST_ATTEMPTS: Final = 2
SSM_REQUEST_CONNECT_TIMEOUT: Final = 2
SSM_REQUEST_READ_TIMEOUT: Final = 4


def get_dynamodb_resource():
    """Get shared DynamoDB resource with connection reuse.

    Its client decodes the item lists of Query / Scan / BatchGetItem answers in one
    fast pass instead of botocore's per-attribute parse (shared/dynamodb_fast_items.py;
    the values are exactly what boto3 returns, pinned by its tests). Its connection pool
    holds every read a request's fan-out can have in flight (DYNAMODB_MAX_POOL_CONNECTIONS).
    """
    global _dynamodb_resource
    if _dynamodb_resource is None:
        from botocore.config import Config
        _dynamodb_resource = boto3.resource(
            "dynamodb", config=Config(max_pool_connections=DYNAMODB_MAX_POOL_CONNECTIONS))
        dynamodb_fast_items.install(_dynamodb_resource.meta.client)
    return _dynamodb_resource


# "That key is not there", which S3 spells differently per operation: `head_object` has no
# response body to model `NoSuchKey` from, so it raises a bare ClientError with code '404'; only
# `get_object` raises `NoSuchKey`.
S3_MISSING_KEY_CODES: Final = frozenset({'404', 'NoSuchKey', 'NotFound'})
# S3 answers a failed `IfNoneMatch='*'` with one of these: 412 when the object
# exists, 409 when a concurrent conditional write to the same key is in flight.
S3_CONDITIONAL_WRITE_CONFLICTS: Final = frozenset({'PreconditionFailed', 'ConditionalRequestConflict'})
# A missing key as a role with no `s3:ListBucket` is told it: a denial, spelled per operation as above
# (`head_object` a bare '403'; `is_unlisted_missing_s3_object`).
_S3_UNLISTED_MISSING_CODES: Final = S3_MISSING_KEY_CODES | frozenset({'403', 'AccessDenied', 'Forbidden'})


def put_new(table: Any, item: Mapping[str, Any], condition: str = NEW_ITEM_CONDITION) -> bool:
    """A create-only put; False when the row is there already (written meanwhile: nothing overwritten)."""
    try:
        table.put_item(Item=dict(item), ConditionExpression=condition)
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


def failure_code(error: Exception) -> str:
    """A failure's name in a job's counts: an AWS ``ClientError``'s code (``ClientError`` when it names none), else the
    exception's class name."""
    if isinstance(error, ClientError):
        return str(error.response.get('Error', {}).get('Code') or 'ClientError')
    return type(error).__name__


def _s3_error_code(error: Exception) -> str:
    response = getattr(error, 'response', None)
    return str(response.get('Error', {}).get('Code', '')) if isinstance(response, dict) else ''


def is_missing_s3_object(error: Exception) -> bool:
    """True when an S3 ClientError says the object is not there (any operation's spelling)."""
    return _s3_error_code(error) in S3_MISSING_KEY_CODES


def get_object_or_none(s3: Any, bucket: str, key: str) -> dict[str, Any] | None:
    """``s3.get_object`` of ``key``, or None when the object is not there (``is_missing_s3_object``); any other
    refusal raises as boto3 raised it."""
    try:
        return s3.get_object(Bucket=bucket, Key=key)
    except ClientError as error:
        if is_missing_s3_object(error):
            return None
        raise


def is_unlisted_missing_s3_object(error: Exception) -> bool:
    """``is_missing_s3_object`` for a role that holds no ``s3:ListBucket`` (the document generator's, 8.00.00): S3
    answers such a caller 403, never 404, for a key it may read that is not stored, and an ``s3:prefix`` condition
    would not give the 404 back (a GetObject carries no prefix). Only for keys the role is granted, so a denial of
    one of them means the object is not there."""
    return _s3_error_code(error) in _S3_UNLISTED_MISSING_CODES


def unqualified_function_arn(function_arn: str) -> str:
    """A Lambda function's ARN without its alias or version (``arn:aws:lambda:<region>:<account>:function:<name>``):
    a schedule's target, which must never pin an alias or version the invocation's own ARN carried."""
    return ':'.join(function_arn.split(':')[:7])


#: Two codes of a cancelled transaction's entries (a ``TransactionCanceledException``'s ``CancellationReasons``, read by
#: ``cancellation_codes``): an entry whose condition did not hold, and one another transaction was writing at the same
#: time (worth another try). Their one home: outside the tests (whose fake AWS answers spell the wire's codes), every
#: module of ``lambda/``, ``plugins/`` and ``scripts/`` that reads a cancellation's codes reads them from here
#: (``shared/test/test_cancellation_code_readers.py`` holds it). The error codes (``ConditionalCheckFailedException``,
#: ``TransactionConflictException``) are other strings.
CONDITION_FAILED: Final = 'ConditionalCheckFailed'
TRANSACTION_CONFLICT: Final = 'TransactionConflict'


def cancellation_codes(error: Exception) -> list[str | None]:
    """The per-entry codes of a cancelled transaction, in its entries' order (7.104.00: the one reader, in place of
    four copies that rendered an entry with no code as None, ``'None'`` or ``''``): each entry's ``Code``
    (``CONDITION_FAILED``, ``TRANSACTION_CONFLICT``, ``ThrottlingError``, ...), None for an entry that was fine
    (DynamoDB's ``'None'``) and for one with no code, an empty one or one that is not text. [] for an error with no
    list of reasons: only a ``TransactionCanceledException`` carries one, so a caller need not check its error code
    first. DynamoDB names a code on every entry, so a fine entry and one with no code differ only in a test's double;
    the one reader that tells them apart on purpose keeps its own (the aggregator's ``_cancellation_reasons``, whose
    unreadable entry vetoes a retry)."""
    response = getattr(error, 'response', None)
    reasons = response.get('CancellationReasons') if isinstance(response, Mapping) else None
    if not isinstance(reasons, list):
        return []
    codes: list[str | None] = []
    for reason in reasons:
        code = reason.get('Code') if isinstance(reason, Mapping) else None
        codes.append(code if isinstance(code, str) and code not in ('', 'None') else None)
    return codes


def cancelled_by_condition(error: Exception, index: int | None = None) -> bool:
    """A cancelled transaction one of whose entries failed its condition (``CONDITION_FAILED``), or with ``index`` the
    entry at that index (a condition elsewhere in the same transaction is not that one's). False for an error with no
    reasons, or too few: an unreadable cancellation is not taken for a condition (``cancellation_codes``). A
    ``TransactionCanceledException`` is not only a failed condition: contention (``TRANSACTION_CONFLICT``), throttling
    and the rest cancel with it too, and botocore does not retry it, so a caller that answers a condition with a 4xx
    asks this first and answers anything else as the transient failure it may be."""
    codes = cancellation_codes(error)
    if index is None:
        return CONDITION_FAILED in codes
    return 0 <= index < len(codes) and codes[index] == CONDITION_FAILED


def update_unless_condition_fails(table: Any, *key: Any, **update_item: Any) -> bool:
    """``table.update_item(*key, **update_item)`` (``key``: a workspace view's positional key, ``WorkspaceTable``);
    False when its condition refused the write.

    For a guarded update whose refusal is an expected outcome (a lock already released, a
    newer run already stamped); every other ClientError / BotoCoreError propagates.
    """
    try:
        table.update_item(*key, **update_item)
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


#: How long a rate limit's counter row is kept in voc-aggregates: 2 days, past the end of the longest window any limit
#: counts (a UTC day). The one rule of every ``count_once`` counter (7.104.00: the voice sessions', the product extract's
#: and the product sources' reads).
COUNTER_TTL: Final = timedelta(days=2)

#: How many a rolling-window ``Counter`` allows in its ``window``: always one (its row holds the last one's time, not a
#: count), whatever its ``limit``. A refusal that names the number prints this, never the caller's ``limit``.
ONE_PER_WINDOW: Final = 1


@dataclass(frozen=True)
class Counter:
    """One rate limit's counter: its row's key, the most it counts (``limit``) and its refusal (429 ``code`` with
    ``message``). With a ``window``, a rolling one (7.135.00): it allows ``ONE_PER_WINDOW`` in any ``window`` and
    ignores ``limit``, its row holding the last one's time in milliseconds (``last_ms``) instead of a count."""

    key: Mapping[str, str]
    limit: int
    code: str
    message: str
    window: timedelta | None = None


#: ``count_once``'s answer when another request was counting on the same rows at that moment (``TRANSACTION_CONFLICT``).
COUNTING_BUSY_MESSAGE: Final = 'Another request is being counted against the same limit. Try again.'


def _counter_update(counter: Counter, now: datetime, ttl: int) -> dict[str, Any]:
    """``counter``'s conditional update: ``count`` + 1 below its limit, or (a rolling window) ``last_ms`` set to
    ``now`` unless the last one is less than ``window`` before it."""
    if counter.window is None:
        return {'Key': dict(counter.key), 'UpdateExpression': 'ADD #count :one SET #ttl = :ttl',
                'ConditionExpression': 'attribute_not_exists(#count) OR #count < :limit',
                'ExpressionAttributeNames': {'#count': 'count', '#ttl': 'ttl'},
                'ExpressionAttributeValues': {':one': 1, ':limit': counter.limit, ':ttl': ttl}}
    now_ms = int(now.timestamp() * 1000)
    return {'Key': dict(counter.key), 'UpdateExpression': 'SET #last = :now, #ttl = :ttl',
            'ConditionExpression': 'attribute_not_exists(#last) OR #last <= :cutoff',
            'ExpressionAttributeNames': {'#last': 'last_ms', '#ttl': 'ttl'},
            'ExpressionAttributeValues': {':now': now_ms, ':ttl': ttl,
                                          ':cutoff': now_ms - int(counter.window.total_seconds() * 1000)}}


def count_once(table: Any, counters: Counter | Sequence[Counter], now: datetime) -> None:
    """One more on every counter of ``counters``, all or none: each row's ``count`` + 1 unless it is already at its
    ``limit`` (a rolling window's: its last time set to ``now`` unless one is less than ``window`` before it), its ``ttl``
    ``COUNTER_TTL`` after ``now``. A counter at its limit refuses them all: 429 with that
    counter's code and message (the first such counter's, in their order). One counter is one conditional UpdateItem;
    several are one TransactWriteItems (on the resource's client, which takes native values), whose refused entry is
    read through ``cancelled_by_condition``. Contention (another request counting on the same rows at once,
    ``TRANSACTION_CONFLICT``) is a 503 ``busy`` (nothing counted, worth another try), as shared/product_proposals.py
    answers it; every other cancellation propagates as it came."""
    listed = (counters,) if isinstance(counters, Counter) else tuple(counters)
    ttl = int((now + COUNTER_TTL).timestamp())
    updates = [_counter_update(counter, now, ttl) for counter in listed]
    if len(updates) == 1:
        if not update_unless_condition_fails(table, **updates[0]):
            raise TooManyRequestsError(listed[0].message, code=listed[0].code)
        return
    try:
        table.meta.client.transact_write_items(
            TransactItems=[{'Update': {'TableName': table.name, **update}} for update in updates])
    except ClientError as error:
        refused = next((counter for index, counter in enumerate(listed) if cancelled_by_condition(error, index)),
                       None)
        if refused is not None:
            raise TooManyRequestsError(refused.message, code=refused.code) from error
        if TRANSACTION_CONFLICT in cancellation_codes(error):
            raise ServiceUnavailableError(COUNTING_BUSY_MESSAGE, code='busy') from error
        raise


def consistent_item(table: Any, key: Mapping[str, Any], projection: tuple[str, ...] = ()) -> dict | None:
    """The item at ``key`` read strongly, or None when absent (boto errors propagate). ``projection``: only those
    attributes (each through an ``ExpressionAttributeNames`` alias, so a reserved word such as ``status`` reads), as a
    role whose GetItem IAM limits to them (``dynamodb:Attributes``) must ask."""
    projected: dict[str, Any] = {}
    if projection:
        names = {f'#a{index}': attribute for index, attribute in enumerate(projection)}
        projected = {'ProjectionExpression': ', '.join(names), 'ExpressionAttributeNames': names}
    item = table.get_item(Key=dict(key), ConsistentRead=True, **projected).get('Item')
    return item if isinstance(item, dict) else None


def get_s3_client():
    """Get shared S3 client with connection reuse.

    Configured with Signature Version 4 for KMS-encrypted bucket compatibility.
    """
    global _s3_client
    if _s3_client is None:
        from botocore.config import Config
        _s3_client = boto3.client(
            "s3",
            config=Config(signature_version="s3v4")
        )
    return _s3_client


def get_sqs_client():
    """Get shared SQS client with connection reuse."""
    global _sqs_client
    if _sqs_client is None:
        _sqs_client = boto3.client("sqs")
    return _sqs_client


def get_secrets_client():
    """Get shared Secrets Manager client with connection reuse."""
    global _secrets_client
    if _secrets_client is None:
        _secrets_client = boto3.client("secretsmanager")
    return _secrets_client


def get_ssm_client():
    """Get the shared SSM client of a request-serving Lambda (the integrations and scrapers APIs, the webhooks):
    a workspace's credentials parameters.

    2 attempts (standard mode) with 2 s connect and 4 s read timeouts: a route that makes two SSM calls in a row (a
    credentials save reads, then writes) still answers within API Gateway's 29 s at worst. GetParameter's default
    throughput is about 40 calls a second per account and region, shared by every deployment there
    (docs/multi-workspace.md, Credentials).
    """
    global _ssm_client
    if _ssm_client is None:
        from botocore.config import Config
        _ssm_client = boto3.client("ssm", config=Config(
            retries={'mode': 'standard', 'max_attempts': SSM_REQUEST_ATTEMPTS},
            connect_timeout=SSM_REQUEST_CONNECT_TIMEOUT, read_timeout=SSM_REQUEST_READ_TIMEOUT))
    return _ssm_client


def get_ssm_run_client():
    """Get the shared SSM client of an ingestor run: adaptive retries, up to 10 attempts, so a burst of runs backs
    off on a ThrottlingException instead of failing (a run has minutes, not API Gateway's 29 s)."""
    global _ssm_run_client
    if _ssm_run_client is None:
        from botocore.config import Config
        _ssm_run_client = boto3.client("ssm", config=Config(retries={'mode': 'adaptive', 'max_attempts': 10}))
    return _ssm_run_client


# ── Bedrock generation budget ────────────────────────────────────────────────
# THE INVARIANT: these two numbers MULTIPLY, and the product must stay under the
# timeout of the Lambda making the call. At 300 x 3 it was 900 s — exactly the
# 15-minute job ceiling — so a generation needing over five minutes had no path to
# success and paid for three abandoned ones on the way. Pinned across both
# languages in lib/stacks/api-stack.test.ts and lambda/shared/test/test_aws.py,
# because no single file can see both halves.
#
# Why the retry budget is 1, since a longer timeout alone would not do it:
#   * `converse` is NON-STREAMING, so the socket is idle until the generation
#     finishes. A read timeout measures "big", not "broken", and retrying a request
#     that just consumed the whole timeout cannot succeed with less time left.
#   * botocore retries BELOW shared/converse.py's own loop, so its attempts are
#     invisible in the application log. `bedrock_call_with_retry` there is the one
#     policy that can tell a throttle (retry, nearly free) from a read timeout (do
#     not); botocore's single attempt budget covers both and cannot.
#   * One attempt keeps ONE cached client safe for callers of every length: the
#     budget equals the read timeout for everyone, so nobody is handed a multiple
#     of it. Shorter callers reach their own ceiling first, as they already did.
#
# `mode: 'standard'` is explicit because there max_attempts counts TOTAL attempts;
# legacy mode's reading of the same key is ambiguous. Same shape as
# shared/mcp_delegate.py. The 60 s left under the 900 s ceiling is for the handler
# to record the failure (shared/jobs.py writing the job `failed`) instead of being
# killed mid-flight.
BEDROCK_READ_TIMEOUT_SECONDS: Final = 840
BEDROCK_MAX_ATTEMPTS: Final = 1
BEDROCK_CONNECT_TIMEOUT_SECONDS: Final = 10


def get_bedrock_client():
    """Get shared Bedrock Runtime client with connection reuse.

    ONE cached client serves every Bedrock surface — documents, prototypes,
    personas, research, chat, category generation, scrapers — so its read/retry
    budget is sized for the longest-running of them. See
    BEDROCK_READ_TIMEOUT_SECONDS above for why the retry budget is 1.
    """
    global _bedrock_client
    if _bedrock_client is None:
        from botocore.config import Config
        config = Config(
            read_timeout=BEDROCK_READ_TIMEOUT_SECONDS,
            connect_timeout=BEDROCK_CONNECT_TIMEOUT_SECONDS,
            retries={'max_attempts': BEDROCK_MAX_ATTEMPTS, 'mode': 'standard'},
        )
        # Local import: shared.model_config imports this module. The hook maps
        # canonical `global.` ids to the deployment's inference scope (`eu.`) on
        # every call, covering raw converse/invoke_model callers (docs/eu-deployment.md).
        from shared.model_config import scope_bedrock_client
        _bedrock_client = scope_bedrock_client(boto3.client("bedrock-runtime", config=config))
    return _bedrock_client


def get_lambda_client():
    """Get shared Lambda client with connection reuse."""
    global _lambda_client
    if _lambda_client is None:
        _lambda_client = boto3.client("lambda")
    return _lambda_client


def get_dynamodb_client():
    """Get shared low-level DynamoDB client with connection reuse: items in DynamoDB's own format (``{'S': ...}``).

    Not ``get_dynamodb_resource().meta.client``, which turns plain Python values into that format and back (and would
    wrap an ``{'S': ...}`` again): for code that writes typed items itself (lambda/engineering/board/store.py).
    """
    global _dynamodb_client
    if _dynamodb_client is None:
        _dynamodb_client = boto3.client("dynamodb")
    return _dynamodb_client


def get_eventbridge_client():
    """Get shared EventBridge client with connection reuse."""
    global _eventbridge_client
    if _eventbridge_client is None:
        _eventbridge_client = boto3.client("events")
    return _eventbridge_client


@lru_cache(maxsize=4)
def get_agentcore_client(region: str):
    """Get a shared Amazon Bedrock AgentCore data-plane client for ``region`` with connection reuse (built on first
    use: a voice session's stop, shared/voice_sessions.py, in the relay runtime's Region)."""
    return boto3.client('bedrock-agentcore', region_name=region)


def get_cognito_idp_client():
    """Get shared Cognito user-pool client with connection reuse (built on first use: importing a
    module that reads the directory needs no Cognito config)."""
    global _cognito_idp_client
    if _cognito_idp_client is None:
        _cognito_idp_client = boto3.client("cognito-idp")
    return _cognito_idp_client


def invoke_lambda_async(function_name: str, payload: dict) -> dict:
    """
    Invoke a Lambda function asynchronously (fire-and-forget).

    Args:
        function_name: Lambda function name or ARN
        payload: Event payload dict

    Returns:
        Lambda invoke response (status only, no payload for async)
    """
    client = get_lambda_client()
    return client.invoke(
        FunctionName=function_name,
        InvocationType='Event',
        Payload=json.dumps(payload)
    )


def invoke_json(client: Any, function_name: str, payload: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """A synchronous invoke of ``function_name`` through ``client`` (a Lambda client) with ``payload`` as JSON: the
    answer's JSON object, or None when the function failed (``FunctionError``) or answered something else. A failed
    call or an answer that is no JSON raises as boto3 and ``json`` raise it."""
    response = client.invoke(FunctionName=function_name, InvocationType='RequestResponse',
                             Payload=json.dumps(payload).encode('utf-8'))
    body = json.loads(response['Payload'].read() or b'{}')
    return None if response.get('FunctionError') or not isinstance(body, Mapping) else body


def is_action_event(event: dict, action: str) -> bool:
    """Is ``event`` an async ``{'action': action, ...}`` self-invoke (never an API Gateway request)?"""
    return event.get('action') == action and 'httpMethod' not in event



@lru_cache(maxsize=10)
def get_secret(secret_arn: str) -> dict:
    """
    Get and cache secret value from Secrets Manager.

    Args:
        secret_arn: ARN or name of the secret

    Returns:
        Parsed secret as dict

    Note:
        Results are cached for the Lambda execution context.
        Cache is cleared on cold start.
    """
    try:
        client = get_secrets_client()
        response = client.get_secret_value(SecretId=secret_arn)
        return json.loads(response["SecretString"])
    except Exception as e:
        logger.error(f"Failed to load secret {secret_arn}: {e}", exc_info=True)
        return {}


def clear_secret_cache():
    """Clear the secret cache. Useful for testing or forced refresh."""
    get_secret.cache_clear()


# Secrets Manager rejects a SecretString over 65,536 bytes.
SECRET_STRING_MAX_BYTES = 65536


def secret_object(response: Any) -> dict:
    """A ``get_secret_value`` answer's JSON object (``{}`` when it holds no string): the read half of a
    read-modify-write whose write half is ``put_secret_json`` with the same client.

    The read is never cached and its errors are not swallowed, so a writer always starts from the stored value. A
    secret whose JSON is not an object (a hand-edited one) raises ``ValueError``, as malformed JSON does, so no writer
    merges into it.
    """
    secrets = json.loads(response.get('SecretString', '{}'))
    if not isinstance(secrets, dict):
        raise ValueError('the credentials secret is not a JSON object')
    return secrets


def secret_version(response: Any) -> str | None:
    """A ``get_secret_value`` (or ``put_secret_value``) answer's version id, None when it names none."""
    version = response.get('VersionId') if isinstance(response, Mapping) else None
    return version if isinstance(version, str) and version else None


def put_secret_json(client, secret_arn: str, secrets: dict) -> str | None:
    """Serialize *secrets* and write it via *client*, refusing an over-limit payload; the new version's id (None when
    the answer names none).

    Every writer of the shared API-credentials secret does read-modify-write on
    ONE JSON blob, so the bound that actually matters is the SERIALIZED TOTAL,
    not any single value. Capping values individually gets it wrong in both
    directions: N values under the per-value cap still add up past the service
    limit, and a legitimately large single value (the webscraper ``configs``
    array grows with every scraper a user adds) is refused though it fits.

    Checking here rather than at each call site is deliberate — this is the one
    choke point all five writers pass through, so the guard cannot be missed by
    a new one, and the caller that grows the blob is not always the caller that
    would have hit the limit.

    *client* is passed in rather than resolved through get_secrets_client(). Each
    handler already holds a module-level client, and that attribute is the seam
    every existing test patches; resolving a second one here would write for real
    under a test that believes it mocked the write.

    Raises:
        ValidationError: If the serialized secret exceeds the service limit.
            A 400 naming the size beats the opaque 500 that ``put_secret_value``
            raising ``InvalidParameterException`` produces, and it is raised
            BEFORE the write so the stored secret is left untouched.
    """
    payload = json.dumps(secrets)
    size = len(payload.encode())
    if size > SECRET_STRING_MAX_BYTES:
        raise ValidationError(
            f'Configuration is too large to store: {size} bytes exceeds the '
            f'{SECRET_STRING_MAX_BYTES}-byte limit. Remove some entries and retry.'
        )

    response = client.put_secret_value(SecretId=secret_arn, SecretString=payload)
    return secret_version(response)


# Default Bedrock model — Claude Sonnet 5.5 global cross-region inference profile.
# This is the ultimate fallback for text inference. The per-surface AI-model
# picker (shared/model_config.py) resolves a model per surface and only falls
# back to this constant when nothing is configured and the surface has no more
# specific default. Bumped Sonnet 4.5 → Sonnet 5 → Sonnet 5.5 (the "default" surface).
BEDROCK_MODEL_ID = "global.anthropic.claude-sonnet-5-5"
