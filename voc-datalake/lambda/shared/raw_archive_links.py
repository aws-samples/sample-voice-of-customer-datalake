"""The other date folders an item's raw copy was archived in (8.00.00, G94; TENETS.md D5): kept on the item, so an
erasure or a retention window deletes each with it.

An ingestor archives each fetched item under the day it read it (``raw/{source}/{y}/{m}/{d}/{stem}/{sha16}.json``,
shared/raw_versions.py), before the processor decides anything. An item received again on a later day (a scraper's
window that overlaps the last one, a redelivered webhook, an issue refreshed in place) is skipped or refreshed, and
the item's ``s3_raw_uri`` keeps naming its first folder: the later folder was named by nothing, so only a whole-source
erasure removed it.

Each such folder now joins the item's string set ``also_archived_on``, as the folder's place below the scope's raw
root without the stem (``{source}/{y}/{m}/{d}``, about 25 characters: the stem is the item's own, rebuilt from its
``source_id``), at most ``MAX_ARCHIVE_FOLDERS``. Only a per-item archive of the item itself counts: a key under the
raw root of the item's own scope, outside the whole-file folders, named after the item's ``source_id``
(``archive_folder``). shared/retention.py (``other_archive_folders``) deletes every version under each (and, for a
deployment item, the legacy
``{stem}.json`` there) with the item's own. Past the cap the folder is not recorded and the item says so,
``archived_more`` (True): its erasure lists its source's raw folder for review (jobs/retention/copies.py), so no
copy is kept unsaid. Items stored before 8.00.00 carry no folders: their later copies are reached by a whole-source
erasure only, as before.

A copy of the item archived under ANOTHER stem (8.00.00, ingestion-plugins-05: a Web Reviews review read by the other
method, or under its relayed key before the text prefix, skipped because its item is stored under one of its
``alias_ids``) has no item of its own: its folder joins the stored item's string set ``also_archived_as`` as
``{source}/{y}/{m}/{d}/{stem}`` (the copy's own stem: ``alias_archive_entry``, the same scope, whole-file and place
checks as ``archive_folder``), under the same cap and the same ``archived_more`` fallback, and its erasure deletes
every version under each (``other_archive_folders``).
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final, Literal

from botocore.exceptions import ClientError

from shared import retention
from shared.archive_keys import archive_key_stem
from shared.aws import is_conditional_check_failure, update_unless_condition_fails
from shared.raw_versions import parse_item_key, raw_root

__all__ = ['alias_archive_entry', 'link_alias_archive', 'link_archive']

#: The attributes are shared/retention.py's, which deletes what they name (``other_archive_folders``).
ALSO_ARCHIVED_ON: Final = retention.ALSO_ARCHIVED_ON
ARCHIVED_MORE: Final = retention.ARCHIVED_MORE
ALSO_ARCHIVED_AS: Final = retention.ALSO_ARCHIVED_AS
#: At most this many other folders on one item, in each set (about 2.5 KB, and 10 KB of ``also_archived_as``'s longer
#: entries): a source fetched daily for months reaches it.
MAX_ARCHIVE_FOLDERS: Final = 100
Outcome = Literal['linked', 'already', 'gone', 'past_the_cap', 'not_linkable']


def archive_folder(item: Mapping[str, Any], uri: object, bucket: str, source_id: object) -> str | None:
    """``{source}/{y}/{m}/{d}`` of ``uri`` when it is a per-item archive of ``source_id`` under the raw root of
    ``item``'s own scope (``item``: any mapping holding the item's ``pk``) outside the whole-file folders, else None."""
    key = retention.uri_key(uri, bucket)
    if key is None or not isinstance(source_id, str) or not source_id or retention.is_upload_file(item, key):
        return None
    archive = parse_item_key(key)
    stem = archive_key_stem(source_id)
    root = raw_root(retention.item_scope(item))
    if archive is None or archive.stem != stem or not archive.folder.startswith(root):
        return None
    place = archive.folder.removeprefix(root).removesuffix(f'/{stem}/')
    return place if retention.is_archive_place(place) else None


def alias_archive_entry(item: Mapping[str, Any], uri: object, bucket: str, record_id: object) -> str | None:
    """``{source}/{y}/{m}/{d}/{stem}`` of ``uri`` when it is a per-item archive of ``record_id`` (the skipped copy's
    own id, ``stem`` its ``archive_key_stem``) under the raw root of ``item``'s own scope outside the whole-file
    folders (``archive_folder``'s checks), else None."""
    place = archive_folder(item, uri, bucket, record_id)
    return None if place is None else f'{place}/{archive_key_stem(record_id)}'


def link_archive(view: Any, uri: object, key: dict[str, str], bucket: str, source_id: object) -> Outcome:
    """``uri``'s folder joins the stored item's (``key``, in ``view``: its scope's table view) ``also_archived_on``:
    one conditional ``ADD`` (the item there, the folder not in it, the set under the cap), never creating the item. A
    refusal because the set is full marks the item ``archived_more`` instead (a second conditional write, once).
    Any other failure raises."""
    place = archive_folder(key, uri, bucket, source_id)
    return 'not_linkable' if place is None else _link(view, key, ALSO_ARCHIVED_ON, place)


def link_alias_archive(view: Any, uri: object, key: dict[str, str], bucket: str, record_id: object) -> Outcome:
    """``link_archive`` of a copy archived under its own stem ``record_id``, skipped because its item is stored at
    ``key`` under another id: ``alias_archive_entry`` joins the item's ``also_archived_as``, the same one conditional
    write, the same cap and ``archived_more``. Any other failure raises."""
    entry = alias_archive_entry(key, uri, bucket, record_id)
    return 'not_linkable' if entry is None else _link(view, key, ALSO_ARCHIVED_AS, entry)


def _link(view: Any, key: dict[str, str], attribute: str, entry: str) -> Outcome:
    try:
        view.update_item(key, UpdateExpression='ADD #f :p',
                         ConditionExpression=('attribute_exists(pk) AND (attribute_not_exists(#f) OR '
                                              '(size(#f) < :cap AND NOT contains(#f, :one)))'),
                         ExpressionAttributeNames={'#f': attribute},
                         ExpressionAttributeValues={':p': {entry}, ':one': entry, ':cap': MAX_ARCHIVE_FOLDERS},
                         ReturnValuesOnConditionCheckFailure='ALL_OLD')
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
        old = error.response.get('Item')
        if not old:
            return 'gone'
        if not _full_without(old, attribute, entry):
            return 'already'
    else:
        return 'linked'
    return _mark_more(view, key, attribute, entry)


def _full_without(old: Mapping[str, Any], attribute: str, entry: str) -> bool:
    """Whether a refused write was refused for the cap: the set (DynamoDB's own format) is full without ``entry``
    and the item is not marked yet."""
    folders = old.get(attribute)
    members = folders.get('SS') if isinstance(folders, Mapping) else None
    return (isinstance(members, list) and len(members) >= MAX_ARCHIVE_FOLDERS and entry not in members
            and ARCHIVED_MORE not in old)


def _mark_more(view: Any, key: dict[str, str], attribute: str, entry: str) -> Outcome:
    marked = update_unless_condition_fails(
        view, key, UpdateExpression='SET #more = :yes',
        ConditionExpression=('attribute_exists(pk) AND size(#f) >= :cap AND NOT contains(#f, :one) '
                             'AND attribute_not_exists(#more)'),
        ExpressionAttributeNames={'#f': attribute, '#more': ARCHIVED_MORE},
        ExpressionAttributeValues={':yes': True, ':one': entry, ':cap': MAX_ARCHIVE_FOLDERS})
    return 'past_the_cap' if marked else 'already'
