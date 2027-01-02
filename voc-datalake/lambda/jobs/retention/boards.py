"""voc-retention: an erasure by email also reaches the feedback boards (docs/feature-requests.md -> Erasure).

Board requests are not feedback items: they stay in voc-feature-requests. A person's email is stored
there on a request they filed (``FR#{id}`` / ``META``: ``reporter_email``, ``reporter_name``) and on
every +1 they gave (``FR#{id}`` / ``SUP#{id}``: ``email``, ``name``), and, when an admin opted in to
raw copies (``shared/feature_requests_raw.py``), in every version of those rows' raw copies::

    raw/feature_requests/{YYYY}/{MM}/{DD}/{request or support id}/{sha16}.json

An erasure job with ``field: 'email'`` (and no source, or the source ``feature_requests``) walks
the table with a bounded, paged Scan (no index holds the email). Since 8.00.00 (G65) an erasure by name
(``field: 'author'``) walks it too, matching a request's ``reporter_name`` and a +1's ``name`` exactly (``NAME_FIELD``):
the deployment's job its own rows (``FR#…``, and the migrating default's copies), a workspace's own job its own; each
matched row is the person's own and goes as an address match does. For each matching row, in order:

1. a tombstone (``AUDIT#tombstone#feature_requests``; ids, the legal basis and ``deidentified_at`` only, never
   ``deleted_at``: the row stays; one PutItem, no ``ttl``), so nothing is changed without a record. A request's is
   written for the page before any row changes (its id is random and stays); a +1's right before its re-key, under
   its NEW id only, keyed by its place (a workspace's ``{ws}#{new id}``, since B5's shared key: the deployment's
   and default's +1 of one erasure share the new id);
2. every version under the row's raw folder (the day is the row's own ``created_at``), and, while the migration
   copies into default, under that folder's copy (``ws/{d}/raw/…``, the copy of ``raw/`` M2's object copy makes;
   shared/retention.py ``migration_copy_key``);
3. the row is DE-IDENTIFIED, not deleted. A request: its email and name are REMOVEd (conditional on
   the row still being there). A +1: its id is derived from the email, so it is RE-KEYED
   (``boards_rekey.py``): one transaction puts it under a new id without email and name (``erased_support_id``:
   keyed by the job's own secret, ``erasure_key_id``, over the request and the old id; the same in every place one
   job walks, so M3's delta meets default's copy at the deployment's key) and deletes the old row, then the
   request's totals are recomputed (the +1 still counts). The request's
   title, description and +1 count stay: they are the board's shared content, and the erased person
   can no longer be tied to them; since 8.00.00 (G90) the address itself is taken out of the free text of every row
   (board_text.py: a request's title, description and text fields, a +1's; whoever filed it).

A customer contact (since 7.72.00): a +1's own ``contact_email`` and a request's ``fields.contact_email`` (an address
the person filing it typed; both stored lower-cased) match too. A row that names the address only as its contact gets
its raw copies deleted and that one field REMOVEd (only while it still holds a spelling of the address); its id stays.
Its raw copies go before the REMOVE, whatever the REMOVE does: they hold the version the scan matched, which names the
address, so a row whose contact changed since keeps its new contact, loses those copies and is not counted. The
trade-off (a +1 and a contact-only request alike): a raw folder is deleted whole, every version in it, the versions an
edit wrote after the contact changed included, which no longer name the address; so the supporter's or reporter's own
submission is gone from the archive while the row keeps it. A +1's re-key judges its contact on the +1 as read again
(since 7.72.03), never as the scan saw it: a +1 whose own address and contact are both the erased one is re-keyed
without either, one whose contact changed since the scan keeps its new contact, and one re-keyed for its own address
whose contact became the address since the scan loses that too. A row the transaction finds changed since the read is
read again and tried again (``MAX_TRIES``), then the job fails (``boards_rekey.SupportKeptChanging``).

A second sweep (7.72.03): the boards' edit routes write, then archive (``put_support_route``: ``put_support`` then
``archive_support``; ``put_request``: ``update_request`` then ``archive_request``), so an edit landing between the
first sweep and the change (a re-key, a contact's REMOVE, a request's de-identify) would leave its version, naming the
address, in the folder, even when a later edit or a delete then made the change not hold; so every matched row's folder
is swept once more after the change, whatever it did (one more ListObjectVersions page per matched row). An edit of a
re-keyed +1's old id is refused (``put_support(replacing=True)`` holds only while the row is there: 404, nothing
archived); a request edited after its de-identify archives the row as it now is, without the reporter. Since 8.00.00
(G82) the two races left before are closed: (a) an edit whose write lands before the change and whose archive lands
after the second sweep is found by the route itself, which reads the row again after its archive and finds it gone or
stamped ``erased_at`` (set by every change here, ``remove_fields(stamp=True)``, board_text.py) at or past the version
it archived, then has voc-retention sweep that folder (shared/feature_requests_raw_gone.py ``sweep_if_late``); (b) a
crash between the change and the second sweep leaves this job's guard pending (a sweep row put before the first
sweep, closed after the second, ``_guard``), which the next erasure of the scope sweeps, the versions up to
``ERASURE_GRACE`` after it (board_raw_gone.py). The phase first sweeps its scopes' pending rows (handler.py), a
deleted row's copies whose invoke never ran among them.

Records (since 7.72.00): a request's id tombstone is put only if new (the lineage pass reads its existence alone, so
a request whose contact alone matched marks the artifacts that cite it, as any erased request), and each erasure also
puts its own record of each field it removes from a request (``{request id}#reporter#{token}``,
``{request id}#contact#{token}``: the job, its legal basis), so a second erasure meeting the request is recorded too;
a +1 whose contact alone matched gets ``{request id}#contact#{token}``, never its own id, which derives from its
supporter's address (the supporter is not erased). That record stands for the attempt, written before anything of the
page changes: it covers the row's raw copies, deleted whatever the REMOVE then does, and is kept when the REMOVE does
not hold (the contact changed since the scan). A promote (shared/feature_requests_promote.py) makes each +1's
contact a participant, so after this no later promote finds the address again.

**A workspace's boards (7.455.00's B2a, this since its B4):** a workspace's request and +1 are the same rows under
``WS#{ws}#FR#{id}`` (shared/feature_requests_store.py). The Scan matches them as it matches the deployment's (its
filter reads the sort key and the address only), so the deployment's erasure by email reaches every workspace's
boards. A job that names a workspace walks its own boards (7.506.00, B4b), with no Scan: ``workspace_page`` reads its
request listing (gsi1 ``WS#{ws}#FRS``, keys only) a page at a time and each request's own partition, so it never
reaches the deployment's rows or another workspace's (test_board_own_workspace_erasure.py). Each row is changed in
its own place, read from its ``pk`` (shared/retention.py ``item_scope``; since 8.00.00 a row under a ``WS#`` key naming
no workspace is left out of its page and counted before it reaches this module, handler.py ``_without_unscoped_rows``):
a request's REMOVE by its own key, a +1's re-key, read and recount under the workspace's keys
(``boards_rekey.py``). A workspace's row's raw copies are under its own ``ws/{ws}/raw/feature_requests/…``
(7.494.00, shared/feature_requests_raw.py), which its sweep deletes, never the deployment's folder of the same ids.

On voc-feature-requests the worker reads (Scan, GetItem, Query), updates, and puts / deletes rows
under ``FR#*`` and ``WS#{ws}#FR#*`` only (the re-key). A request whose reporter was erased counts as erased evidence for
the lineage pass (``lineage.py``): documents and personas listing it in ``input_feature_request_ids``
are marked like for an erased review.
"""

