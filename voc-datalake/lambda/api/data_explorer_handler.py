"""
Data Explorer API Lambda - admin browser for S3 raw data and DynamoDB feedback.

Provides endpoints for:
- Browsing and previewing S3 raw data files
- Creating S3 files (objects under `raw/` are write-once: never overwritten)
- Editing DynamoDB feedback records

NOTHING HERE DELETES. A VoC data lake reads and interprets customer data but never
removes it, so there is no DELETE route for S3 objects or feedback records, a PUT
refuses to overwrite an existing raw object (409), and a feedback edit never
writes back to the raw object it came from.

ADMIN ONLY, every route: raw S3 objects cannot be filtered by the per-user category
scope the rest of the API enforces, so the explorer is not a route a restricted
user may reach at all. Each route's first statement is the two-path gate
(`_request.require_request_admin()`, shared/workspace_request.py `ResolvedRoutes`).

ON EITHER PATH (docs/multi-workspace.md, "Request flow"): `_request.middleware` resolves `X-Workspace-Id` before
every route (400 for an empty header, the one 404 for a workspace the caller is not in; a write resolves the role from
the table).

* Without the header the deployment's `admins` browse and edit the deployment's data, as before, except that nothing
  reaches a workspace: a prefix or key must be plain names (as in a workspace, below: `INVALID_PATH`; a listing's
  prefix has its outer slashes trimmed first, as before), then one whose first segment is `ws` (the workspaces'
  folder) is the one fixed 400 (`WORKSPACES_FOLDER`, structural: it confirms no workspace), and the root listing
  hides the `ws/` folder.
* With it, the workspace's admins only (a member admin or an entered platform admin; an editor or a viewer 403, the
  deployment's `admins` group grants nothing there) act in that workspace. Its objects are the bucket's
  `ws/{ws}/…` (shared/ws_repo.py `s3_prefix`), and every prefix and key on the wire, a request's and an answer's, is
  relative to that root (`raw/…`, `exports/…`), so the web app is the same on both paths; a relative path must be
  plain names (no leading `/`, no empty, `.` or `..` segment, no control character: `INVALID_PATH`). A PUT writes
  under `raw/` only (`WORKSPACE_READ_ONLY` elsewhere), write-once with its connector, as the deployment's raw tier;
  the raw-copy check (on both paths the key's source and the content's `source_platform`, the stricter refusing),
  the reprocess message's PII policy and a feedback edit's fields use the workspace's source profiles; the reprocess message names the workspace (`workspace_payload`, set last) and its raw root; a feedback
  edit finds, validates (the workspace's categories), writes, keeps (`ws/{ws}/silver/`) and bumps (its data version)
  in that workspace only.

The root is built from the request's RESOLVED workspace only (`_request.scope()`), never from a header, body or key
the caller sent. The Lambda's S3 grant stays bucket-wide: the deployment's path needs the root keys, and IAM's `*`
matches `/`, so no resource pattern could keep a workspace's request from the deployment's keys or another
workspace's; the isolation is this module's (decision 1's soft isolation, as the S3 import API's).

Dedicated Lambda to avoid 20KB IAM policy limit.
"""

import json
import os
import re
import sys
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Final

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from boto3.dynamodb.conditions import Attr, ConditionBase
from botocore.exceptions import BotoCoreError, ClientError

if TYPE_CHECKING:
    from mypy_boto3_s3.type_defs import PutObjectRequestTypeDef

from shared import write_audit
from shared.api import api_handler, create_api_resolver
from shared.aws import (
    S3_CONDITIONAL_WRITE_CONFLICTS,
    get_dynamodb_resource,
    get_s3_client,
    get_sqs_client,
    is_missing_s3_object,
)
from shared.data_version import bump_data_version
from shared.delete_audit import actor_from_event
from shared.exceptions import (
    ApiError,
    ConfigurationError,
    ConflictError,
    NotFoundError,
    ServiceError,
    ValidationError,
)
from shared.feedback_category import (
    LOST_UPDATE_MESSAGE,
    CategoryChange,
    ManualEdit,
    apply_conditional_update,
    assignment_clauses,
    categories_config,
    category_change,
    category_label,
    item_exists,
    keep_before_edit,
    manual_edit_fields,
    override_record,
    update_expression,
    validate_target,
)
from shared.feedback_field_edits import EDITABLE_FIELDS, FieldEdits, field_edits
from shared.feedback_partitions import FEEDBACK_ID_INDEX_PARTITION, feedback_id_partition, item_key
from shared.feedback_rekey import mirror_quietly
from shared.indexes import FEEDBACK_BY_ID_INDEX
from shared.ingest_tables import ScopedUpdates
from shared.logging import logger, tracer
from shared.pii_check import RECHECK_DELAY_SECONDS, Recheck, item_source, recheck_message
from shared.project_gate import caller_from_event
from shared.quarantine import QUARANTINE_PREFIX
from shared.queued_stamp import stamped
from shared.raw_object_summary import add_summaries
from shared.raw_versions import app_connector, raw_root
from shared.request_body import json_object_body
from shared.retention import RAW_PREFIX
from shared.scoped_keys import link_seconds
from shared.scoped_query import query_partition
from shared.silver_provenance import REASON_DATA_EXPLORER_EDIT, SILVER_PREFIX
from shared.source_policy import apply_source_policy, raw_archive_allowed
from shared.source_profiles import cached_source_profile_strict
from shared.tables import get_aggregates_table
from shared.timestamps import now_iso
from shared.workspace_request import ResolvedRoutes
from shared.workspace_routing import workspace_payload
from shared.ws_repo import WorkspaceScope, has_plain_segments, s3_prefix

