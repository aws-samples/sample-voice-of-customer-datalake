"""Review links for a PR/FAQ or PRD series (docs/document-review.md -> Share for review).

One ACTIVE link per series. Rows in the projects table:

- ``DOCSHARE#{share_id}`` / ``META``: the link (project, series, type, base title, audience,
  ``expires_at_epoch``, ``revoked``, creator). Read by the review routes and by the board pool's
  PreSignUp trigger (``shared.review_share_audience``). Kept after revocation or expiry, with a
  DynamoDB ``ttl`` 30 days past expiry, so an old link answers "no longer valid" for a while.
- ``DCOMMENTS#{project_id}#{series_id}`` / ``SHARE``: which link is the series' current one (its stored id; since
  8.00.00 its id too, ``raw_share_id``, while it is active, and a ``ttl`` at its expiry).
- ``DCRATE#{share_id}#{reviewer digest}`` / ``{UTC day}``: a reviewer's comments that day (``ttl``; since 8.00.00 the
  digest is the address's HMAC under the deployment's digest key, ``reviewer_digest``).

Anyone who can EDIT the project creates or revokes the link (the route's gate); a reviewer signs
in with the board pool's emailed code and may read the newest version and comment, nothing else.

In a workspace (since 7.37.00, docs/multi-workspace.md, the project plan, 3e; the routes pass the request's since
3h-S5, the reviewer routes the routing row's once its workspace is active) each row is the
workspace's (``WS#{ws}#DOCSHARE#{id}``, ``WS#{ws}#DCOMMENTS#…``, ``WS#{ws}#DCRATE#…``: shared/project_keys.py), every
call through the workspace layer, and a new link is ONE scoped transaction: the link's deployment-wide routing row
``DOCSHARE#{id}`` naming the workspace (shared/ws_repo.py ``route_share_id``, the layer's own entry), the link, the
series' pointer, the series' row among the project's commented ones (``comment_series_item``) and the link's row in the
workspace's registry ``WS#{ws}#DOCSHARE_IDS`` (which the hard delete reads). A reviewer's link is resolved by its id
alone (``require_share_for``): the ``DOCSHARE#`` row, and for a routing row the link read from the workspace it names.
Without a workspace every request is the one sent before, but for a link's create, whose transaction since 7.48.00
(projects 3g-d) also puts the series in the deployment's series registry (``COMMENT_SERIES_IDS``) and the link in the
deployment's link registry (``DOCSHARE_IDS``), so an erasure by email finds every deployment link by a Query.

Since 8.00.00 (G78, TENETS.md D5) a link is stored only by its hash, its STORED id (shared/review_share_audience.py
``share_key_id``, which says why SHA-256): every row of it is keyed by that id and its ``share_id`` field holds it (the
link, its routing and registry rows, a reviewer's counters and threads). Only the series' ``SHARE`` pointer keeps the
id itself (``RAW_SHARE_ID_FIELD``), so ``GET …/share`` still answers the path, and only while the link is active: a
revoke deletes the pointer, the first read after expiry removes the id (``current_share``), and the pointer's ``ttl``
(the link's expiry, with ``-c enableProjectsTtl=true``) removes it from a series no one reads again. A link made
before keeps its raw id as its stored id (no migration) and works until it expires (the legacy window, at most
``MAX_EXPIRY_DAYS``); every reader of stored ids takes both shapes (``is_stored_share_id``).
"""
from __future__ import annotations

import secrets
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Final

from boto3.dynamodb.conditions import Attr, Key
from botocore.exceptions import ClientError

