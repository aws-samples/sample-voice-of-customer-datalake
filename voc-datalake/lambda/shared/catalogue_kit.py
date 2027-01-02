"""What one dataset's catalogue entry is (8.00.00, G140; TENETS.md D7; docs/data-catalogue.md).

A dataset beside the processed feedback item (shared/feedback_catalogue.py) is described by one module of entries:
shared/catalogue_projects.py (a project's ``META`` row), shared/catalogue_documents.py (a project's document rows)
and shared/catalogue_aggregates.py (the Gold ``METRIC#`` rows). shared/data_catalogue.py serves them in the
feedback catalogue's shape and writes their tables in docs/data-catalogue.md and the dev mock's copy.
"""
from __future__ import annotations

import re
import sys
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final, Protocol

from shared.feedback_catalogue_fields import FieldType, PiiClass

__all__ = ['NOT_APPLICABLE', 'Dataset', 'DatasetField', 'elsewhere', 'field']

#: The served catalogue's ``under_redact`` / ``under_summary_only`` of every field of these datasets: no source's
#: PII policy runs on them (shared/data_catalogue.py names why in ``policy_effects``).
NOT_APPLICABLE: Final = 'not_applicable'


@dataclass(frozen=True)
class DatasetField:
    """One stored attribute: its type, the steps that set it, what it means, its PII class, whether every row has
    it, whether it is a table or index key, and its allowed values (read from the code that enforces them)."""

    name: str
    type: FieldType
    steps: tuple[str, ...]
    meaning: str
    pii: PiiClass = 'none'
    always: bool = False
    key: bool = False
    values: tuple[str, ...] = ()


class DescribedField(Protocol):
    """What a catalogue entry is built from (``DatasetField`` here, the feedback item's ``CatalogueField``)."""

    @property
    def name(self) -> str: ...
    @property
    def type(self) -> FieldType: ...
    @property
    def steps(self) -> tuple[str, ...]: ...
    @property
    def meaning(self) -> str: ...
    @property
    def pii(self) -> PiiClass: ...
    @property
    def always(self) -> bool: ...
    @property
    def key(self) -> bool: ...


def described_entry(field: DescribedField, under_redact: str, under_summary_only: str) -> dict[str, Any]:
    """The catalogue entry every dataset's attribute has: what it is, who sets it, its PII class and what a source
    policy's ``redact`` and ``summary_only`` do to it (a dataset's own keys are added by its caller)."""
    return {'name': field.name, 'type': field.type, 'meaning': field.meaning, 'set_by': list(field.steps),
            'always_present': field.always, 'key': field.key, 'pii': field.pii, 'under_redact': under_redact,
            'under_summary_only': under_summary_only}


def field(name: str, type_: FieldType, steps: tuple[str, ...], meaning: str, *, pii: PiiClass = 'none',
          always: bool = False, key: bool = False, values: tuple[str, ...] = ()) -> DatasetField:
    return DatasetField(name, type_, steps, meaning, pii, always, key, values)


def elsewhere(partitions: Mapping[str, str]) -> str:
    """The end of a ``pk`` meaning naming the partitions of the same prefix that live in another table (a family's
    ``ELSEWHERE``), or nothing when there are none."""
    if not partitions:
        return ''
    return '; in another table: ' + ', '.join(f'`{pk}` ({table})' for pk, table in partitions.items())


@dataclass(frozen=True)
class Dataset:
    """A dataset: its table, the steps that write it (in order) and its attributes (in table order)."""

    name: str
    table: str
    steps: Mapping[str, str]
    fields: tuple[DatasetField, ...]


def write_marked_sections(doc_path: Path, sections: Iterable[tuple[str, str, str, str]], mock_path: Path,
                          mock: str) -> int:
    """A catalogue's generator run as a script: each ``(start marker, end marker, body, what)`` section of the doc
    rewritten between its markers, then the dev mock's JSON written; 1 (and nothing written) when a section's markers
    are missing (``what`` names it in the message), else 0."""
    doc = doc_path.read_text(encoding='utf-8')
    for start, end, body, what in sections:
        match = re.compile(f'{re.escape(start)}\n(.*?)\n?{re.escape(end)}', re.DOTALL).search(doc)
        if match is None:
            sys.stderr.write(f'{doc_path}: {what} markers were not found\n')
            return 1
        doc = doc[:match.start()] + f'{start}\n{body}\n{end}' + doc[match.end():]
    doc_path.write_text(doc, encoding='utf-8')
    mock_path.write_text(mock, encoding='utf-8')
    return 0