s3_client = get_s3_client()
dynamodb = get_dynamodb_resource()
sqs_client = get_sqs_client()

RAW_DATA_BUCKET = os.environ.get("RAW_DATA_BUCKET", "")
FEEDBACK_TABLE = os.environ.get("FEEDBACK_TABLE", "")
PROCESSING_QUEUE_URL = os.environ.get("PROCESSING_QUEUE_URL", "")
# Every accepted write gets its write audit row (installed after the resolver, below), in the request's workspace or the
# deployment's voc-aggregates (D4, G139, shared/write_audit.py), beside a feedback edit's updated_by stamp and Silver
# version.
audit_writes = write_audit.middleware(tables={'/': 'AGGREGATES_TABLE'})

# Available buckets for browsing
AVAILABLE_BUCKETS = {
    'raw-data': {'name': RAW_DATA_BUCKET, 'label': 'VoC Raw Data', 'description': 'Raw feedback data from all sources'},
}

# Ingested raw data lives under this prefix and is immutable once written.

# The engineering agents' objects in the raw bucket (lib/stacks/core-buckets.ts ENGINEERING_CACHE_PREFIX): read-only here.
ENGINEERING_PREFIX: Final = 'engineering/'

# Client-facing text for an unexpected failure (#263, after PR #403). Never
# `str(e)`: `shared/api.py` returns a ServiceError's message verbatim, and boto
# text carries the bucket/table names, key structure and request ids. Each site
# logs the fault with `logger.exception` instead, and re-raises `ApiError` ahead
# of its catch-all so a typed 4xx raised inside keeps its own status.
FAILED_LIST = 'Failed to list S3 objects'
FAILED_PREVIEW = 'Failed to preview file'
FAILED_SAVE = 'Failed to save file'
#: (8.00.00, G121) An edit whose owed name and address check could not be queued is not made.
PII_CHECK_UNQUEUED = ('The name and address check of this edit could not be queued, so nothing was changed. '
                      'Please retry.')
# The connector a raw object created here records (shared/raw_versions.py), at the app release.
DATA_EXPLORER_CONNECTOR = 'data_explorer'


# The workspaces' folder of the raw bucket (`ws/{ws}/…`, shared/ws_repo.py `s3_prefix`): never reached deployment-wide.
WORKSPACE_FOLDER: Final = 'ws'
#: The one answer deployment-wide to a prefix or key in the workspaces' folder: fixed, it repeats nothing it was sent.
WORKSPACES_FOLDER: Final = "The ws/ folder holds the workspaces' own data: open the workspace to browse its files"
#: The one answer in a workspace to a prefix or key that is not plain names (it repeats nothing it was sent).
INVALID_PATH: Final = 'The path must be folder and file names separated by single slashes'
#: In a workspace a PUT creates raw objects only: everything else of the workspace is written by its own pipeline.
WORKSPACE_READ_ONLY: Final = 'In a workspace, Data Explorer creates files under raw/ only; the other folders are read-only'
_CONTROL_CHARS: Final = re.compile(r'[\x00-\x1f\x7f]')

app = create_api_resolver()

# The request's workspace (shared/workspace_request.py ResolvedRoutes, the S3 import's own), resolved before every
# route; each route then gates on the admin role on its path (see the module docstring).
_request = ResolvedRoutes(app)
app.use(middlewares=[_request.middleware])
app.use(middlewares=[audit_writes])


def _root(scope: WorkspaceScope | None) -> str:
    """Where the request's objects start: the bucket's root deployment-wide, `ws/{ws}/` in *scope* (the request's
    resolved workspace, never anything the caller sent)."""
    return '' if scope is None else s3_prefix(scope)