from shared import deployment_freeze
from shared.aws import cancelled_by_condition, is_conditional_check_failure
from shared.deployment_digest import address_digest
from shared.dynamo_paging import iter_query
from shared.dynamo_values import plain
from shared.exceptions import ConflictError, NotFoundError, TooManyRequestsError, ValidationError
from shared.feature_boards_audience import audience_emails
from shared.feature_boards_limits import RATE_LIMITED
from shared.ingest_tables import scoped_calls
from shared.participants_settings import validated_domains
from shared.project_keys import (
    DEPLOYMENT_LINK_REGISTRY_PK,
    comment_series_item,
    comments_pk,
    deployment_link_registry_key,
    deployment_series_item,
    review_link_key,
    review_link_registry_key,
    review_link_registry_pk,
    reviewer_rate_pk,
)
from shared.project_writes import (
    PROJECT_DELETION_ATTRIBUTE,
    project_meta_key,
    projects_table_name,
    transact_project_writes,
)
from shared.review_share_audience import (
    MODE_ANYONE,
    MODE_LIST,
    MODES,
    RAW_SHARE_ID_FIELD,
    is_active,
    is_share_id,
    is_share_key_id,
    is_stored_share_id,
    link_digest,
    routed_share,
    share_admits,
    share_key_id,
)
from shared.workspace_config import get_scoped_item
from shared.ws_repo import WorkspaceScope, find_share_route, release_share_route, route_share_id

DEFAULT_EXPIRY_DAYS: Final = 30
#: The longest a link can be made for, and so (8.00.00, G78) the legacy window: a link made before 8.00.00, keyed by
#: its raw id, admits no one later than this many days after the 8.00.00 deploy; a later release can drop the raw
#: lookup (shared/review_share_audience.py ``first_stored``).
MAX_EXPIRY_DAYS: Final = 90
MAX_AUDIENCE_DOMAINS: Final = 20
MAX_AUDIENCE_EMAILS: Final = 200
# A reviewer's new threads + replies per UTC day on one link (an `anyone` link is open to the world).
MAX_REVIEWER_WRITES_PER_DAY: Final = 40
KEPT_AFTER_EXPIRY_SECONDS: Final = 30 * 86_400
#: (8.00.00, G78) How long a link's registry row outlives the link's own ``ttl``: DynamoDB's TTL removes each row on
#: its own, within days, so the registry row (an erasure's and the hard delete's way to the link) is never removed
#: before the link it names, and the link's id (its URL's secret) is not kept for good once the link is gone.
REGISTRY_KEPT_AFTER_LINK_SECONDS: Final = 30 * 86_400
SHARE_INDEX_SK: Final = 'SHARE'
LINK_GONE: Final = 'This review link has expired or was turned off'
PROJECT_BEING_DELETED: Final = 'This project is being deleted; no review link can be made for it'
RATE_TTL_SECONDS: Final = 2 * 86_400
SECONDS_PER_DAY: Final = 86_400
MAX_ACTOR_NAME_CHARS: Final = 120
REVIEW_PATH_PREFIX: Final = '/review/'


def new_share_id() -> str:
    return f'shr_{secrets.token_hex(16)}'


def _now_epoch() -> int:
    return int(time.time())


def validate_share_body(body: Mapping[str, Any]) -> dict[str, Any]:
    """``{audience?: {mode, domains?, emails?}, expires_in_days?}`` (default: anyone, 30 days)."""
    if set(body) - {'audience', 'expires_in_days'}:
        raise ValidationError('body must be {audience?, expires_in_days?}')
    days = body.get('expires_in_days', DEFAULT_EXPIRY_DAYS)
    if isinstance(days, bool) or not isinstance(days, int) or not 1 <= days <= MAX_EXPIRY_DAYS:
        raise ValidationError(f'expires_in_days must be a whole number from 1 to {MAX_EXPIRY_DAYS}')
    return {'audience': _audience(body.get('audience')), 'expires_in_days': days}


def _audience(raw: object) -> dict[str, Any]:
    if raw is None:
        return {'mode': MODE_ANYONE, 'domains': [], 'emails': []}
    if not isinstance(raw, Mapping) or set(raw) - {'mode', 'domains', 'emails'} or raw.get('mode') not in MODES:
        raise ValidationError(f'audience must be {{mode: {"|".join(MODES)}, domains?, emails?}}')
    try:
        domains = validated_domains(raw.get('domains') or [], 'audience.domains', MAX_AUDIENCE_DOMAINS)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    emails = audience_emails(raw.get('emails') or [], MAX_AUDIENCE_EMAILS)
    if raw['mode'] == MODE_LIST and not domains and not emails:
        raise ValidationError('A list audience needs at least one domain or email address')
    return {'mode': raw['mode'], 'domains': domains, 'emails': emails}


