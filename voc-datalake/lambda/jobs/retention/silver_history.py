"""voc-retention: an erasure reaches a value kept only in an item's Silver history (8.00.00, G95; TENETS.md D1, D5).

A field erasure (by ``author``, ``email`` or ``csv_row_id``) matches items as they are stored now. An item whose value
a CSV correction replaced keeps the old value only in the Silver version kept before that change
(``silver/{source}/{feedback_id}/``, a workspace's under ``ws/{ws}/``; shared/silver_provenance.py), and the item names
the field it replaced (shared/silver_people.py ``REPLACED_PEOPLE_FIELD``). The items phase reads those items too
(``candidates``: the same scope and source as the erasure's own filter, an item that lists the erasure's field) beside
its matches, and for each such item that no longer matches (``split``: a match is erased whole, its history with it,
by copies.py) reads its kept versions (``ListObjectVersions`` of its own folder, a ``GetObject`` of each version file),
and deletes every version of each file whose kept item matches the erasure by its own rule (shared/retention.py
``erase_matches``, the Scan filter's twin), after a tombstone of that file (``AUDIT#tombstone#{source}`` /
``[{ws}#]{feedback_id}#silver#{file}``: the job, its legal basis, never content). The item itself stays: it is now
another person's (or nobody's) value, and the other versions in its folder stay. Each file deleted counts in
``silver_versions_erased`` (and its versions in ``deleted_objects``).

A workspace's own job reads its own items' folders only (its candidates are its own rows); the deployment's erasure by
``author`` or ``csv_row_id`` its own items' (and the migrating default's copies'), by ``email`` every workspace's too,
as for the items themselves. Load: one Scan page (or, in a workspace's job, the index walk's page) as before, then per
candidate one ``ListObjectVersions`` page and one ``GetObject`` per kept version; an item lists its field only once a
correction replaced it, so few items are candidates. IAM: ``s3:GetObject`` on the Silver history's prefixes only
(lib/stacks/retention-worker.ts ``ReadSilverHistory``); the listing and the deletes are the raw deletes' grants.
"""
from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final

from boto3.dynamodb.conditions import Attr, ConditionBase
from botocore.exceptions import ClientError

from jobs.retention import workspaces
from jobs.retention.copies import tombstone_record
from jobs.retention.runs import MODE_ERASE
from shared import retention
from shared.silver_people import REPLACED_PEOPLE_FIELD
from shared.silver_provenance import silver_item_prefix
from shared.timestamps import now_iso
from shared.ws_repo import WORKSPACE_KEY_PREFIX, WorkspaceScope

__all__ = ['FIELDS', 'SILVER_COUNTER', 'SilverHistory', 'SilverVersionsNotDeleted', 'for_run', 'kept_body',
           'versions_by_key']

#: The erasure fields an in-place change can replace (shared/silver_people.py): a ``source_id`` never changes.
FIELDS: Final = frozenset({'author', 'email', 'csv_row_id'})
#: The kept Silver files the erasure deleted (shared/retention.py ``ERASURE_OPTIONAL_COUNTERS``).
SILVER_COUNTER: Final = retention.SILVER_VERSIONS_COUNTER
#: A version file of a kept history is small (one item): anything larger is no version this platform kept, left unread.
MAX_VERSION_BYTES: Final = 1024 * 1024
_FEEDBACK_SK_PREFIX: Final = retention.FEEDBACK_SK_PREFIX


class SilverVersionsNotDeleted(RuntimeError):
    """S3 refused to delete a matched kept version: the job fails, named (a rerun finishes)."""