def _check_path(path: object, scope: WorkspaceScope | None) -> str:
    """*path* as the text it is, else 400 for a prefix or key the request may not name: on both paths one that is not
    plain names (`INVALID_PATH`: text, no control character, no empty, `.` or `..` segment), relative to the request's
    root; deployment-wide then one in the workspaces' folder (`WORKSPACES_FOLDER`). *path* is whatever the request held
    (a JSON body's `key` can be a number, a list or an object). S3 keys are literal, so `raw/../ws/…` would name no
    workspace's object today: the guard does not rest on that. (A listing's prefix arrives with its outer slashes
    trimmed, as before.)"""
    if not isinstance(path, str) or not path or _CONTROL_CHARS.search(path) or not has_plain_segments(path):
        raise ValidationError(INVALID_PATH)
    if scope is None and path.split('/', 1)[0] == WORKSPACE_FOLDER:
        raise ValidationError(WORKSPACES_FOLDER)
    return path


def _relative(bucket_key: str, root: str) -> str:
    """A bucket key as the wire names it: without the request's root."""
    return bucket_key[len(root):]


def _reject_read_only_prefix(key: str) -> None:
    if key.startswith('prototypes/'):
        raise ValidationError('Generated prototypes are read-only in Data Explorer')
    # Kept versions of processed feedback (shared/silver_provenance.py) are the platform's own history: a file
    # written here by hand would read as a change that never happened (and the bucket policy refuses the put).
    if key.startswith(SILVER_PREFIX):
        raise ValidationError('Feedback history (silver/) is read-only in Data Explorer')
    # The engineering agents' checkout cache (engineering/cache/, connectors/cache.py): only its writer writes it, and a
    # file planted there would stand for a repository's code at a commit (the bucket policy refuses the put too).
    if key.startswith(ENGINEERING_PREFIX):
        raise ValidationError('Engineering files (engineering/) are read-only in Data Explorer')
    # (8.00.00, G210) A message a plugin ingestor kept before it dropped it (shared/quarantine.py): a file written here
    # by hand would read as one the platform kept (and the bucket policy refuses a put without If-None-Match).
    if key.startswith(QUARANTINE_PREFIX):
        raise ValidationError('Quarantined messages (quarantine/) are read-only in Data Explorer')


def _is_raw_key(key: str) -> bool:
    return key.startswith(RAW_PREFIX)


def _keyed_bucket_request(request: Mapping[str, Any]) -> tuple[str, object]:
    """`(bucket name, object key)` from a request naming a `bucket` id and a `key`.

    The bucket must be one of `AVAILABLE_BUCKETS` and configured (else a 500: the
    deployment, not the caller, is missing it); the key must be present (else 400),
    and is returned as the request held it: `_check_path` makes it a path.
    """
    bucket_id = request.get('bucket', 'raw-data')
    key = request.get('key', '')
    bucket_name = AVAILABLE_BUCKETS.get(bucket_id, {}).get('name', '')
    if not bucket_name:
        raise ConfigurationError('Bucket not configured')
    if not key:
        raise ValidationError('File key is required')
    return bucket_name, key


# ============================================
# S3 Raw Data (read + create)
# ============================================

@app.get("/data-explorer/s3")
@tracer.capture_method
def list_s3_objects():
    """List objects in an S3 bucket with folder navigation (in a workspace, its own root's; see the module docstring)."""
    _request.require_request_admin()
    scope = _request.scope()
    params = app.current_event.query_string_parameters or {}
    bucket_id = params.get('bucket', 'raw-data')
    prefix = params.get('prefix', '').strip('/')
    if prefix:
        # (the empty prefix is the request's own root: the bucket's, or the workspace's)
        _check_path(prefix, scope)

    # Get bucket name from available buckets
    bucket_config = AVAILABLE_BUCKETS.get(bucket_id, {})
    bucket_name = bucket_config.get('name', '')

    if not bucket_name:
        return {'objects': [], 'bucket': None, 'bucketId': bucket_id, 'prefix': '', 'error': 'Bucket not configured'}

    if prefix:
        prefix = f"{prefix}/"
    root = _root(scope)

    try:
        response = s3_client.list_objects_v2(
            Bucket=bucket_name,
            Prefix=f'{root}{prefix}',
            Delimiter='/',
            MaxKeys=500
        )

        objects = []

        # Folders (deployment-wide, the root's `ws/` is the workspaces' folder: never listed)
        for common_prefix in response.get('CommonPrefixes', []):
            folder_path = common_prefix.get('Prefix', '')
            if scope is None and not prefix and folder_path == f'{WORKSPACE_FOLDER}/':
                continue
            folder_name = folder_path.rstrip('/').split('/')[-1]
            objects.append({
                'key': folder_name,
                'size': 0,
                'lastModified': '',
                'isFolder': True
            })

        # Files
        for obj in response.get('Contents', []):
            bucket_key = obj.get('Key', '')
            # (every key listed starts with the root it was listed under; the wire names it without that root)
            if bucket_key == f'{root}{prefix}' or not bucket_key.startswith(root):
                continue
            key = _relative(bucket_key, root)
            filename = key.split('/')[-1]
            if filename:
                last_modified = obj.get('LastModified')
                objects.append({
                    'key': filename,
                    'fullKey': key,
                    'size': obj.get('Size', 0),
                    'lastModified': last_modified.isoformat() if last_modified else '',
                    'isFolder': False
                })

        objects.sort(key=lambda x: (not x['isFolder'], x['key'].lower()))
        # Raw review files are named after the source's item id: say what each is about.
        add_summaries(s3_client, bucket_name, objects, root=root)

        return {
            'objects': objects,
            'bucket': bucket_name,
            'bucketId': bucket_id,
            'bucketLabel': bucket_config.get('label', bucket_name),
            'prefix': prefix.rstrip('/')
        }

    except ApiError:
        raise
    except Exception as e:
        logger.exception("Failed to list S3 objects")
        raise ServiceError(FAILED_LIST) from e