from __future__ import annotations

import secrets
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from typing import Any, Final

from boto3.dynamodb.conditions import Attr, ConditionBase, Key
from botocore.exceptions import ClientError

from jobs.retention import board_audiences, board_raw_gone, board_text, boards_rekey, exports, workspaces
from jobs.retention.board_audiences import AUDIENCE
from jobs.retention.board_text import SUPPORT_SK_PREFIX
from jobs.retention.copies import tombstone_record
from jobs.retention.runs import MODE_ERASE, note_erased_source, note_lineage_workspace
from shared import retention
from shared.aws import is_conditional_check_failure
from shared.dynamo_paging import query_all
from shared.feature_requests_raw import FEATURE_REQUESTS_SOURCE, erasure_reaches_boards
from shared.feature_requests_raw_gone import ERASED_AT, KIND_ERASURE, folder_of, queue_sweep
from shared.feature_requests_store import erased_support_id, request_key, request_pk, requests_partition, write_meta
from shared.indexes import FEATURE_REQUESTS_LISTING_INDEX, GSI1_ROW_KEYS
from shared.retention import BOARD_COUNTER, FREE_TEXT_COUNTER, REKEY_KEY_FIELD
from shared.timestamps import now_iso
from shared.ws_repo import WorkspaceScope

# The boards' source id (raw copies, tombstones) doubles as the table's key in ``Walk.tables``.
BOARDS_SOURCE: Final = FEATURE_REQUESTS_SOURCE
STORE_BOARDS: Final = FEATURE_REQUESTS_SOURCE
ERASE_FIELD: Final = 'email'
#: (8.00.00, G65) An erasure by name: a request's ``reporter_name`` and a +1's ``name`` equal to the value, exactly
#: (as an ``author`` erasure matches a review's ``author``). The deployment's job reaches the deployment's own boards
#: (and the migrating default's copy of them), a workspace's own job that workspace's: a name is not unique across
#: workspaces (shared/retention.py ``reaches_workspaces``).
NAME_FIELD: Final = 'author'
#: What a request (META) and a +1 store of their person's name.
_REPORTER_NAME: Final = 'reporter_name'
_SUPPORTER_NAME: Final = 'name'
PAGE_SIZE: Final = 100
#: How many times a +1's re-key is tried when the +1 changed between its read and the write (boards_rekey.rekey);
#: past them the job fails (``boards_rekey.SupportKeptChanging``) and an admin runs it again.
MAX_TRIES: Final = 3
#: The length of an erasure's secret (runs.py ``take_rekey_key``: ``secrets.token_bytes(32)``, 7.538.00).
_SECRET_BYTES: Final = 32
# The request row's sort key, as its store writes it.
_REQUEST_SK: Final = request_key('_')['sk']
# What a request row stores about its reporter (REMOVEd); a +1 is re-keyed instead (boards_rekey.py).
_REPORTER_FIELDS: Final = ('reporter_email', 'reporter_name')
#: A customer contact's address (shared/feature_board_fields.py ``EMAIL_FIELDS``): a +1's own field, a request's in
#: its ``fields`` map; stored normalised (lower-cased).
_CONTACT: Final = 'contact_email'
_PROJECTION: Final = ('pk', 'sk', 'request_id', 'support_id', 'created_at', 'email', 'reporter_email', _CONTACT,
                       _REPORTER_NAME, _SUPPORTER_NAME)