def share_view(item: Mapping[str, Any]) -> dict[str, Any]:
    """A link as its project's team sees it (the SPA builds the full URL from its own origin): ``current_share``'s or
    ``create_share``'s answer, whose ``RAW_SHARE_ID_FIELD`` is the link's id (its ``share_id`` the stored one, never
    shown)."""
    raw = item.get(RAW_SHARE_ID_FIELD)
    share_id = raw if is_share_id(raw) else ''
    view: dict[str, Any] = {'share_id': share_id}
    view.update({key: item.get(key) for key in (
        'series_id', 'document_type', 'base_title', 'audience', 'created_at', 'created_by_name', 'expires_at',
        'revoked',
    )})
    view['path'] = f'{REVIEW_PATH_PREFIX}{share_id}'
    view['active'] = is_active(item, _now_epoch())
    return plain(view)


def _index_key(project_id: str, series_id: str, workspace: WorkspaceScope | None) -> dict[str, str]:
    return {'pk': comments_pk(project_id, series_id, workspace=workspace), 'sk': SHARE_INDEX_SK}


def _get(table: Any, key: Mapping[str, str], workspace: WorkspaceScope | None) -> dict[str, Any] | None:
    """The row at ``key`` (strongly consistent; the workspace's view when given), or None."""
    return get_scoped_item(table, key, workspace, ConsistentRead=True) or None


def current_share(table: Any, project_id: str, series_id: str, *,
                  workspace: WorkspaceScope | None) -> dict[str, Any] | None:
    """The series' active link, with its id beside it (``RAW_SHARE_ID_FIELD``, for ``share_view``), or None (the
    workspace's series when given). A pointer whose link is no longer active loses the id it still holds
    (``_forget_raw_id``): an expired link's id is kept nowhere from then on."""
    pointer = _index_key(project_id, series_id, workspace)
    index = _get(table, pointer, workspace)
    stored = index.get('share_id') if index else None
    if index is None or not is_stored_share_id(stored):
        return None
    share = _get(table, review_link_key(stored, workspace=workspace), workspace)
    raw = _raw_id(index, stored)
    if not is_active(share, _now_epoch()):
        _forget_raw_id(table, pointer, index, workspace)
        return None
    if share is None or raw is None:
        return None
    return {**share, RAW_SHARE_ID_FIELD: raw}


def _raw_id(index: Mapping[str, Any], stored: str) -> str | None:
    """The link's id a series' pointer gives: its ``RAW_SHARE_ID_FIELD`` when it is the id of the stored hash (a link
    made since 8.00.00), the stored id itself for a link made before (the legacy window); None otherwise."""
    if not is_share_key_id(stored):
        return stored if is_share_id(stored) else None
    raw = index.get(RAW_SHARE_ID_FIELD)
    return raw if is_share_id(raw) and share_key_id(raw) == stored else None


def _forget_raw_id(table: Any, pointer: Mapping[str, str], index: Mapping[str, Any],
                   workspace: WorkspaceScope | None) -> None:
    """Remove the id from the pointer ``index`` (at ``pointer``) whose link is no longer active (expired; a revoke
    deletes the pointer), only while it still names that link and holds it: a new link's pointer, put meanwhile, is left
    alone. A legacy pointer holds no ``RAW_SHARE_ID_FIELD`` (its link's rows keep the id in their keys until they go).
    A read's own write (shared/deployment_freeze.py ``read_may_write``): skipped while M3's freeze holds the scope's
    rows, so a copy made then still equals its source; a read after the freeze, or the pointer's ``ttl``, removes it."""
    if RAW_SHARE_ID_FIELD not in index or not deployment_freeze.read_may_write(
            None if workspace is None else workspace.ws):
        return
    try:
        scoped_calls(table, workspace).update_item(
            Key=dict(pointer), UpdateExpression='REMOVE #raw',
            ConditionExpression='share_id = :id AND attribute_exists(#raw)',
            ExpressionAttributeNames={'#raw': RAW_SHARE_ID_FIELD},
            ExpressionAttributeValues={':id': index['share_id']})
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise


def create_share(table: Any, *, project_id: str, series: Mapping[str, str], document_id: str,
                 creator: Mapping[str, str], values: Mapping[str, Any],
                 workspace: WorkspaceScope | None) -> tuple[dict[str, Any], bool]:
    """The series' active link, creating one when there is none: ``(link, created)``. In a workspace the link's
    routing row, its series' listing and its registry row go in the same transaction (the module docstring)."""
    existing = current_share(table, project_id, series['series_id'], workspace=workspace)
    if existing is not None:
        return existing, False
    now = datetime.now(UTC)
    expires = _now_epoch() + int(values['expires_in_days']) * SECONDS_PER_DAY
    raw_id = new_share_id()
    # Every row is keyed by the stored id, the id's hash (the module docstring); the id itself only on the pointer.
    share_id = share_key_id(raw_id)
    item = {
        **review_link_key(share_id, workspace=workspace), 'share_id': share_id, 'project_id': project_id,
        'document_id': document_id,
        'series_id': series['series_id'], 'document_type': series['document_type'], 'base_title': series['base_title'],
        'audience': values['audience'], 'revoked': False, 'created_at': now.isoformat(),
        'created_by_sub': creator.get('sub', ''), 'created_by_name': creator.get('name', ''),
        'expires_at_epoch': expires, 'expires_at': datetime.fromtimestamp(expires, UTC).isoformat(),
        'ttl': expires + KEPT_AFTER_EXPIRY_SECONDS,
    }
    index = {**_index_key(project_id, series['series_id'], workspace), 'share_id': share_id,
             RAW_SHARE_ID_FIELD: raw_id, 'updated_at': now.isoformat(), 'ttl': expires}
    entries = [
        {'Put': {'TableName': table.name, 'Item': item, 'ConditionExpression': 'attribute_not_exists(pk)'}},
        {'Put': {'TableName': table.name, 'Item': index}},
    ]
    route = None
    if workspace is not None:
        route = route_share_id(share_id, workspace=workspace, routed_at=now.isoformat(), ttl=item['ttl'])
        entries += _workspace_rows(table, project_id, series['series_id'], share_id, now.isoformat(), workspace,
                                   registry_ttl(item['ttl']))
    else:
        entries += _deployment_rows(table, project_id, series['series_id'], share_id, now.isoformat(),
                                    registry_ttl(item['ttl']))
    # The project's delete fence: a link made once the delete began, after its review links' sweep had run, would
    # outlive the project.
    entries.append(not_being_deleted(projects_table_name(table), project_id, workspace=workspace))
    # Its index in the transaction sent: a workspace's one outside entry (the route) goes first (shared/project_writes.py).
    fence_index = len(entries) - 1 + (route is not None)
    try:
        transact_project_writes(table, entries, workspace=workspace, outside=route)
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') == 'TransactionCanceledException':
            if cancelled_by_condition(error, fence_index):
                raise ConflictError(PROJECT_BEING_DELETED) from error
            raise ConflictError('The review link changed meanwhile; reload and try again') from error
        raise
    return {**item, RAW_SHARE_ID_FIELD: raw_id}, True


def registry_ttl(link_ttl: int) -> int:
    """A link's registry row's ``ttl`` (8.00.00, G78): ``REGISTRY_KEPT_AFTER_LINK_SECONDS`` past the link's own."""
    return int(link_ttl) + REGISTRY_KEPT_AFTER_LINK_SECONDS


def _workspace_rows(table: Any, project_id: str, series_id: str, share_id: str, at: str,
                    workspace: WorkspaceScope, ttl: int) -> list[dict[str, Any]]:
    """A workspace link's other two rows: its series among the project's commented ones (shared/project_keys.py
    ``comment_series_item``, which says why this put is unconditioned) and the link in the workspace's registry (only
    if new), naming the link's project and series, so the per-project delete (3h) reaches a project's links, revoked
    ones too, and prunes their registry rows. Its ``ttl`` (8.00.00, G78: ``registry_ttl``) is a month past the link's
    own, so the workspace's delete and an erasure always find the link while any row of it is left, and its id goes
    once the link has gone (with ``-c enableProjectsTtl=true``; without it no row of the link expires)."""
    listing = comment_series_item(project_id, series_id, at, workspace=workspace)
    registry = {**review_link_registry_key(share_id, workspace=workspace), 'created_at': at, 'project_id': project_id,
                'series_id': series_id, 'ttl': ttl}
    return [{'Put': {'TableName': table.name, 'Item': listing}},
            {'Put': {'TableName': table.name, 'Item': registry, 'ConditionExpression': 'attribute_not_exists(pk)'}}]