_IMAGE_EXTENSIONS = ('jpg', 'jpeg', 'png', 'gif', 'webp', 'svg', 'bmp', 'ico')
_MAX_PREVIEW_BYTES = 1024 * 1024
_TRUNCATION_MARKER = '\n\n... [truncated - file too large]'


def _extension(key: str) -> str:
    """The lower-cased text after the key's last dot, or '' when it has none."""
    return key.rsplit('.', maxsplit=1)[-1].lower() if '.' in key else ''


def _is_binary_object(key: str, content_type: str) -> bool:
    """Images and PDFs are previewed by URL, everything else inline as text."""
    ext = _extension(key)
    is_image = content_type.startswith('image/') or ext in _IMAGE_EXTENSIONS
    is_pdf = content_type == 'application/pdf' or ext == 'pdf'
    return is_image or is_pdf


def _read_text_preview(bucket_name: str, key: str, size: int) -> str:
    """The object's text, cut to the first MiB (with a visible marker) when larger."""
    if size > _MAX_PREVIEW_BYTES:
        response = s3_client.get_object(Bucket=bucket_name, Key=key, Range=f'bytes=0-{_MAX_PREVIEW_BYTES - 1}')
        return response['Body'].read().decode('utf-8', errors='replace') + _TRUNCATION_MARKER
    response = s3_client.get_object(Bucket=bucket_name, Key=key)
    return response['Body'].read().decode('utf-8', errors='replace')


def _decoded_preview_content(content: str) -> object:
    """Parsed JSON when the (untruncated part of the) text is JSON; the text itself otherwise."""
    body = content.split('\n... [truncated', maxsplit=1)[0] if '... [truncated' in content else content
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        return content


#: How long a binary preview's presigned GET lasts (a workspace's object: at most WORKSPACE_LINK_SECONDS).
PREVIEW_URL_SECONDS: Final = 3600


def _object_preview(bucket_name: str, key: str) -> dict:
    """The preview payload for one object: a presigned URL for binaries, content for text."""
    head_response = s3_client.head_object(Bucket=bucket_name, Key=key)
    size = head_response['ContentLength']
    content_type = head_response.get('ContentType', 'application/octet-stream')

    # For binary files, return a presigned URL
    if _is_binary_object(key, content_type):
        presigned_url = s3_client.generate_presigned_url(
            'get_object',
            Params={'Bucket': bucket_name, 'Key': key},
            ExpiresIn=link_seconds(key, PREVIEW_URL_SECONDS),
        )
        return {
            'content': presigned_url,
            'size': size,
            'contentType': content_type,
            'key': key,
            'isPresignedUrl': True
        }

    # For text files, read and return content
    content = _read_text_preview(bucket_name, key, size)
    return {'content': _decoded_preview_content(content), 'size': size, 'contentType': content_type, 'key': key}


