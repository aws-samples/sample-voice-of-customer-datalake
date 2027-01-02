"""voc-retention: the quarantine's messages go with what a run deletes (8.00.00, G210; TENETS.md D5).

A plugin ingestor keeps a ``redact`` source's message in quarantine before it drops it (shared/quarantine.py):
``quarantine/{source}/{YYYY}/{MM}/{DD}/{stem}/{sha16}.json``, or the same under a workspace's ``ws/{ws}/``. It is a
copy of a review (redacted, never stored as an item), so every run that deletes reviews reaches it, in the
``quarantine`` phase, after the items and the form tests, before the exports:

- a retention window: a message of a retained source quarantined before the source's cutoff (the key's day, which is
  the processing day an item's ``date`` would have been), in the deployment's place and every listed workspace's;
- a whole-source erasure (``field: 'source'``): every message of the source, in the job's scope only (the
  deployment's place, or the named workspace's own);
- an erasure by ``source_id``: the item's messages by the key's stem (collision-free, shared/archive_keys.py), with
  the job's ``source`` when it names one;
- an erasure by ``author``, ``csv_row_id`` or ``email``: each message of the job's sources read (one ``GetObject``, at
  most ``MAX_BODY_BYTES``) and judged by the items' own rule (shared/retention.py ``erase_matches``, the message's
  ``id`` as its ``source_id``). A ``redact`` message has no author (the policy dropped it) and its addresses are
  redacted, so these rarely match; they are read all the same, never assumed.

Which scopes: a job that names a workspace, that workspace's place only (its cursor may name no other:
workspaces.py ``checked_page``); the deployment's job, the deployment's place, then, for a window or an erasure by
email (shared/retention.py ``reaches_workspaces``), every listed workspace's (workspaces.py ``listing_page``, its
re-walk too). The migrating default's copy holds no quarantine (M2 copies ``raw/`` and ``silver/``), so nothing is
reached there for the deployment.

Each matching key goes whole: every version and delete marker (shared/retention.py ``delete_key_versions``), counted
in ``deleted_objects``. An erasure that deletes one of a workspace's first closes that workspace's exports
(exports.py ``note_workspace``): an export holds every object under ``ws/{ws}/``. No tombstone: a quarantined message
was never an item (as the voice scratch, voice_scratch.py). A key of no quarantine's shape (an object someone put there
by hand) is left. A body that cannot be read, or that is not a quarantine envelope, fails the job, named
(``QuarantineUnreadable``): the erasure cannot tell whether it names the person, so it never skips it.

The listing is of versions (``ListObjectVersions``, ``s3:prefix`` the place: lib/stacks/retention-quarantine.ts), so a
message hidden behind a delete marker is reached too. The cursor: the workspace walk's (workspaces.py), the deployment's
``deployment_done``, and the place's listing position (``after``: the last key handled, every version of it decided).
"""
from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from datetime import datetime
from typing import Any, Final

from botocore.exceptions import ClientError

from jobs.retention import exports, workspaces
from jobs.retention.members import STORE_MEMBERS
from jobs.retention.runs import MODE_ERASE, MODE_RETENTION
from jobs.retention.silver_history import FIELDS
from shared import retention
from shared.archive_keys import archive_key_stem
from shared.feedback_partitions import item_key
from shared.quarantine import QuarantineKey, parse_key, quarantine_root
from shared.ws_repo import WorkspaceScope

__all__ = ['PHASE', 'QuarantineEraser', 'QuarantineUnreadable']

#: The phase's name (handler.py).
PHASE: Final = 'quarantine'
DEPLOYMENT_DONE: Final = workspaces.DEPLOYMENT_DONE
#: Where a place's listing resumes: the last key handled.
AFTER: Final = 'after'
#: The versions one listing page names at most.
PAGE_SIZE: Final = 1000
#: The most bytes of one envelope read (a message fits 340 KiB, shared/ingest_schemas.py ``MAX_STORED_MESSAGE_BYTES``).
MAX_BODY_BYTES: Final = 512 * 1024
#: The erasure fields judged on the message itself (the others are judged on its key).
_BODY_FIELDS: Final = FIELDS