def _deployment_rows(table: Any, project_id: str, series_id: str, share_id: str, at: str,
                     ttl: int) -> list[dict[str, Any]]:
    """A deployment link's other two rows (since 7.48.00, projects 3g-d), as a workspace's: its series in the
    deployment's series registry (unconditioned, for ``comment_series_item``'s reason) and the link in the
    deployment's link registry (only if new), naming its project and series. An erasure by email finds every link of
    the deployment there, a revoked one too, whose series' pointer the revoke deleted; its ``ttl`` a workspace's
    (``registry_ttl``, 8.00.00)."""
    registry = {**deployment_link_registry_key(share_id), 'created_at': at, 'project_id': project_id,
                'series_id': series_id, 'ttl': ttl}
    return [{'Put': {'TableName': table.name, 'Item': deployment_series_item(project_id, series_id, at)}},
            {'Put': {'TableName': table.name, 'Item': registry, 'ConditionExpression': 'attribute_not_exists(pk)'}}]


def revoke_share(table: Any, project_id: str, series_id: str, actor_name: str, *,
                 workspace: WorkspaceScope | None) -> bool:
    """Turn off the series' link (kept as revoked); False when there was none (the workspace's series when given). The
    pointer, which holds the link's id, is deleted."""
    index = _get(table, _index_key(project_id, series_id, workspace), workspace)
    share_id = index.get('share_id') if index else None
    if not is_stored_share_id(share_id):
        return False
    calls = scoped_calls(table, workspace)
    try:
        calls.update_item(
            Key=review_link_key(share_id, workspace=workspace), UpdateExpression='SET revoked = :yes, revoked_by = :by',
            ConditionExpression='attribute_exists(pk)',
            ExpressionAttributeValues={':yes': True, ':by': actor_name[:MAX_ACTOR_NAME_CHARS]},
        )
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
    calls.delete_item(Key=_index_key(project_id, series_id, workspace))
    return True


def not_being_deleted(table_name: str, project_id: str, *, workspace: WorkspaceScope | None) -> dict[str, Any]:
    """A link create's condition check on its project's ``META`` (since 7.148.00): refused once the project's delete
    has begun (shared/project_writes.py ``PROJECT_DELETION_ATTRIBUTE``, set by the delete's fence and kept on its
    tombstone). A missing ``META`` passes, as before: the route's gate has already found the project."""
    return {'ConditionCheck': {'TableName': table_name, 'Key': project_meta_key(project_id, workspace=workspace),
                               'ConditionExpression': 'attribute_not_exists(#deleting)',
                               'ExpressionAttributeNames': {'#deleting': PROJECT_DELETION_ATTRIBUTE}}}


@dataclass(frozen=True)
class ProjectLink:
    """One of a project's review links (the deployment's, or a workspace's since 3h-S4 part 2): its stored id (the id's
    hash since 8.00.00, a legacy link's id) and the series it shares."""

    share_id: str
    series_id: str

    @property
    def digest(self) -> str:
        """The link's id as an audit row names it: a digest, never the id, which is the secret its URL carries; the same
        for both stored shapes (shared/review_share_audience.py ``link_digest``)."""
        return link_digest(self.share_id)

    def audit_target(self, project_id: str) -> dict[str, str]:
        """What its delete's audit row names (no content, shared/delete_audit.py): the project and the link's
        ``digest``."""
        return {'project_id': project_id, 'link_digest': self.digest}