@app.get("/data-explorer/s3/preview")
@tracer.capture_method
def preview_s3_file():
    """Preview a file from S3 bucket.

    For text/JSON files: returns the content directly.
    For binary files (images, PDFs): returns a presigned URL.
    In a workspace only an object under its root, named relative to it (see the module docstring).
    """
    _request.require_request_admin()
    scope = _request.scope()
    bucket_name, requested_key = _keyed_bucket_request(app.current_event.query_string_parameters or {})
    key = _check_path(requested_key, scope)

    try:
        preview = _object_preview(bucket_name, f'{_root(scope)}{key}')
    except s3_client.exceptions.NoSuchKey as e:
        # The get_object path. Kept beside the ClientError clause below rather
        # than folded into it, so the 404 does not rest on botocore's modelling.
        raise NotFoundError('File not found') from e
    except ClientError as e:
        # The head_object path — see shared.aws.S3_MISSING_KEY_CODES. Any other code falls
        # through to the generic 500.
        if is_missing_s3_object(e):
            raise NotFoundError('File not found') from e
        logger.exception("Failed to preview S3 file")
        raise ServiceError(FAILED_PREVIEW) from e
    except ApiError:
        raise
    except Exception as e:
        logger.exception("Failed to preview S3 file")
        raise ServiceError(FAILED_PREVIEW) from e
    # The wire's key, relative to the request's root (the presigned URL itself names the object's own key).
    return {**preview, 'key': key}


def _put_object(bucket_name: str, key: str, content: str, *, root: str = '') -> None:
    """Write one object at `root` + `key`; under `raw/` (of the root) only if no object exists there yet.

    The check is S3's own conditional write (`IfNoneMatch='*'`), not a HEAD
    followed by a PUT, so two concurrent saves cannot both "create" the object.
    """
    write_once = _is_raw_key(key)
    request: PutObjectRequestTypeDef = {
        'Bucket': bucket_name,
        'Key': f'{root}{key}',
        'Body': content.encode('utf-8'),
        'ContentType': 'application/json',
    }
    if write_once:
        request['IfNoneMatch'] = '*'
        # Who wrote this raw object (shared/raw_versions.py): every new raw object names its connector.
        request['Metadata'] = app_connector(DATA_EXPLORER_CONNECTOR).metadata()
    try:
        s3_client.put_object(**request)
    except ClientError as e:
        code = e.response.get('Error', {}).get('Code')
        if write_once and code in S3_CONDITIONAL_WRITE_CONFLICTS:
            raise ConflictError(
                'Raw data is immutable: an object already exists at this key under raw/'
            ) from e
        raise


def _raw_key_source(key: str) -> str | None:
    """The source a `raw/{source}/...` key archives for, or None outside that layout."""
    parts = key.split('/')
    return parts[1] if len(parts) > 2 and parts[0] == 'raw' and parts[1] else None


def _content_source(content: str) -> str | None:
    """The source a saved object's content names (`source_platform` of a JSON object, read as
    `_policy_queue_message` reads it), or None when it names none."""
    try:
        parsed = json.loads(content)
    except ValueError:
        return None
    value = parsed.get('source_platform') if isinstance(parsed, dict) else None
    return str(value) if value else None


def _refuse_policy_blocked_archive(key: str, content: str = '', scope: WorkspaceScope | None = None) -> None:
    """A redact / summary-only source keeps no raw copy, so no raw object may be created for it (*scope*'s profile:
    the workspace's in a workspace, the deployment's without one). A raw object's source is checked twice when they
    differ: the key's (`raw/{source}/…`) and its content's `source_platform` (the one its queued message's policy
    takes first), so the stricter of the two refuses."""
    if not _is_raw_key(key):
        return
    sources = [_raw_key_source(key), _content_source(content)]
    for source in dict.fromkeys(s for s in sources if s is not None):
        # Strict: an unreadable policy is a 503 (retry), never "allow" by default.
        if not raw_archive_allowed(cached_source_profile_strict(source, scope)):
            raise ValidationError(f'Source "{source}" keeps no raw copies (its PII policy is not "allow")')


def _policy_queue_message(parsed: dict, bucket_name: str, key: str,
                          scope: WorkspaceScope | None = None) -> dict | None:
    """The saved object (`key`, relative to *scope*'s root) as a processing-queue message, under its source's PII
    policy (*scope*'s profile); its `s3_raw_uri` the object's own key (in a workspace under its raw root,
    shared/raw_versions.py `raw_root`). It names no workspace: the caller adds the request's (`workspace_payload`)."""
    source = str(parsed.get('source_platform') or _raw_key_source(key) or '')
    profile = cached_source_profile_strict(source, scope)
    message = apply_source_policy(parsed, profile)
    if message is not None and raw_archive_allowed(profile):
        object_key = key if scope is None else f'{raw_root(scope)}{key.removeprefix(RAW_PREFIX)}'
        message['s3_raw_uri'] = f"s3://{bucket_name}/{object_key}"
    return message


def _refuse_unwritable_key(requested_key: object, scope: WorkspaceScope | None) -> str:
    """The key a PUT may create, else 400: deployment-wide the workspaces' folder and the read-only prefixes; in a
    workspace anything but plain names under `raw/` (`WORKSPACE_READ_ONLY`: its other folders are its pipeline's)."""
    key = _check_path(requested_key, scope)
    if scope is None:
        _reject_read_only_prefix(key)
    elif not _is_raw_key(key):
        raise ValidationError(WORKSPACE_READ_ONLY)
    return key


