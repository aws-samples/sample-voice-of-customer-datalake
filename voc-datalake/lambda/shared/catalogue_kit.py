"""What one dataset's catalogue entry is (8.00.00, G140; TENETS.md D7; docs/data-catalogue.md).

A dataset beside the processed feedback item (shared/feedback_catalogue.py) is described by one module of entries:
shared/catalogue_projects.py (a project's ``META`` row), shared/catalogue_documents.py (a project's document rows)
and shared/catalogue_aggregates.py (the Gold ``METRIC#`` rows). shared/data_catalogue.py serves them in the
feedback catalogue's shape and writes their tables in docs/data-catalogue.md and the dev mock's copy.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final

from shared.feedback_catalogue_fields import FieldType, PiiClass

__all__ = ['NOT_APPLICABLE', 'Dataset', 'DatasetField', 'field']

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


def field(name: str, type_: FieldType, steps: tuple[str, ...], meaning: str, *, pii: PiiClass = 'none',
          always: bool = False, key: bool = False, values: tuple[str, ...] = ()) -> DatasetField:
    return DatasetField(name, type_, steps, meaning, pii, always, key, values)


@dataclass(frozen=True)
class Dataset:
    """A dataset: its table, the steps that write it (in order) and its attributes (in table order)."""

    name: str
    table: str
    steps: Mapping[str, str]
    fields: tuple[DatasetField, ...]