def deployment_project_links(table: Any, project_id: str, *, series_ids: Iterable[str]) -> list[ProjectLink]:
    """Every review link of the deployment's project ``project_id``, revoked and expired ones too, each once.

    Strongly consistent reads: the deployment's link registry (``DOCSHARE_IDS``, one deployment-wide partition, paged
    to the end; its rows name their project, since 7.48.00 and through the backfill before), filtered to the project;
    then the series' pointer (``DCOMMENTS#{project}#{series}`` / ``SHARE``) of each of ``series_ids`` (the caller's: the
    series of the project's PR/FAQs and PRDs), so a series' active link is found even when it was made before 7.48.00
    on a deployment whose backfill never ran. A link in neither (made before 7.48.00, its series' documents all gone)
    already serves nothing: every reviewer route reads the document first."""
    # The deployment's scope by position, None: a private helper takes it so (the keyword guard's first rule), and a
    # positional None is no `workspace=None` the ratchet counts (shared/test/test_project_workspace_keyword.py).
    return _project_links(table, project_id, DEPLOYMENT_LINK_REGISTRY_PK, series_ids, None)


def workspace_project_links(table: Any, project_id: str, *, workspace: WorkspaceScope,
                            series_ids: Iterable[str]) -> list[ProjectLink]:
    """Every review link of ``workspace``'s project ``project_id`` (since 3h-S4 part 2), revoked and expired ones too,
    each once, read as ``deployment_project_links`` reads the deployment's: the workspace's link registry
    (``WS#{ws}#DOCSHARE_IDS``, whose rows name their project and series: each written in its link's create
    transaction since 7.37.00, so it lists every link the workspace made), filtered to the project, then the series'
    pointer in the workspace (``WS#{ws}#DCOMMENTS#{project}#{series}`` / ``SHARE``) of each of ``series_ids``."""
    return _project_links(table, project_id, review_link_registry_pk(workspace=workspace), series_ids, workspace)


def _project_links(table: Any, project_id: str, registry_pk: str, series_ids: Iterable[str],
                   workspace: WorkspaceScope | None) -> list[ProjectLink]:
    """The links the registry ``registry_pk`` names for the project, then those the series' pointers in ``workspace``
    name (None: the deployment's), each once, by id."""
    found: dict[str, str] = {}
    for row in iter_query(table, {'KeyConditionExpression': Key('pk').eq(registry_pk),
                                  'FilterExpression': Attr('project_id').eq(project_id), 'ConsistentRead': True}):
        share_id, series_id = row.get('sk'), row.get('series_id')
        if is_stored_share_id(share_id) and isinstance(series_id, str) and series_id:
            found.setdefault(share_id, series_id)
    for series_id in sorted(set(series_ids)):
        index = _get(table, _index_key(project_id, series_id, workspace), workspace)
        share_id = index.get('share_id') if index else None
        if is_stored_share_id(share_id):
            found.setdefault(share_id, series_id)
    return [ProjectLink(share_id, series_id) for share_id, series_id in sorted(found.items())]


def delete_deployment_link(table: Any, project_id: str, link: ProjectLink) -> None:
    """Delete one of a deployment project's review links for the project's delete: the link row (so every reviewer
    route answers ``LINK_GONE`` at once), the series' pointer when it is this link's, then the link's registry row
    last, so a delete stopped in between finds the link again on its retry."""
    table.delete_item(Key=review_link_key(link.share_id, workspace=None))
    _delete_pointer(table, project_id, link, None)  # the deployment's, by position: a private helper (as above)
    table.delete_item(Key=deployment_link_registry_key(link.share_id))


def delete_workspace_link(table: Any, project_id: str, link: ProjectLink, *, workspace: WorkspaceScope) -> None:
    """Delete one of ``workspace``'s project's review links for the project's delete (since 3h-S4 part 2), in the
    workspace delete's order (jobs/workspace_delete/sweeps.py ``_delete_review_links``): the link's deployment-wide
    routing row ``DOCSHARE#{id}`` first, only while it names this workspace (shared/ws_repo.py
    ``release_share_route``), so no reviewer route finds the link from then on; then the link's own row, the series'
    pointer when it is this link's, and the link's row in the workspace's registry last, each through the workspace's
    view (``scoped_calls``), so a delete stopped in between finds the link again on its retry."""
    release_share_route(table, link.share_id, workspace=workspace)
    calls = scoped_calls(table, workspace)
    calls.delete_item(Key=review_link_key(link.share_id, workspace=workspace))
    _delete_pointer(table, project_id, link, workspace)
    calls.delete_item(Key=review_link_registry_key(link.share_id, workspace=workspace))