@app.put("/data-explorer/s3")
@tracer.capture_method
def save_s3_file():
    """Create a file in S3 (update only outside `raw/`, whose objects are write-once; in a workspace a raw object of
    its own only, see the module docstring)."""
    _request.require_request_admin()
    context = _request.context()
    scope = _request.scope()
    body = json_object_body(app)
    bucket_id = body.get('bucket', 'raw-data')
    content = body.get('content', '')
    sync_to_dynamo = body.get('sync_to_dynamo', False)
    bucket_name, requested_key = _keyed_bucket_request(body)
    key = _refuse_unwritable_key(requested_key, scope)

    # Ensure content is a string
    if isinstance(content, dict):
        content = json.dumps(content, indent=2)
    if not isinstance(content, str):
        raise ValidationError('content must be a string or a JSON object')
    _refuse_policy_blocked_archive(key, content, scope)
    try:
        _put_object(bucket_name, key, content, root=_root(scope))
    except ApiError:
        raise
    except Exception as e:
        logger.exception("Failed to save S3 file")
        raise ServiceError(FAILED_SAVE) from e

    synced = False
    # Only sync to DynamoDB for raw-data bucket
    if sync_to_dynamo and PROCESSING_QUEUE_URL and bucket_id == 'raw-data':
        # Send to processing queue to process the new raw object
        try:
            message = _policy_queue_message(json.loads(content), bucket_name, key, scope)
            if message is not None:
                # The request's resolved workspace, set last (none deployment-wide: a body's `workspace_id` is gone).
                sqs_client.send_message(
                    QueueUrl=PROCESSING_QUEUE_URL,
                    MessageBody=json.dumps(workspace_payload(stamped(message), context))
                )
                synced = True
                logger.info("Sent new raw object to the processing queue")
        except (ClientError, BotoCoreError, ValueError, TypeError, AttributeError) as e:
            # The save itself succeeded; a non-JSON / non-object body or a queue
            # failure only means it is not re-processed now (synced=False).
            logger.warning(f"Failed to sync to DynamoDB: {e}")

    return {'success': True, 'message': 'File saved', 'key': key, 'synced': synced}


# ============================================
# DynamoDB Feedback (read + edit)
# ============================================

# Fields an admin may edit on a processed feedback record: `shared.feedback_field_edits`
# (validated, PII-policy applied). `category` and `subcategory` are NOT plain fields: a
# change to either goes through `shared.feedback_category`, exactly like PUT /feedback/{id}/category.
CATEGORY_FIELDS = ('category', 'subcategory')


def _feedback_key_by_id(table, feedback_id: str, scope: WorkspaceScope | None = None) -> dict:
    """The record's primary key via the by-id GSI (its deployment-wide partition, or *scope*'s workspace's only,
    through its view: shared/scoped_query.py), or 404."""
    if scope is None:
        response = table.query(
            IndexName=FEEDBACK_BY_ID_INDEX,
            KeyConditionExpression='#fid = :fid',
            ExpressionAttributeNames={'#fid': FEEDBACK_ID_INDEX_PARTITION},
            ExpressionAttributeValues={':fid': feedback_id_partition(None, feedback_id)},
            Limit=1
        )
    else:
        response = query_partition(scope, table, FEEDBACK_ID_INDEX_PARTITION, feedback_id_partition(scope, feedback_id),
                                   IndexName=FEEDBACK_BY_ID_INDEX, Limit=1)
    items = response.get('Items') or []
    if not items:
        raise NotFoundError('Feedback not found')
    return {'pk': items[0]['pk'], 'sk': items[0]['sk']}


def _stored_item(table, key: dict) -> dict:
    """The record at `key`, strongly read, or 404 (`table`: the table, or a workspace's view of it, `ScopedUpdates`,
    through which a key outside the workspace never reaches DynamoDB)."""
    item = table.get_item(Key=key, ConsistentRead=True).get('Item')
    if not item:
        raise NotFoundError('Feedback not found')
    return item


def _located_item(table, feedback_id: str, source_platform: str,
                  scope: WorkspaceScope | None = None) -> tuple[dict, dict]:
    """`(key, item)` of the record: tried at its source's partition first, else found by id; in *scope*'s
    partitions only (`WS#{ws}#SOURCE#…`, `WS#{ws}#FEEDBACK#…`), so another place's id is not found.

    The editor sends `source_platform` back with the record: since 8.00.00 a review's key (shared/feedback_partitions.py
    `item_key`). One stored before under `SOURCE#{brand_name}` and not yet copied by the re-key is found by its id,
    and so is the copy of one moved (gsi4 lists the copy, never its moved original: shared/feedback_rekey.py).
    """
    view = ScopedUpdates(scope, table)
    if source_platform:
        try:
            key = item_key(scope, source_platform, feedback_id)
            return key, _stored_item(view, key)
        except NotFoundError:
            pass
    key = _feedback_key_by_id(table, feedback_id, scope)
    return key, _stored_item(view, key)


