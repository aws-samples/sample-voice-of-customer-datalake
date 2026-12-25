"""The whole files an item was also in (follow-up d, TENETS.md D5): kept on the item, so an erasure lists each.

An item's ``s3_raw_uri`` names one file (``shared/ingest_archive.py`` ``stamp_file_archive``). Two paths left another
file that held the same row named by no item, so an erasure of that item never listed it:

- a re-upload of the row: the processor finds the item stored and skips it (``processor/handler.py``
  ``_handled_as_existing``), and the new file's URI was dropped with the record;
- a CSV correction: ``shared/csv_updates.py`` moves ``s3_raw_uri`` to the newer file, and the earlier one was lost.

Each such file's URI now joins the item's string set ``also_in_files``, at most ``MAX_SET_MEMBERS``
(``shared/source_updates.py``). Only a CSV / JSON upload or a form import's original below the item's own scope's raw
root is linked (``retention.is_upload_file``): any other URI names no upload of that scope. Erasure lists every linked
key (``linked_keys``) and never deletes one for it. Items stored before this release carry no links.

Past the cap the file is not recorded, and the item says so: ``linked_files_more`` (True) is set by the write that
found the set full. An erasure of such an item lists its scope's upload folders for review
(``retention.upload_folders``) besides the files it names, so the file it could not record is still within what the
review covers: never a file kept and not said.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from shared import retention
from shared.source_updates import MAX_SET_MEMBERS, ItemUpdate

ALSO_IN_FILES: Final = 'also_in_files'
LINKED_FILES_MORE: Final = 'linked_files_more'


def linkable(item: Mapping[str, Any], uri: object, bucket: str) -> bool:
    """Whether ``uri`` is an upload file of ``item``'s own scope (``item``: any mapping holding the item's ``pk``)."""
    key = retention.uri_key(uri, bucket)
    return key is not None and retention.is_upload_file(item, key)


def link_kwargs(uri: str) -> dict[str, Any]:
    """``update_item`` kwargs (no ``Key``: the caller's table view takes it) linking ``uri`` to a stored item without
    reading it first: one conditional write, the item there, ``uri`` neither its ``s3_raw_uri`` nor linked already,
    and the set under the cap. A ConditionalCheckFailed means nothing to add (or the cap reached). The caller checks
    ``linkable`` first."""
    return {
        'UpdateExpression': 'ADD #files :uris',
        'ConditionExpression': ('attribute_exists(pk) AND (attribute_not_exists(s3_raw_uri) OR s3_raw_uri <> :uri) '
                                'AND (attribute_not_exists(#files) OR (size(#files) < :cap AND NOT contains(#files, :uri)))'),
        'ExpressionAttributeNames': {'#files': ALSO_IN_FILES},
        'ExpressionAttributeValues': {':uris': {uri}, ':uri': uri, ':cap': MAX_SET_MEMBERS},
    }


def more_kwargs(uri: str) -> dict[str, Any]:
    """``update_item`` kwargs (no ``Key``) for the write after a refused ``link_kwargs``: ``linked_files_more`` set
    only when the refusal was the cap (the set full, ``uri`` neither in it nor the item's own file), once."""
    return {
        'UpdateExpression': 'SET #more = :yes',
        'ConditionExpression': ('attribute_exists(pk) AND (attribute_not_exists(s3_raw_uri) OR s3_raw_uri <> :uri) '
                                'AND size(#files) >= :cap AND NOT contains(#files, :uri) AND attribute_not_exists(#more)'),
        'ExpressionAttributeNames': {'#files': ALSO_IN_FILES, '#more': LINKED_FILES_MORE},
        'ExpressionAttributeValues': {':yes': True, ':uri': uri, ':cap': MAX_SET_MEMBERS},
    }


def refused_for_the_cap(old: object, uri: str) -> bool:
    """Whether a refused ``link_kwargs`` write was refused for the cap: the item as it was (the condition failure's
    ``ALL_OLD``, DynamoDB's own attribute format) holds a full ``also_in_files`` without ``uri``, ``uri`` is not its
    own file, and it is not marked already. False for no item (it was not there) or anything else."""
    if not isinstance(old, Mapping):
        return False
    files = old.get(ALSO_IN_FILES)
    own = old.get('s3_raw_uri')
    members = files.get('SS') if isinstance(files, Mapping) else None
    marked = LINKED_FILES_MORE in old
    if not isinstance(members, list) or marked or (isinstance(own, Mapping) and own.get('S') == uri):
        return False
    return len(members) >= MAX_SET_MEMBERS and uri not in members


def upload_folders(item: Mapping[str, Any]) -> list[str]:
    """The upload folders an erasure lists for an item marked ``linked_files_more`` (``retention.upload_folders``)."""
    return retention.upload_folders(item)


def keep_earlier_file(update: ItemUpdate, stored: Mapping[str, Any], new_uri: object, bucket: str) -> None:
    """In a CSV correction's update (``update``, of ``stored``): the stored ``s3_raw_uri`` joins ``also_in_files``
    when the correction moves it to another file and it is an upload file of the item's scope; nothing otherwise (a
    correction bringing no file of its own, its archive write failed, keeps ``s3_raw_uri`` as it is).
    With the stored set full, ``linked_files_more`` is set instead in the same update, so a full set never refuses the
    correction itself (only a concurrent link landing between the read and this write can, and the correction's retry
    reads it again)."""
    earlier = stored.get('s3_raw_uri')
    linked = stored.get(ALSO_IN_FILES) or set()
    if (not isinstance(earlier, str) or not isinstance(new_uri, str) or earlier == new_uri or earlier in linked
            or not linkable(stored, earlier, bucket)):
        return
    if len(linked) >= MAX_SET_MEMBERS:
        update.assign({LINKED_FILES_MORE: True})
        return
    update.add_to_set(ALSO_IN_FILES, [earlier])


def linked_keys(item: Mapping[str, Any], bucket: str) -> list[str]:
    """The object keys of the item's linked files, sorted, each once; a URI of another bucket left out."""
    links = item.get(ALSO_IN_FILES) or ()
    keys = {retention.uri_key(uri, bucket) for uri in links if isinstance(uri, str)}
    return sorted(key for key in keys if key is not None)