class QuarantineUnreadable(RuntimeError):
    """A quarantined message could not be read, or is not a quarantine envelope: the erasure cannot tell whether it
    names what it erases, so the job fails, named, never skipping it."""

    #: The failed job's next step (the handler shows a class's fixed text).
    what_to_do = ('a message in the raw bucket\'s quarantine/ (or a workspace\'s) could not be read: an administrator '
                  'checks the object and the worker\'s access, then runs the erasure again')


class QuarantineEraser:
    """One run's walk of the quarantine (the module docstring), one listing page a step."""

    def __init__(self, run: dict[str, Any], tables: Mapping[str, Any], s3: Any, bucket: str, value: str, *,
                 clock: Callable[[], datetime] = workspaces.utc_now) -> None:
        self._run, self._s3, self._bucket, self._value, self._clock = run, s3, bucket, value, clock
        self._aggregates = tables['aggregates']
        self._workspaces = tables.get(STORE_MEMBERS)
        mode = run.get('mode')
        self._field = str(run.get('field') or '') if mode == MODE_ERASE else ''
        self._source = run.get('source') if isinstance(run.get('source'), str) and run.get('source') else None
        self._cutoffs = {archive_key_stem(source): str(cutoff) for source, cutoff in
                         (run.get('cutoffs') or {}).items()} if mode == MODE_RETENTION else {}

    def _applies(self) -> bool:
        return bool(self._bucket) and (bool(self._cutoffs) or self._field in retention.ERASE_FIELDS)

    def _walks_workspaces(self) -> bool:
        """The deployment's job reaches the workspaces' places for a window or an erasure by email."""
        return bool(self._cutoffs) or retention.reaches_workspaces(self._field)

    def step(self, cursor: Mapping[str, Any] | None) -> dict[str, Any] | None:
        """One step from ``cursor`` (None: the start) and the next one's cursor; None once done: the deployment's place
        a page a step (its job), then the carried workspace's, then the listing's next page, then the end."""
        if not self._applies():
            return None
        here = dict(cursor) if cursor else workspaces.start(self._run, self._clock)
        if workspaces.named(self._run) is None and here.get(DEPLOYMENT_DONE) is not True:
            return self._deployment_step(here)
        return self._workspaces_step(here)

    def _deployment_step(self, here: dict[str, Any]) -> dict[str, Any]:
        """One page of the deployment's place; once it is done, the cursor says so."""
        after = self._page(None, here.get(AFTER))
        if after is not None:
            return {**here, AFTER: after}
        return {**{name: value for name, value in here.items() if name != AFTER}, DEPLOYMENT_DONE: True}

    def _workspaces_step(self, here: dict[str, Any]) -> dict[str, Any] | None:
        """One page of the carried workspace's place, else the listing's next page; None once the walk is done (at
        once for a deployment's job that reaches no workspace)."""
        if workspaces.named(self._run) is None and not self._walks_workspaces():
            return None
        page = workspaces.checked_page(self._run, here)
        if page:
            return workspaces.page_step(here, page, here.get('at') or {}, self._workspace_step)
        if here.get('listing_done') or self._workspaces is None:
            return None
        return workspaces.listing_page(self._run, self._workspaces, here, self._clock())

    def _workspace_step(self, scope: WorkspaceScope, at: Mapping[str, Any]) -> dict[str, Any] | None:
        after = self._page(scope, at.get(AFTER))
        return None if after is None else {AFTER: after}

    def _page(self, scope: WorkspaceScope | None, after: object) -> str | None:
        """One listing page of ``scope``'s place after ``after``, each matching key deleted whole; the last key
        handled when the place lists more, else None. A key a page cut short is handled on the next page, whole
        (unless it is the page's only key: then it is handled whole now, its versions read by key)."""
        root = quarantine_root(scope)
        request: dict[str, Any] = {'Bucket': self._bucket, 'Prefix': root, 'MaxKeys': PAGE_SIZE}
        if after is not None:
            if not isinstance(after, str) or not after.startswith(root):
                raise ValueError('a carried quarantine cursor is outside its place')
            request['KeyMarker'] = after
        page = self._s3.list_object_versions(**request)
        data = list(page.get('Versions') or [])
        listed = sorted({str(entry.get('Key', '')) for entry in [*data, *(page.get('DeleteMarkers') or [])]})
        if any(not key.startswith(root) for key in listed):
            raise ValueError('a quarantine listing answered a key outside its place')
        truncated = bool(page.get('IsTruncated'))
        # The page's only key, cut short: handled whole now (its data may be on the next page).
        whole = truncated and len(listed) == 1
        handled = listed if whole or not truncated else listed[:-1]
        versions: dict[str, str] = {}
        for entry in data:
            versions.setdefault(str(entry.get('Key', '')), str(entry.get('VersionId') or ''))
        for key in handled:
            if key not in versions and not whole:
                continue  # (delete markers alone: no data left to delete or read)
            parsed = parse_key(key, root)
            if parsed is not None and self._matches(scope, key, parsed, versions.get(key)):
                self._delete(scope, key)
        return handled[-1] if truncated and handled else None

    def _matches(self, scope: WorkspaceScope | None, key: str, parsed: QuarantineKey, version: str | None) -> bool:
        if self._cutoffs:
            cutoff = self._cutoffs.get(parsed.source_stem)
            return cutoff is not None and parsed.day.isoformat() < cutoff
        if self._field == retention.SOURCE_FIELD:
            return parsed.source_stem == archive_key_stem(self._value)
        if self._source is not None and parsed.source_stem != archive_key_stem(self._source):
            return False
        if self._field == 'source_id':
            return parsed.item_stem == archive_key_stem(self._value)
        if self._field not in _BODY_FIELDS:
            return False
        message = self._message(key, version)
        source, item_id = str(message.get('source_platform') or ''), str(message.get('id') or '')
        candidate = {**item_key(scope, source, item_id), 'source_platform': source, 'source_id': item_id,
                     **{name: message[name] for name in ('author', 'csv_row_id', 'metadata') if name in message}}
        named = scope if workspaces.named(self._run) is not None else None
        return retention.erase_matches(candidate, self._field, self._value, self._source, named)

    def _message(self, key: str, version: str | None) -> Mapping[str, Any]:
        """The quarantined message at ``key`` (its ``version`` when the listing named one, else the current one);
        ``QuarantineUnreadable`` for anything else."""
        request: dict[str, Any] = {'Bucket': self._bucket, 'Key': key, **({'VersionId': version} if version else {})}
        try:
            body = self._s3.get_object(**request)['Body'].read(MAX_BODY_BYTES + 1)
        except ClientError as error:
            raise QuarantineUnreadable('a quarantined message could not be read') from error
        if len(body) > MAX_BODY_BYTES:
            raise QuarantineUnreadable('a quarantined message is larger than one message')
        try:
            envelope: object = json.loads(body)
        except ValueError as error:
            raise QuarantineUnreadable('a quarantined message is not JSON') from error
        message = envelope.get('message') if isinstance(envelope, Mapping) else None
        if not isinstance(message, Mapping):
            raise QuarantineUnreadable('a quarantined object holds no message')
        return message

    def _delete(self, scope: WorkspaceScope | None, key: str) -> None:
        """Every version of ``key``; an erasure first closes the workspace's exports (they hold a copy)."""
        if scope is not None and self._run.get('mode') == MODE_ERASE:
            exports.note_workspace(self._run, scope, self._aggregates)
        deleted = retention.delete_key_versions(self._s3, self._bucket, key)
        self._run['deleted_objects'] = int(self._run.get('deleted_objects') or 0) + deleted