def _requested_category(item: dict, data: dict) -> tuple[str, str | None] | None:
    """`(category, subcategory)` when `data` changes the item's, else None.

    The editor sends the whole record, so an unchanged category is not a change
    (it must not stamp `category_source='manual'`). A new category without a
    subcategory drops the old one, which belonged to the old category.
    """
    if not any(name in data for name in CATEGORY_FIELDS):
        return None
    current = (item.get('category'), item.get('subcategory'))
    category = category_label(data.get('category', current[0]), 'category', required=True)
    if 'subcategory' in data:
        subcategory = category_label(data.get('subcategory'), 'subcategory', required=False)
    else:
        subcategory = current[1] if category == current[0] else None
    return None if (category, subcategory) == current else (category, subcategory)


def _category_change(item: dict, data: dict, scope: WorkspaceScope | None) -> CategoryChange | None:
    """The validated, audited category move `data` asks for (see `shared.feedback_category`): against *scope*'s
    categories, its `gsi2pk` in *scope*'s partitions."""
    requested = _requested_category(item, data)
    if requested is None:
        return None
    category, subcategory = requested
    aggregates_table = get_aggregates_table()
    if not aggregates_table:
        raise ConfigurationError('Aggregates table not configured')
    validate_target(categories_config(aggregates_table, workspace=scope), category, subcategory)
    caller = caller_from_event(app.current_event.raw_event)
    return category_change(item, category, subcategory, override_record(item, caller), workspace=scope)


def _unchanged_since_read(item: dict) -> ConditionBase:
    """The item still is what was read: its last change stamp (``updated_at``) is the one read, or still absent.

    Every in-place change stamps ``updated_at``, so a change that landed after the read fails this and the
    version kept of the read item never hides it.
    """
    stamp = item.get('updated_at')
    return Attr('updated_at').eq(stamp) if isinstance(stamp, str) and stamp else Attr('updated_at').not_exists()


def _refuse_stale_editor(item: dict, data: dict) -> None:
    """409 when the editor's copy is older than the record: it names the ``updated_at`` it was opened with.

    The editor sends the whole record as it opened it, so its untouched fields would otherwise overwrite a
    change made since. A body without ``updated_at`` (an older client) is judged on the server's read only.
    """
    if 'updated_at' not in data:
        return
    opened, stored = data.get('updated_at'), item.get('updated_at')
    if (opened or None) != (stored or None):
        raise ConflictError(LOST_UPDATE_MESSAGE)


def _write_condition(change: CategoryChange | None) -> ConditionBase:
    """A category move's own condition (it exists with the category read), else that it exists."""
    return change.condition if change is not None and change.condition is not None else item_exists()


def _update_kwargs(item: dict, key: dict, edits: FieldEdits, change: CategoryChange | None,
                   edit: ManualEdit) -> dict:
    """One conditional `update_item`: plain fields, the category move, the change stamp.

    Always conditional on the item existing (an edit can never create one) and unchanged since it was
    read; a category move adds "still has the category that was read".
    """
    sets, names, values = assignment_clauses(edits.sets, 'fld')
    removes = [f'#rm{index}' for index in range(len(edits.removes))]
    names.update(dict(zip(removes, edits.removes, strict=True)))
    if change is not None:
        sets, removes = [*sets, *change.sets], [*removes, *change.removes]
        names, values = {**names, **change.names}, {**values, **change.values}
    stamp_sets, stamp_names, stamp_values = assignment_clauses(manual_edit_fields(edit, now_iso()), 'edit')
    return {
        'Key': key,
        'UpdateExpression': update_expression([*sets, *stamp_sets], removes),
        'ConditionExpression': _write_condition(change) & _unchanged_since_read(item),
        'ExpressionAttributeNames': {**names, **stamp_names},
        'ExpressionAttributeValues': {**values, **stamp_values},
    }