#: What a named workspace's walk reads of the request listing (gsi1): the table's and the index's keys alone (LOCKSTEP
#: with lib/stacks/retention-board-grants.ts ``BOARD_LISTING_ATTRIBUTES``, whose IAM refuses any other attribute).
LISTING_KEYS: Final = GSI1_ROW_KEYS
# The listing cursor a workspace page was read from: a hand-over mid-page reads that page again (idempotent: a request's
# tombstone is put only if new, and a row already changed no longer matches).
_PAGE_START: Final = 'from'


def applies(run: Mapping[str, Any]) -> bool:
    """An erasure by email or (8.00.00) by name that is not limited to another source."""
    return run.get('mode') == MODE_ERASE and erasure_reaches_boards(run.get('field'), run.get('source'))


def _spellings(value: str) -> list[str]:
    return list(dict.fromkeys([value.strip().lower(), value]))


def erase_filter(value: str, field: str = ERASE_FIELD, copy: WorkspaceScope | None = None) -> ConditionBase:
    """Requests filed by, and +1s given by, the email, and (since 7.72.00) a +1 or a request naming it as its customer
    contact (``contact_email``, a +1's own field, a request's in ``fields``): case-insensitive, the boards store both
    lower-cased. By name (``NAME_FIELD``, 8.00.00): a request whose ``reporter_name`` and a +1 whose ``name`` is the
    value exactly, the deployment's own rows only (``FR#…``), and the migrating default's copies of them (``copy``)."""
    if field == NAME_FIELD:
        own = Attr('pk').begins_with(request_pk(''))
        if copy is not None:
            own = own | Attr('pk').begins_with(request_pk('', workspace=copy))
        return own & ((Attr('sk').eq(_REQUEST_SK) & Attr(_REPORTER_NAME).eq(value))
                      | (Attr('sk').begins_with(SUPPORT_SK_PREFIX) & Attr(_SUPPORTER_NAME).eq(value)))
    spellings = _spellings(value)
    request = Attr('sk').eq(_REQUEST_SK) & (Attr('reporter_email').is_in(spellings)
                                            | Attr(f'fields.{_CONTACT}').is_in(spellings))
    support = Attr('sk').begins_with(SUPPORT_SK_PREFIX) & (Attr('email').is_in(spellings)
                                                            | Attr(_CONTACT).is_in(spellings))
    # (8.00.00, G83) and a board whose list audience names the address (board_audiences.py)
    return request | support | board_audiences.board_condition(spellings[0])


def _matching(value: str, field: str = ERASE_FIELD, copy: WorkspaceScope | None = None) -> dict[str, Any]:
    """The filter and projection of every read of matching rows: the keys and ids, and which address matched (a +1's
    ``email`` or ``contact_email``, a request's ``reporter_email`` or ``fields.contact_email``), or (by name) which name;
    (8.00.00, G90) by email also the rows whose free text could hold it, with that text (board_text.py: ``kept``
    decides on each)."""
    condition = erase_filter(value, field, copy)
    if field != NAME_FIELD:
        condition = condition | board_text.candidates()
    return {'FilterExpression': condition, **_read_projection()}


def _read_projection() -> dict[str, Any]:
    """What every read of a board row projects: the keys and ids, the addresses, a board's audience (8.00.00, G83), and
    (8.00.00, G90) the free text."""
    names = {f'#{name}': name for name in (*_PROJECTION, AUDIENCE)}
    return {'ProjectionExpression': ', '.join([*names, '#fields.#contact', *board_text.projection_paths()]),
            'ExpressionAttributeNames': {**names, '#fields': 'fields', '#contact': _CONTACT,
                                         **board_text.PROJECTION_NAMES}}


def kept(row: Mapping[str, Any], value: str, field: str = ERASE_FIELD) -> bool:
    """Whether a read row is the job's: by name (8.00.00, G65) a row whose name is the value (``name_matches``); by
    email a board the filter's audience clause returned (8.00.00, G83: the only clause that returns a board row), a row
    that holds the address as the person's own or as its contact (``address_roles``, the filter's rule) or (8.00.00,
    G90) in its free text, case-insensitively (board_text.py)."""
    if field == NAME_FIELD:
        return name_matches(row, value)
    if board_audiences.is_board(row):
        return True
    return any(address_roles(row, frozenset(_spellings(value)))) or board_text.BoardText(value).holds(row)