def _delete_pointer(table: Any, project_id: str, link: ProjectLink, workspace: WorkspaceScope | None) -> None:
    """The series' ``SHARE`` pointer, only while it names this link (a revoked link's series may point elsewhere; its
    ``share_id`` is the link's stored id, either shape), in ``workspace`` (None: the deployment's, the table itself as
    before)."""
    try:
        scoped_calls(table, workspace).delete_item(
            Key=_index_key(project_id, link.series_id, workspace), ConditionExpression='share_id = :id',
            ExpressionAttributeValues={':id': link.share_id})
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise


def require_share_for(table: Any, share_id: str, email_lc: str, *,
                      workspace_active: Callable[[WorkspaceScope], bool] | None,
                      ) -> tuple[dict[str, Any], WorkspaceScope | None]:
    """The active link when it admits ``email_lc``, and the workspace it is kept in (None: the deployment's); 404
    (one message) for anything else. The id alone names it, hashed before any read (since 8.00.00, G78:
    shared/ws_repo.py ``find_share_route``, the hashed key first, then a legacy link's raw one); a routing row's link
    is read from the workspace it names, and nowhere else, only once ``workspace_active`` says that workspace is
    ``active`` (since 3h-S5: a workspace being deleted, or gone, answers the same 404 before anything of it is read, so
    nothing is written there either; a caller must say which check it makes, and one that passes None serves no
    workspace's link), and kept only when it is the link of the stored id it was found under (``routed_share``, a
    constant-time compare); a routing row naming anything but a workspace refuses."""
    if not is_share_id(share_id):
        raise NotFoundError(LINK_GONE)
    stored, (share, workspace) = find_share_route(table, share_id)
    if workspace is not None:
        if workspace_active is None or not workspace_active(workspace):
            raise NotFoundError(LINK_GONE)
        share = routed_share(stored, _get(table, review_link_key(stored, workspace=workspace), workspace))
    if share is None or not share_admits(share, email_lc, _now_epoch()):
        raise NotFoundError(LINK_GONE)
    return share, workspace


#: How many hex characters of the keyed digest name a reviewer in a counter's key (the length the bare one had).
REVIEWER_DIGEST_CHARS: Final = 24


def reviewer_digest(email_lc: str) -> str:
    """(8.00.00, G79) A reviewer's address in a daily counter's key: keyed by the deployment's digest key
    (shared/deployment_digest.py), so no one who reads the table and knows an address can tell whether that person
    reviewed; before 8.00.00 a bare SHA-256 (those rows expire with their ``ttl``)."""
    return address_digest(email_lc, length=REVIEWER_DIGEST_CHARS)


def count_reviewer_write(table: Any, share_id: str, email_lc: str, *, workspace: WorkspaceScope | None) -> None:
    """One more reviewer write today on the link whose id is ``share_id`` (as presented); 429 ``rate_limited`` past the
    daily budget (the link's workspace when given). The counter is keyed by the id's hash (8.00.00, G78), a legacy
    link's too, so no counter's key holds a link's id."""
    day = datetime.now(UTC).strftime('%Y-%m-%d')
    try:
        scoped_calls(table, workspace).update_item(
            Key={'pk': reviewer_rate_pk(share_key_id(share_id), reviewer_digest(email_lc), workspace=workspace),
                 'sk': day},
            UpdateExpression='ADD n :one SET #ttl = :ttl',
            ConditionExpression='attribute_not_exists(n) OR n < :max',
            ExpressionAttributeNames={'#ttl': 'ttl'},
            ExpressionAttributeValues={':one': 1, ':max': MAX_REVIEWER_WRITES_PER_DAY, ':ttl': _now_epoch() + RATE_TTL_SECONDS},
        )
    except ClientError as error:
        if is_conditional_check_failure(error):
            raise TooManyRequestsError(RATE_LIMITED) from error
        raise