@dataclass
class SilverHistory:
    """One erasure's reach into its candidates' kept versions (the module docstring)."""

    run: dict[str, Any]
    s3: Any
    bucket: str
    aggregates: Any
    field: str
    value: str
    source: str | None
    scope: WorkspaceScope | None
    copy: WorkspaceScope | None = None

    def candidates(self) -> ConditionBase:
        """The Scan's (or index's) extra rows: an item that names the erasure's field as replaced, in the erasure's
        scope (a named workspace's own items; the deployment's, every workspace's too for an erasure by email, and
        the migrating default's copies) and source."""
        condition = Attr('sk').begins_with(_FEEDBACK_SK_PREFIX) & Attr(REPLACED_PEOPLE_FIELD).contains(self.field)
        if self.scope is not None:
            condition = condition & Attr('pk').begins_with(self.scope.prefix)
        elif not retention.reaches_workspaces(self.field):
            own = ~Attr('pk').begins_with(WORKSPACE_KEY_PREFIX)
            if self.copy is not None:
                own = own | Attr('pk').begins_with(self.copy.prefix)
            condition = condition & own
        return condition & Attr('source_platform').eq(self.source) if self.source else condition

    def _matches(self, item: Mapping[str, Any]) -> bool:
        return retention.erase_matches(item, self.field, self.value, self.source, self.scope, self.copy)

    def is_candidate(self, item: Mapping[str, Any]) -> bool:
        """Whether ``item`` lists the erasure's field as replaced and does not match the erasure itself."""
        listed = item.get(REPLACED_PEOPLE_FIELD)
        return isinstance(listed, list | set | tuple) and self.field in listed and not self._matches(item)

    def split(self, page: dict) -> dict:
        """``page`` with its matches alone, each candidate's kept versions erased first (``erase_versions``)."""
        items = page.get('Items', [])
        kept = []
        for item in items:
            if self._matches(item):
                kept.append(item)
            elif self.is_candidate(item):
                self.erase_versions(item)
        return {**page, 'Items': kept}

    def erase_versions(self, item: Mapping[str, Any]) -> None:
        """Delete every version of each kept file of ``item`` whose kept item matches the erasure, each tombstoned
        first."""
        scope = retention.item_scope(item)
        prefix = silver_item_prefix(item, scope)
        if prefix is None or not self.bucket:
            return
        for key, versions in versions_by_key(self.s3, self.bucket, prefix).items():
            kept = _kept_item(self.s3, self.bucket, key)
            if kept is None or not self._matches(kept):
                continue
            self._tombstone(item, key, scope)
            answer = self.s3.delete_objects(Bucket=self.bucket, Delete={
                'Objects': [{'Key': key, 'VersionId': version} for version in versions], 'Quiet': True})
            if answer.get('Errors'):
                # Never counted as erased: the job fails, named, and a rerun deletes what is left (idempotent).
                raise SilverVersionsNotDeleted('a kept Silver version could not be deleted')
            self.run['deleted_objects'] = int(self.run.get('deleted_objects') or 0) + len(versions)
            workspaces.count(self.run, SILVER_COUNTER)

    def _tombstone(self, item: Mapping[str, Any], key: str, scope: WorkspaceScope | None) -> None:
        source = str(item.get('source_platform') or 'unknown')
        file_name = key.rsplit('/', 1)[-1].removesuffix('.json')
        record = tombstone_record(self.run, source, f"{item.get('feedback_id')}#silver#{file_name}",
                                  retention.STORE_FEEDBACK, now_iso(), scope)
        self.aggregates.put_item(Item={**record, 'feedback_id': str(item.get('feedback_id') or '')})


def for_run(run: Mapping[str, Any], value: str, s3: Any, bucket: str, aggregates: Any, scope: WorkspaceScope | None,
            copy: WorkspaceScope | None) -> SilverHistory | None:
    """The run's reach into the Silver history: an erasure by a field a correction can replace, else None (a retention
    window, a whole source and a source id erase whole items, histories included)."""
    field = run.get('field')
    if run.get('mode') != MODE_ERASE or field not in FIELDS or not value:
        return None
    source = run.get('source') if isinstance(run.get('source'), str) and run.get('source') else None
    return SilverHistory(run, s3, bucket, aggregates, str(field), value, source, scope, copy)


def versions_by_key(s3: Any, bucket: str, prefix: str) -> dict[str, list[str]]:
    """Every version id (data and delete markers) of each key under ``prefix``, by key."""
    found: dict[str, list[str]] = {}
    marker: dict[str, str] = {}
    while True:
        page = s3.list_object_versions(Bucket=bucket, Prefix=prefix, **marker)
        for entry in [*page.get('Versions', []), *page.get('DeleteMarkers', [])]:
            found.setdefault(str(entry['Key']), []).append(str(entry['VersionId']))
        if not page.get('IsTruncated'):
            return found
        marker = {'KeyMarker': page['NextKeyMarker'], 'VersionIdMarker': page['NextVersionIdMarker']}


def kept_body(s3: Any, bucket: str, key: str) -> Mapping[str, Any] | None:
    """A kept version file's decoded body, or None when the file is gone, too large or not one (a file over
    ``MAX_VERSION_BYTES`` is no version this platform kept)."""
    try:
        response = s3.get_object(Bucket=bucket, Key=key)
    except ClientError as error:
        # Gone meanwhile (its folder deleted with its item): nothing to judge. A refused read fails the job.
        if error.response.get('Error', {}).get('Code') in ('NoSuchKey', '404'):
            return None
        raise
    if int(response.get('ContentLength') or 0) > MAX_VERSION_BYTES:
        return None
    try:
        body = json.loads(response['Body'].read())
    except ValueError:
        return None
    return body if isinstance(body, Mapping) else None


def _kept_item(s3: Any, bucket: str, key: str) -> Mapping[str, Any] | None:
    """The item a kept version file holds (its ``item``), or None (``kept_body``)."""
    body = kept_body(s3, bucket, key)
    kept = body.get('item') if body is not None else None
    return kept if isinstance(kept, Mapping) else None