def scan_page(table: Any, value: str, cursor: Mapping[str, Any] | None, field: str = ERASE_FIELD,
              copy: WorkspaceScope | None = None) -> dict[str, Any]:
    """One page of matching rows, with only the fields this pass reads: every place's, the deployment's and each
    workspace's (the deployment's erasure by email); by name the deployment's own (and ``copy``'s, the migrating
    default's) only."""
    kwargs: dict[str, Any] = {'Limit': PAGE_SIZE, **_matching(value, field, copy)}
    if cursor:
        kwargs['ExclusiveStartKey'] = dict(cursor)
    page = table.scan(**kwargs)
    # The free-text candidates the filter returned (it cannot match text case-insensitively) are decided here.
    return {**page, 'Items': [row for row in page.get('Items', []) if kept(row, value, field)]}


def workspace_page(table: Any, workspace: WorkspaceScope, value: str, cursor: Mapping[str, Any] | None,
                   field: str = ERASE_FIELD) -> dict[str, Any]:
    """One page of a named workspace's own matching rows (7.506.00, B4b), with no Scan: up to ``PAGE_SIZE`` of its
    requests from the listing (gsi1 ``WS#{ws}#FRS``, ``LISTING_KEYS`` only), then each request's own partition (its META
    and its +1s, every page) under the same filter and projection as ``scan_page``. A listed row outside the workspace's
    request partitions is never read. The page carries the listing's next key and the cursor it was read from
    (``listing_position``)."""
    names = {f'#{name}': name for name in LISTING_KEYS}
    listing_kwargs: dict[str, Any] = {
        'IndexName': FEATURE_REQUESTS_LISTING_INDEX, 'Limit': PAGE_SIZE, 'Select': 'SPECIFIC_ATTRIBUTES',
        'KeyConditionExpression': Key('gsi1pk').eq(requests_partition(workspace=workspace)),
        'ProjectionExpression': ', '.join(names), 'ExpressionAttributeNames': names}
    if cursor:
        listing_kwargs['ExclusiveStartKey'] = dict(cursor)
    listing = table.query(**listing_kwargs)
    own = request_pk('', workspace=workspace)
    items: list[dict[str, Any]] = []
    scanned = int(listing.get('ScannedCount', 0))
    for row in listing.get('Items', []):
        pk = row.get('pk')
        if not isinstance(pk, str) or not pk.startswith(own) or pk == own:
            continue
        found, read = _partition_matches(table, pk, value, field)
        items.extend(found)
        scanned += read
    if field == ERASE_FIELD and 'LastEvaluatedKey' not in listing:
        # (8.00.00, G83) once its requests are listed, the workspace's own boards whose list audience names the address
        audiences, read = board_audiences.workspace_boards(table, workspace, _spellings(value)[0])
        items.extend(audiences)
        scanned += read
    # The listing's answer, its next key included, with the partitions' matches as its items.
    return {**listing, 'Items': items, 'ScannedCount': scanned, _PAGE_START: dict(cursor) if cursor else None}


def _partition_matches(table: Any, pk: str, value: str, field: str = ERASE_FIELD) -> tuple[list[dict[str, Any]], int]:
    """One request partition's matching rows (every page of it), and how many rows it read. A Query's filter may not
    name the sort key, which ``erase_filter`` reads, so the partition (its META and its +1s, projected as the Scan's) is
    matched here by ``kept`` (``address_roles`` and the free text; by name: ``name_matches``), the same rule."""
    matching = _matching(value, field)
    rows = query_all(table, {'KeyConditionExpression': Key('pk').eq(pk),
                             'ProjectionExpression': matching['ProjectionExpression'],
                             'ExpressionAttributeNames': matching['ExpressionAttributeNames']})
    return [row for row in rows if kept(row, value, field)], len(rows)


def name_matches(row: Mapping[str, Any], value: str) -> bool:
    """``erase_filter``'s rule by name on a read row (8.00.00, G65): a request whose ``reporter_name``, a +1 whose
    ``name`` is ``value`` exactly (a string; a request's other rows read as a +1, as ``address_roles`` reads them)."""
    held = row.get(_SUPPORTER_NAME if is_support(row) else _REPORTER_NAME)
    return isinstance(held, str) and held == value


def address_roles(row: Mapping[str, Any], wanted: frozenset[str]) -> tuple[bool, bool]:
    """``erase_filter``'s rule on a read row: whether it holds one of ``wanted`` as the person's own (a request's
    ``reporter_email``, a +1's ``email``) and as its customer contact (a request's ``fields.contact_email``, a +1's
    ``contact_email``). Any row but a request reads as a +1, as the eraser always has (a request's other rows, such
    as its kept enrichments, hold no address). The eraser's ``matched`` and a workspace walk's partition read both use
    it."""
    if not is_support(row):
        fields = row.get('fields')
        contact = fields.get(_CONTACT) if isinstance(fields, Mapping) else None
        return row.get('reporter_email') in wanted, contact in wanted
    return row.get('email') in wanted, row.get(_CONTACT) in wanted


def listing_position(page: dict[str, Any], _item: dict[str, Any]) -> dict[str, Any]:
    """A workspace page's cursor for a hand-over mid-page: the listing cursor the page was read from, read again (empty
    for the first page: the phase starts over)."""
    start = page.get(_PAGE_START)
    return dict(start) if isinstance(start, Mapping) else {}


def _kind(row: Mapping[str, Any]) -> str:
    return _REQUEST_SK if row.get('sk') == _REQUEST_SK else SUPPORT_SK_PREFIX


