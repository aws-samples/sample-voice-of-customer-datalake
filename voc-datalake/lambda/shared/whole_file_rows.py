"""A whole file's records without the erased person's (8.00.00, G91; TENETS.md D5, the owner's decision of the K wave).

voc-retention rewrites a whole-file original an erasure reaches (a CSV / JSON upload, a paste's file, a form import's
original, an S3 import's original: jobs/retention/file_rewrite.py) as a new version holding every record but those of
the erased value. This module is the pure part: the bytes in, the bytes out and how many records it left out, or None
for a file it cannot judge (a kind it does not read, text that is not UTF-8, JSON that does not parse, a field it has
no rule for), which the run keeps listing for review as before.

A record is the file's unit of one review: a CSV data row (the header row is kept), a JSON object in the file's list
of records (the top-level list, or a list under ``items``, ``final_reviews``, ``reviews``, ``rows`` or ``records``),
a JSONL line. It is left out when it holds the erased value as a whole value, trimmed:

- an email in any cell, or any string at any depth of the object, compared case-insensitively (ingestion lower-cases
  addresses, and an address's shape is its own);
- an author, a source id or a CSV row id (8.00.00 review, D1) only in a column or top-level key that holds that field
  (``FIELD_COLUMNS``: the names a CSV upload auto-maps to it, shared/csv_columns.py, and the stored field's own),
  compared exactly. A rating of ``3`` or an assignee named like the author is never read as theirs; a file whose
  columns name the field otherwise (an explicit column map, a form's questions) leaves nothing out and stays listed.

Never a part of a value: an author ``Ann`` leaves ``Anna`` and a sentence naming Ann (TENETS.md D1: a record not
matched is kept as it was).
"""
from __future__ import annotations

import csv
import io
import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Final

from shared.csv_columns import AUTO_COLUMNS

__all__ = ['FIELD_COLUMNS', 'REWRITABLE_EXTENSIONS', 'without_rows']

#: The keys of a JSON file's object under which its records are listed (the uploads' and the paste file's shapes:
#: api/manual_import_handler.py ``_archive_json_file`` ``items``, the paste confirm's ``final_reviews``).
RECORD_LISTS: Final = ('items', 'final_reviews', 'reviews', 'rows', 'records')
_IDS: Final = frozenset({*AUTO_COLUMNS['id'], 'source_id', 'csv_row_id'})
#: The column or key names (``_column_name``'s form) each erasure field but email is matched in.
FIELD_COLUMNS: Final[dict[str, frozenset[str]]] = {
    'author': frozenset(AUTO_COLUMNS['author']), 'source_id': _IDS, 'csv_row_id': _IDS,
}
_EMAIL: Final = 'email'
_DELIMITERS: Final = ',;\t|'
_SNIFF_BYTES: Final = 4096
_UTF8_BOM: Final = '\ufeff'


@dataclass(frozen=True)
class _Rule:
    """How a record holds the value: ``matches`` a whole value, in any column (``columns`` None) or in those named."""

    matches: Callable[[str], bool]
    columns: frozenset[str] | None

    def reads(self, name: object) -> bool:
        return self.columns is None or (isinstance(name, str) and _column_name(name) in self.columns)

    def holds(self, record: object) -> bool:
        if self.columns is None:
            return _holds(record, self.matches)
        return isinstance(record, dict) and any(
            isinstance(value, str) and self.matches(value) for key, value in record.items() if self.reads(key))


def _column_name(name: str) -> str:
    """A header or key as ``FIELD_COLUMNS`` names it: trimmed, lower-cased, spaces and dashes as underscores."""
    return name.strip().removeprefix(_UTF8_BOM).casefold().replace(' ', '_').replace('-', '_')


def without_rows(body: bytes, extension: str, value: str, field: str) -> tuple[bytes, int] | None:
    """``(the file without the records holding value, how many it left out)``, or None when the file cannot be
    judged. A file it leaves nothing out of comes back as it was (its own bytes); an empty value matches nothing."""
    needle = value.strip()
    reader = _READERS.get(extension)
    rule = _rule(needle, field)
    if reader is None or rule is None:
        return None
    if not needle:
        return body, 0
    try:
        rewritten = reader(body.decode('utf-8'), rule)
    except (UnicodeDecodeError, csv.Error, json.JSONDecodeError):
        return None
    if rewritten is None:
        return None
    text, removed = rewritten
    return (text.encode('utf-8'), removed) if removed else (body, 0)


def _rule(needle: str, field: str) -> _Rule | None:
    if field == _EMAIL:
        folded = needle.casefold()
        return _Rule(lambda candidate: candidate.strip().casefold() == folded, None)
    columns = FIELD_COLUMNS.get(field)
    return None if columns is None else _Rule(lambda candidate: candidate.strip() == needle, columns)


def _csv(text: str, rule: _Rule) -> tuple[str, int]:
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
    read = [index for index, name in enumerate(header) if rule.reads(name)] if rule.columns is not None else None

    def holds(row: list[str]) -> bool:
        cells = row if read is None else [row[index] for index in read if index < len(row)]
        return any(rule.matches(cell) for cell in cells)

    kept = [row for row in data if not holds(row)]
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


def _jsonl(text: str, rule: _Rule) -> tuple[str, int]:
    """Each line a record; a line that does not parse is kept as it is (it names nobody the run can tell)."""
    kept: list[str] = []
    removed = 0
    for line in text.splitlines(keepends=True):
        try:
            record = json.loads(line) if line.strip() else None
        except json.JSONDecodeError:
            record = None
        if record is not None and rule.holds(record):
            removed += 1
        else:
            kept.append(line)
    return ''.join(kept), removed


def _filtered(records: list[Any], rule: _Rule) -> tuple[list[Any], int]:
    kept = [record for record in records if not (isinstance(record, dict) and rule.holds(record))]
    return kept, len(records) - len(kept)


def _json(text: str, rule: _Rule) -> tuple[str, int] | None:
    """The top-level list's records, or those of each ``RECORD_LISTS`` list of the top-level object; None for any
    other document. Raises ``JSONDecodeError`` for one that does not parse."""
    document = json.loads(text)
    if isinstance(document, list):
        kept, removed = _filtered(document, rule)
        return json.dumps(kept, ensure_ascii=False), removed
    if not isinstance(document, dict):
        return None
    removed = 0
    for name in RECORD_LISTS:
        records = document.get(name)
        if isinstance(records, list):
            document[name], left_out = _filtered(records, rule)
            removed += left_out
    return json.dumps(document, ensure_ascii=False), removed


_READERS: Final[dict[str, Callable[[str, _Rule], tuple[str, int] | None]]] = {
    '.csv': _csv, '.jsonl': _jsonl, '.json': _json,
}
#: The kinds of whole file a run rewrites (any other is listed for review, as before).
REWRITABLE_EXTENSIONS: Final = tuple(_READERS)