def _queue_owed_check(item: dict) -> None:
    """(8.00.00, G121) An edit whose redaction the entity model could not finish marks the item ``pii_check: pending``
    (``shared.feedback_field_edits``); its recheck goes on the processing queue first, 15 minutes on, in the request's
    workspace (shared/pii_check.py). No queue, or a send that fails, is a 503 and the edit is not made: a marked item
    is never left without its check."""
    if not PROCESSING_QUEUE_URL:
        raise ServiceError(PII_CHECK_UNQUEUED)
    message = workspace_payload(recheck_message(Recheck(item_source(item), str(item['feedback_id'])), None),
                                _request.context())
    try:
        sqs_client.send_message(QueueUrl=PROCESSING_QUEUE_URL, MessageBody=json.dumps(message),
                                DelaySeconds=RECHECK_DELAY_SECONDS)
    except (ClientError, BotoCoreError) as e:
        logger.warning(f"The owed name and address check could not be queued: {type(e).__name__}")
        raise ServiceError(PII_CHECK_UNQUEUED) from e


@app.put("/data-explorer/feedback")
@tracer.capture_method
def save_feedback():
    """Update a feedback record in DynamoDB, in place.

    The raw object the record was ingested from is never touched: raw data is
    immutable, so there is no write-back to S3 (the former `sync_to_s3` flag is
    ignored). Only the fields that differ from the stored record change; each is
    validated and put through the source's PII policy (`shared.feedback_field_edits`).
    A category change is validated, moves `gsi2pk` and is audited exactly as
    `PUT /feedback/{id}/category` does (409 on a concurrent change). Before the update the record as it
    was is kept under `silver/` (no version, no edit), and the update stamps `updated_by` (the admin),
    `updated_at` and `change_reason` (the enrichment provenance is left as it was).

    In a workspace (see the module docstring) the record is found in its partitions only, validated against its
    categories and source profiles, written through its view, kept under `ws/{ws}/silver/` and its own data version
    bumped; another place's id is the same 404 as an unknown one.
    """
    _request.require_request_admin()
    scope = _request.scope()
    if not FEEDBACK_TABLE:
        raise ConfigurationError('Feedback table not configured')

    body = json_object_body(app)
    feedback_id = body.get('feedback_id', '')
    data = body.get('data', {})

    if not feedback_id:
        raise ValidationError('Feedback ID is required')
    if not isinstance(data, dict):
        raise ValidationError('data must be an object')
    if not any(name in data for name in (*EDITABLE_FIELDS, *CATEGORY_FIELDS)):
        raise ValidationError('No fields to update')

    table = dynamodb.Table(FEEDBACK_TABLE)
    try:
        key, item = _located_item(table, feedback_id, str(data.get('source_platform') or ''), scope)
        # Before any field check: a stale editor reloads, even when its values match or one fails today's rules.
        _refuse_stale_editor(item, data)
        change = _category_change(item, data, scope)
        edits = field_edits(item, data, scope=scope)
    except ApiError:
        raise
    except Exception as e:
        logger.exception("Failed to read feedback")
        raise ServiceError('Failed to update feedback') from e
    if change is None and not edits.changed:
        return {'success': True, 'message': 'No changes'}

    edit = ManualEdit(actor=actor_from_event(app.current_event.raw_event, admin=True), reason=REASON_DATA_EXPLORER_EDIT)
    kwargs = _update_kwargs(item, key, edits, change, edit)
    # The table itself deployment-wide, the workspace's view in one (a key outside it never reaches DynamoDB).
    view = ScopedUpdates(scope, table)
    # The review as it was before the edit (TENETS.md D1), kept first: an edit whose version cannot be kept is not
    # made (a workspace's under its own silver tier).
    keep_before_edit(item, edit, kwargs, workspace=scope)
    if edits.pii_pending:
        _queue_owed_check(item)
    try:
        apply_conditional_update(view, kwargs)
    except ConflictError:
        # The item vanished (404) or changed since it was read (the shared lost-update 409).
        if not view.get_item(Key=key, ConsistentRead=True).get('Item'):
            raise NotFoundError('Feedback not found') from None
        raise
    aggregates = get_aggregates_table()
    # A re-key copy's edit reaches its original too, until the scope's re-key is done (shared/feedback_rekey.py).
    mirror_quietly(table, scope, key, aggregates=aggregates, read=item)
    # Read-your-write: cached reads move on now, not when the stream reaches the aggregator (the workspace's own).
    bump_data_version(aggregates, scope)
    return {'success': True, 'message': 'Feedback updated'}


@app.get("/data-explorer/buckets")
@tracer.capture_method
def list_buckets():
    """List available S3 buckets for browsing (the same answer on both paths, after the request's gate)."""
    _request.require_request_admin()
    buckets = []
    for bucket_id, config in AVAILABLE_BUCKETS.items():
        if config.get('name'):
            buckets.append({
                'id': bucket_id,
                'name': config['name'],
                'label': config.get('label', config['name']),
                'description': config.get('description', ''),
            })
    return {'buckets': buckets}


@api_handler
def lambda_handler(event: dict, context: Any) -> dict:
    return app.resolve(event, context)