def _item_id(row: Mapping[str, Any]) -> str:
    """The request id (META) or the old support id (a +1): the raw folder's name (never a tombstone's)."""
    if _kind(row) == _REQUEST_SK:
        return boards_rekey.request_id_of(row)
    return str(row.get('support_id') or str(row['sk']).removeprefix(SUPPORT_SK_PREFIX))


def raw_folder(row: Mapping[str, Any]) -> str | None:
    """``raw/feature_requests/{YYYY}/{MM}/{DD}/{stem}/`` of the row (a workspace's under its ``ws/{ws}/``, its ``pk``'s
    place), or None without a readable ``created_at`` (shared/feature_requests_raw_gone.py ``folder_of``)."""
    return folder_of(retention.item_scope(row), _item_id(row), row.get('created_at'))


def is_support(row: Mapping[str, Any]) -> bool:
    return _kind(row) == SUPPORT_SK_PREFIX


def _place(row: Mapping[str, Any]) -> dict[str, str]:
    """A workspace row's ``workspace_id`` for its records (7.491.00), none for the deployment's: a request's record's
    key stays the deployment's (the lineage pass reads a board request's tombstone by its id alone, lineage.py; a
    +1's is keyed by its place, ``tombstone``), and a ``WS#`` key naming no workspace fails here (shared/retention.py
    ``item_scope``)."""
    scope = retention.item_scope(row)
    return {} if scope is None else {'workspace_id': scope.ws}


def _put_tombstone_once(aggregates: Any, record: Mapping[str, Any]) -> None:
    """Put a +1's tombstone unless one is stored at its key: an earlier try or run of the same job wrote it, and it
    stays as first written (its time included)."""
    try:
        aggregates.put_item(Item=dict(record), ConditionExpression='attribute_not_exists(pk)')
    except ClientError as exc:
        if not is_conditional_check_failure(exc):
            raise


def tombstone(run: Mapping[str, Any], row: Mapping[str, Any], now: str,
              new_support_id: str | None = None) -> dict[str, Any]:
    """One de-identified row's record: ids, the run, the legal basis and ``deidentified_at`` (nothing is deleted: no
    ``deleted_at``), and a workspace row's ``workspace_id``; never the email or any content.

    A +1's record names ``new_support_id`` (its id after the re-key), never the email-derived old id, and is keyed by
    its place (copies.py ``tombstone_key``: the deployment's ``{id}``, a workspace's ``{ws}#{id}``): one erasure gives
    the deployment's +1 and default's copy the same new id (``erased_support_id``), so a record keyed by the id alone
    would put the second over the first. A request's stays keyed by its id alone (the lineage pass reads it so). Each
    try of one job puts the same record (the same id), so a page read again after a +1's record and before its
    re-key leaves one record, not two: the first, as the put is create-only (``_put_tombstone_once``)."""
    request_id = boards_rekey.request_id_of(row)
    if not is_support(row):
        return {**tombstone_record(run, BOARDS_SOURCE, request_id, STORE_BOARDS, now, action='deidentified'),
                'feature_request_id': request_id, **_place(row)}
    if not new_support_id:
        raise ValueError('a +1 tombstone names the re-keyed support id')
    # Its place in its key and its ``workspace_id`` both from ``tombstone_record`` (the row's scope).
    return {**tombstone_record(run, BOARDS_SOURCE, new_support_id, STORE_BOARDS, now, retention.item_scope(row),
                               action='deidentified'),
            'feature_request_id': request_id, 'support_id': new_support_id}


def job_tombstone(run: Mapping[str, Any], row: Mapping[str, Any], now: str, field: str = _CONTACT) -> dict[str, Any]:
    """This job's own record of a field it removed from a row (7.72.00): keyed by the row's request and a random token
    (``{request id}#{field}#{token}``: never a +1's own id, which derives from its supporter's address), the field, the
    request's id, the run and the legal basis only. A request's id tombstone is put only if new, so each erasure that
    changes a request also leaves this record of its own; a +1 whose contact alone matched gets one too. A page read
    again (a resumed or rerun job) writes one more. Its time is ``deidentified_at``, as every de-identification's."""
    request_id = boards_rekey.request_id_of(row)
    key = f"{request_id}#{field.split('_', 1)[0]}#{secrets.token_hex(8)}"
    return {**tombstone_record(run, BOARDS_SOURCE, key, STORE_BOARDS, now, action='deidentified'),
            'feature_request_id': request_id, 'field': field, **_place(row)}


def erasure_key_id(run: Mapping[str, Any]) -> bytes:
    """The ONE input that makes a re-keyed +1's new id the erasure's (shared/feature_requests_store.py
    ``erased_support_id``'s key, with the request's id and the +1's old id): the erasure's own secret, which every
    claim of each of its jobs takes from its row (runs.py ``take_rekey_key``, ``REKEY_KEY_FIELD``, 7.538.00), so every
    place the job walks, every retry or resume of it and a restart of the erasure (the same erasure id,
    api/settings_handler.py ``_continued_erasure``) key alike. ValueError when the run holds none, or one that is not 32
    bytes of hex: never a guessable key. The secret lives at most 30 days past its last use: a completed job removes it
    (runs.py ``spend_rekey_key``), voc-aggregates' TTL one unused for that long."""
    secret = run.get(REKEY_KEY_FIELD)
    try:
        key = bytes.fromhex(secret) if isinstance(secret, str) else b''
    except ValueError:
        key = b''
    if len(key) != _SECRET_BYTES:
        raise ValueError('an erasure re-keys a +1 only with its job row\'s own secret')
    return key


