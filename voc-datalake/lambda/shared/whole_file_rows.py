"""A whole file's records without the erased person's (8.01.00, G91; TENETS.md D5, the owner's decision of the K wave).

voc-retention rewrites a whole-file original an erasure reaches (a CSV / JSON upload, a paste's file, a form import's
original, an S3 import's original: jobs/retention/file_rewrite.py) as a new version holding every record but those of
the erased value. This module is the pure part: the bytes in, the bytes out and how many records it left out, or None
for a file it cannot judge (a kind it does not read, text that is not UTF-8, JSON that does not parse), which the run
keeps listing for review as before.

A record is the file's unit of one review: a CSV data row (the header row is kept), a JSON object in the file's list
of records (the top-level list, or a list under ``items``, ``final_reviews``, ``reviews``, ``rows`` or ``records``),
a JSONL line. It is left out when it holds the erased value as a whole value: a CSV cell, or any string at any depth
of the object, trimmed, compared case-insensitively for an email (ingestion lower-cases addresses) and exactly for
an author, a source id or a CSV row id. Never a part of a value: an author ``Ann`` leaves ``Anna`` and a sentence
naming Ann (TENETS.md D1: a record not matched is kept as it was).
"""
from __future__ import annotations

import csv
import io
import json
from collections.abc import Callable
from typing import Any, Final

__all__ = ['REWRITABLE_EXTENSIONS', 'without_rows']

#: The keys of a JSON file's object under which its records are listed (the uploads' and the paste file's shapes:
#: api/manual_import_handler.py ``_archive_json_file`` ``items``, the paste confirm's ``final_reviews``).
RECORD_LISTS: Final = ('items', 'final_reviews', 'reviews', 'rows', 'records')
_DELIMITERS: Final = ',;\t|'
_SNIFF_BYTES: Final = 4096
_UTF8_BOM: Final = '\ufeff'


def without_rows(body: bytes, extension: str, value: str, field: str) -> tuple[bytes, int] | None:
    """``(the file without the records holding value, how many it left out)``, or None when the file cannot be
    judged. A file it leaves nothing out of comes back as it was (its own bytes); an empty value matches nothing."""
    needle = value.strip()
    reader = _READERS.get(extension)
    if reader is None:
        return None
    if not needle:
        return body, 0
    try:
        rewritten = reader(body.decode('utf-8'), _matcher(needle, field))
    except (UnicodeDecodeError, csv.Error, json.JSONDecodeError):
        return None
    if rewritten is None:
        return None
    text, removed = rewritten
    return (text.encode('utf-8'), removed) if removed else (body, 0)


def _matcher(needle: str, field: str) -> Callable[[str], bool]:
    if field == 'email':
        folded = needle.casefold()
        return lambda candidate: candidate.strip().casefold() == folded
    return lambda candidate: candidate.strip() == needle


def _csv(text: str, matches: Callable[[str], bool]) -> tuple[str, int]:
    bom = _UTF8_BOM if text.startswith(_UTF8_BOM) else ''
    text = text.removeprefix(_UTF8_BOM)
    try:
        delimiter = csv.Sniffer().sniff(text[:_SNIFF_BYTES], delimiters=_DELIMITERS).delimiter
    except csv.Error:
        delimiter = ','
    newline = '\r\n' if '\r\n' in text else '\n'
    rows = list(csv.reader(io.StringIO(text, newline=''), delimiter=delimiter))
    if not rows:
        return text, 0
    header, data = rows[0], rows[1:]
    kept = [row for row in data if not any(matches(cell) for cell in row)]
    out = io.StringIO(newline='')
    writer = csv.writer(out, delimiter=delimiter, lineterminator=newline)
    writer.writerow(header)
    writer.writerows(kept)
    return bom + out.getvalue(), len(data) - len(kept)


def _holds(value: Any, matches: Callable[[str], bool]) -> bool:
    """Whether any string at any depth of ``value`` matches."""
    if isinstance(value, str):
        return matches(value)
    if isinstance(value, dict):
        return any(_holds(item, matches) for item in value.values())
    if isinstance(value, list):
        return any(_holds(item, matches) for item in value)
    return False


def _jsonl(text: str, matches: Callable[[str], bool]) -> tuple[str, int]:
    """Each line a record; a line that does not parse is kept as it is (it names nobody the run can tell)."""
    kept: list[str] = []
    removed = 0
    for line in text.splitlines(keepends=True):
        try:
            record = json.loads(line) if line.strip() else None
        except json.JSONDecodeError:
            record = None
        if record is not None and _holds(record, matches):
            removed += 1
        else:
            kept.append(line)
    return ''.join(kept), removed


def _filtered(records: list[Any], matches: Callable[[str], bool]) -> tuple[list[Any], int]:
    kept = [record for record in records if not (isinstance(record, dict) and _holds(record, matches))]
    return kept, len(records) - len(kept)


def _json(text: str, matches: Callable[[str], bool]) -> tuple[str, int] | None:
    """The top-level list's records, or those of each ``RECORD_LISTS`` list of the top-level object; None for any
    other document. Raises ``JSONDecodeError`` for one that does not parse."""
    document = json.loads(text)
    if isinstance(document, list):
        kept, removed = _filtered(document, matches)
        return json.dumps(kept, ensure_ascii=False), removed
    if not isinstance(document, dict):
        return None
    removed = 0
    for name in RECORD_LISTS:
        records = document.get(name)
        if isinstance(records, list):
            document[name], left_out = _filtered(records, matches)
            removed += left_out
    return json.dumps(document, ensure_ascii=False), removed


_READERS: Final[dict[str, Callable[[str, Callable[[str], bool]], tuple[str, int] | None]]] = {
    '.csv': _csv, '.jsonl': _jsonl, '.json': _json,
}
#: The kinds of whole file a run rewrites (any other is listed for review, as before).
REWRITABLE_EXTENSIONS: Final = tuple(_READERS)
