"""Which person fields an in-place change replaced (8.00.00, G95; TENETS.md D1, D5).

An erasure by ``author``, ``email`` or ``csv_row_id`` matches a feedback item as it is stored now
(shared/retention.py ``erase_filter``). A change that replaces one of those values in place keeps the item as it was
first (shared/silver_provenance.py ``keep_silver_version``), so the old value then lives only in a kept Silver version
under ``silver/{source}/{feedback_id}/``, which an erasure of the old value would not find through the item.

So the change also records, on the item, which of those fields it replaced: ``REPLACED_PEOPLE_FIELD``, a list of the
erasure fields' names (never a value: the names alone say where to look). An erasure by one of them reads the kept
versions of every item that lists it, and deletes each version whose item matches the erasure by the erasure's own
rule (jobs/retention/silver_history.py). The list only grows: a version keeps the old value whatever the item holds
later.

Today one writer replaces those fields in place: a confirmed CSV correction (shared/csv_updates.py), which rewrites a
row's ``author``, ``metadata`` (its ``email`` and ``submitter_email``) and ``csv_row_id``. No person's edit does (the
Data Explorer and the field edits change the enrichment and the text only, shared/feedback_field_edits.py), and a
source update refreshes an issue's text and attributes, never its author.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from shared.dynamo_values import text_or_none
from shared.source_policy import EMAIL_METADATA_FIELDS

__all__ = ['EMAIL_FIELDS', 'REPLACED_PEOPLE_FIELD', 'replaced_people_marker']

#: The item's attribute naming the person fields an in-place change replaced (the feedback catalogue's entry).
REPLACED_PEOPLE_FIELD: Final = 'replaced_person_fields'
#: Where an erasure by ``email`` looks inside ``metadata`` (shared/retention.py ``_EMAIL_PATHS``).
EMAIL_FIELDS: Final = EMAIL_METADATA_FIELDS
_PLAIN_FIELDS: Final = ('author', 'csv_row_id')


def _emails(metadata: object) -> set[str]:
    if not isinstance(metadata, Mapping):
        return set()
    return {address.strip().lower() for name in EMAIL_FIELDS if (address := text_or_none(metadata.get(name)))}


def _replaced(stored: Mapping[str, Any], fields: Mapping[str, Any]) -> set[str]:
    """The erasure fields whose stored value ``fields`` (the change's attributes, None = REMOVE) replaces or removes:
    a value the item held and will no longer hold."""
    found = {name for name in _PLAIN_FIELDS
             if name in fields and text_or_none(stored.get(name)) and text_or_none(fields[name]) != text_or_none(stored.get(name))}
    if 'metadata' in fields and _emails(stored.get('metadata')) - _emails(fields['metadata']):
        found.add('email')
    return found


def replaced_people_marker(stored: Mapping[str, Any], fields: Mapping[str, Any]) -> dict[str, list[str]]:
    """``{REPLACED_PEOPLE_FIELD: [...]}`` for an update of ``stored`` writing ``fields``: the fields it already lists and
    those this change replaces, sorted; ``{}`` when the change replaces none (the attribute is left as it is)."""
    replaced = _replaced(stored, fields)
    if not replaced:
        return {}
    listed = stored.get(REPLACED_PEOPLE_FIELD)
    before = {name for name in listed if isinstance(name, str)} if isinstance(listed, list | set | tuple) else set()
    return {REPLACED_PEOPLE_FIELD: sorted(before | replaced)}