def _delete_folder(s3: Any, bucket: str, folder: str) -> int:
    """Every version under ``folder``; the files deleted."""
    deleted, more = 0, True
    while more:
        objects, more = retention.delete_raw_prefix_page(s3, bucket, folder)
        deleted += objects
    return deleted


def deidentify(table: Any, row: Mapping[str, Any]) -> bool:
    """REMOVE the reporter's email and name from a request row; False when the row is gone meanwhile."""
    # A request's META: a +1's transaction may hold it (write_meta tries again, 7.508.00).
    return write_meta(lambda: remove_fields(table, row, _REPORTER_FIELDS, stamp=True))


def _remove_request_contact(table: Any, row: Mapping[str, Any], spellings: Sequence[str]) -> bool:
    """REMOVE a request's ``fields.contact_email`` while it still holds one of ``spellings``; False when the row is
    gone, or its contact changed, meanwhile."""
    return write_meta(lambda: remove_fields(table, row, (f'fields.{_CONTACT}',), holding=spellings, stamp=True))


def remove_fields(table: Any, row: Mapping[str, Any], fields: Sequence[str], holding: Sequence[str] = (), *,
                  stamp: bool = False) -> bool:
    """REMOVE ``fields`` from the row at ``row``'s key (conditional on the row still being there, and with ``holding``
    on the one field still holding one of those values); False when it is gone, or changed, meanwhile. A field may be a
    path into a map (``fields.contact_email``, each part named on its own). Shared with the membership pass
    (``members.py``). ``stamp`` (a board row, 8.00.00, G82) also SETs ``erased_at`` to now, which a route's late
    archive of the row is judged by (shared/feature_requests_raw_gone.py ``archived_late``)."""
    names: dict[str, str] = {}
    paths = []
    for n, field in enumerate(fields):
        parts = field.split('.')
        placeholders = [f'#f{n}'] if len(parts) == 1 else [f'#f{n}_{m}' for m in range(len(parts))]
        names.update(zip(placeholders, parts, strict=True))
        paths.append('.'.join(placeholders))
    condition = 'attribute_exists(pk)'
    values: dict[str, Any] = {}
    if holding:
        values = {f':h{n}': value for n, value in enumerate(holding)}
        condition += f" AND {paths[0]} IN ({', '.join(values)})"
    expression = 'REMOVE ' + ', '.join(paths)
    if stamp:
        names['#erased'], values[':erased'] = ERASED_AT, now_iso()
        expression = 'SET #erased = :erased ' + expression
    try:
        table.update_item(
            Key={'pk': row['pk'], 'sk': row['sk']},
            UpdateExpression=expression,
            ConditionExpression=condition,
            ExpressionAttributeNames=names,
            **({'ExpressionAttributeValues': values} if values else {}),
        )
    except ClientError as e:
        if is_conditional_check_failure(e):
            return False
        raise
    return True


class BoardEraser:
    """Erases the person from the matched board rows of one page, counting into ``run``."""

    def __init__(self, run: dict[str, Any], tables: Mapping[str, Any], s3: Any, bucket: str, value: str = '',
                 copy: WorkspaceScope | None = None, field: str = ERASE_FIELD) -> None:
        self._run = run
        self._table = tables[STORE_BOARDS]
        self._aggregates = tables['aggregates']
        self._s3 = s3
        self._bucket = bucket
        # The migrating default, whose object copy holds each folder's copy (``_sweep``; shared/retention.py
        # ``migration_copy_key``).
        self._copy = copy
        # The erased address as the filter matched it (``_spellings``): which of a row's fields holds it. By name
        # (8.00.00) the name itself: a row it matched is the person's own, never a contact.
        self._field = field
        self._name = value if field == NAME_FIELD else ''
        self._wanted = frozenset(_spellings(value)) if value and not self._name else frozenset()
        # (8.00.00, G83) a list board's audience, by email only
        self._audiences = (board_audiences.AudienceEraser(run, tables, self._table, _spellings(value)[0])
                           if self._wanted else None)
        # (8.00.00, G90) The address in the rows' free text (board_text.py), by email only.
        self._text = board_text.BoardText(value if not self._name else '')

    def matched(self, row: Mapping[str, Any]) -> tuple[bool, bool]:
        """Whether the row holds the address as the person's own (a +1's ``email``, a request's ``reporter_email``)
        and as its customer contact (``contact_email``); a row the eraser cannot tell (no value given) reads as the
        person's own, as before 7.72.00."""
        if self._name:
            return name_matches(row, self._name), False
        if not self._wanted:
            return True, False
        return address_roles(row, self._wanted)

    def tombstones(self, rows: Sequence[Mapping[str, Any]]) -> None:
        """One tombstone per request row, one PutItem each, before any row changes (copies.write_tombstones'
        rule). A +1's is written in ``erase``, right before its re-key: its new id is decided there. First, every row's
        place (shared/retention.py ``item_scope``): a ``WS#`` key naming no workspace (which the handler already left
        out of the page, 8.00.00) would fail the job here, before any record is put or any row of the page changes;
        then each workspace's exports are closed (exports.py ``note_workspace``). (8.00.00, G90) A row whose free text
        holds the address gets this job's own record of it (board_text.py); one matched by that text alone gets no
        other record."""
        places = {place for place in (retention.item_scope(row) for row in rows) if place is not None}
        for place in places:
            # A workspace's export copies its ws/{ws}/raw/, these rows' copies with it (7.494.00): closed before any of
            # them goes, cleared by the `exports` phase.
            exports.note_workspace(self._run, place, self._aggregates)
        now = now_iso()
        for row in rows:
            if board_audiences.is_board(row):
                if self._audiences is not None:
                    self._audiences.record(row, now)
                continue
            own, contact = self.matched(row)
            if self._text.holds(row):
                # (8.00.00, G90) This job's own record of the free text it rewrites, before anything changes.
                self._aggregates.put_item(Item=job_tombstone(self._run, row, now, board_text.FREE_TEXT_FIELD))
            if not (own or contact):
                # Matched by its free text alone: not the person's row, so no id tombstone and no lineage.
                continue
            if not is_support(row):
                # Put only if new (7.72.00): a later erasure that meets the request again never overwrites the first's
                # record (the lineage pass reads the key's existence alone); so each job also leaves its own record of
                # each field it removes, its legal basis with it.
                self._put_new(tombstone(self._run, row, now))
                if own and (self._wanted or self._name):
                    field = _REPORTER_NAME if self._name else 'reporter_email'
                    self._aggregates.put_item(Item=job_tombstone(self._run, row, now, field))
                if contact:
                    self._aggregates.put_item(Item=job_tombstone(self._run, row, now))
            elif not own:
                # A +1 that names the address as its contact only (7.72.00): this job's own record, which names no
                # +1 id, written before anything of the page changes, its raw copies included.
                self._aggregates.put_item(Item=job_tombstone(self._run, row, now))

    def _put_new(self, item: Mapping[str, Any]) -> None:
        try:
            self._aggregates.put_item(Item=dict(item), ConditionExpression='attribute_not_exists(pk)')
        except ClientError as e:
            if not is_conditional_check_failure(e):
                raise

    def erase(self, row: Mapping[str, Any]) -> None:
        """The row's raw copies (every version), then its email and name (a +1: re-keyed without them), then its raw
        copies again, whatever that change did. The copies go first: they hold the version the scan matched, which
        names the address (a +1's copies hold its ``contact_email`` too, shared/feature_requests_raw.py), even when the
        row changed or went since, and a crash between the sweep and the change leaves a row a rerun still matches.
        The second sweep takes what a route's edit archived meanwhile, the change held or not (the module's docstring
        says what remains). A row whose change does not hold (gone, or its contact changed meanwhile) is not
        counted. (A ``WS#`` key naming no workspace already failed the job in ``tombstones``.) A board row (8.00.00,
        G83) has no raw copies: the address leaves its audience and its scope's sign-up row (board_audiences.py)."""
        if board_audiences.is_board(row):
            if self._audiences is not None and self._audiences.erase(row):
                self._run[BOARD_COUNTER] = int(self._run.get(BOARD_COUNTER) or 0) + 1
            return
        # (8.00.00, G82) A guard against a crash between the change and the second sweep: a sweep row naming the folder,
        # put before anything changes and closed after the second sweep (board_raw_gone.py ``close``); left pending by a
        # crash, the next erasure of the scope sweeps it (the versions up to ``ERASURE_GRACE`` after it).
        guard = self._guard(row)
        self._sweep(row)
        # (8.00.00, G90) The address out of its free text first: a +1's re-key below copies the row as it then is.
        if self._text.rewrite(self._table, row, lambda: self._read_again(row), self._writer(row)):
            workspaces.count(self._run, FREE_TEXT_COUNTER)
        changed = self._erase_row(row) if any(self.matched(row)) else False
        # Once more, whatever the change did (7.72.03): the routes write, then archive (put_support_route,
        # put_request), so an edit landing between the first sweep and the change left its version here, even when a
        # later edit or a delete then made the change not hold.
        self._sweep(row)
        if guard is not None:
            board_raw_gone.close(self._aggregates, guard)
        if changed:
            self._run[BOARD_COUNTER] = int(self._run.get(BOARD_COUNTER) or 0) + 1
            note_erased_source(self._run, BOARDS_SOURCE)
            # A workspace's row (7.512.00): its projects' artifacts may cite the request, so the workspace_lineage pass
            # walks that workspace (a job that names it walks no listing; lineage.py ``_walks_listing``).
            place = retention.item_scope(row)
            if place is not None:
                note_lineage_workspace(self._run, place.ws)

    def _guard(self, row: Mapping[str, Any]) -> dict[str, Any] | None:
        """The row's crash guard (``erase``), in the row's own place; None without a raw folder or a bucket."""
        if not self._bucket:
            return None
        cutoff = now_iso(datetime.now(UTC) + board_raw_gone.ERASURE_GRACE)
        return queue_sweep(self._aggregates, retention.item_scope(row), KIND_ERASURE, [row], cutoff=cutoff)

    def _read_again(self, row: Mapping[str, Any]) -> Mapping[str, Any] | None:
        """The row at ``row``'s key, strongly consistent, projected as the walk's reads (None when it is gone)."""
        return self._table.get_item(Key={'pk': row['pk'], 'sk': row['sk']}, ConsistentRead=True,
                                    **_read_projection()).get('Item')

    @staticmethod
    def _writer(row: Mapping[str, Any]) -> Callable[[Callable[[], bool]], bool]:
        """How a write of ``row`` runs: a request's META through its store's retry (``write_meta``: a +1's transaction
        may hold it), a +1's as it is."""
        return (lambda call: call()) if is_support(row) else write_meta

    def _sweep(self, row: Mapping[str, Any]) -> None:
        """Every version under the row's raw folder (none without a readable ``created_at`` or a bucket), and, while
        the migration copies into default (3h-M2g1), under that folder's copy there (``ws/{d}/raw/feature_requests/…``),
        first."""
        folder = raw_folder(row)
        if folder is None or not self._bucket:
            return
        # (a workspace's own folder has no migration copy: the copy is of the deployment's raw/, and
        # migration_copy_key answers None for a key outside it)
        copied = retention.migration_copy_key(folder, self._copy) if self._copy is not None else None
        for each in ([copied] if copied is not None else []) + [folder]:
            self._run['deleted_objects'] += _delete_folder(self._s3, self._bucket, each)

    def _erase_row(self, row: Mapping[str, Any]) -> bool:
        own, contact = self.matched(row)
        if not is_support(row):
            changed = deidentify(self._table, row) if own else False
            # A request naming the address as its contact (7.72.00) loses that field only; its tombstone is the page's.
            return (_remove_request_contact(self._table, row, sorted(self._wanted)) if contact else False) or changed
        # Read first: a +1 removed since the scan gets no tombstone naming an id that is never stored. The tombstone
        # still precedes the change. The read leaves a race until the write: the transaction's Delete holds only while
        # the +1 is as read (its updated_at, boards_rekey.rekey), so an edit landing between them cancels it, and the +1
        # is read again and tried again, at most MAX_TRIES times (then the job fails, SupportKeptChanging).
        request_id = boards_rekey.request_id_of(row)
        # The +1's own place: its re-key, reads and recount stay there (named only for a workspace's +1, so the
        # deployment's calls keep their shape).
        place = retention.item_scope(row)
        in_place: dict[str, Any] = {} if place is None else {'workspace': place}
        current = boards_rekey.current_support(self._table, request_id, _item_id(row), **in_place)
        if current is None:
            return False
        if not own:
            return self._erase_contact(current)
        # The erasure's own id for this +1 (the shared key): keyed by the job's secret over the request and the old id,
        # which default's copy shares with the deployment's +1, so both places get it, and every try of this job too.
        support_id = erased_support_id(erasure_key_id(self._run), request_id, _item_id(row))
        for attempt in range(MAX_TRIES):
            if attempt:
                current = boards_rekey.current_support(self._table, request_id, _item_id(row), **in_place)
                if current is None:
                    # its tombstone names an id never stored: keyed by the job's secret, it ties nobody to the +1
                    return False
            # The same new id each try: the tombstone's key is the same, so the +1 keeps one tombstone, and the put is
            # create-only (TENETS: audit and tombstone rows are never overwritten): a retry keeps the first record.
            _put_tombstone_once(self._aggregates, tombstone(self._run, current, now_iso(), support_id))
            # The contact as the +1 holds it now (7.72.03), not as the scan saw it: one changed since keeps its value.
            also = {'also': frozenset({_CONTACT})} if self.matched(current)[1] else {}
            outcome = boards_rekey.rekey(self._table, current, support_id, **also, **in_place)
            if outcome == boards_rekey.SUPPORT_GONE:
                return False
            if outcome == boards_rekey.SUPPORT_REKEYED:
                boards_rekey.recount(self._table, request_id, **in_place)
                return True
            if outcome == boards_rekey.SUPPORT_TAKEN:
                # (8.00.00 review) a rerun meets the +1 its first run re-keyed there, the person's +1 given again
                # since: this one's own id, keyed by its own last change too (the same for every try and copy of it)
                support_id = erased_support_id(erasure_key_id(self._run), request_id,
                                               f"{_item_id(row)}\x1f{current.get('updated_at') or ''}")
        raise boards_rekey.SupportKeptChanging(f'A +1 of request {request_id} kept changing while an address was '
                                               'being erased from it')

    def _erase_contact(self, current: Mapping[str, Any]) -> bool:
        """A +1 that names the address as its customer contact only (7.72.00): its ``contact_email`` REMOVEd, its id
        kept (it derives from the supporter's own address, not the contact's: the supporter is not erased), so its
        tombstone never names that id (anyone who knows the supporter's address could recompute it): it is keyed by the
        request and a random token (``job_tombstone``) and written with the page's, before its raw copies go
        (``tombstones``); then a promote of the request (shared/feature_requests_promote.py, which makes each +1's
        contact a participant) no longer finds the address. The REMOVE holds only while the field still holds a
        spelling of the address (a contact changed since the scan is left as it now is)."""
        return remove_fields(self._table, current, (_CONTACT,), holding=sorted(self._wanted))
