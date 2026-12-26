"""What a reader who does not manage a feedback form sees of its responses' personal data (8.00.00, W7e).

A form's Results, Report, Compare and Responses (JSON and CSV) read its responses as results rows
(shared/forms_v2_results.py ``ResultRow``) through the caller's category and source access, as every feedback read
does. The owner's guard of 8.00.00 (TENETS.md tenet 6) adds the source's PII policy for the readers who only read: a
workspace's viewers, and outside a workspace whoever is neither one of the deployment's admins nor the form's creator
(lambda/api/feedback_form_handler.py ``_manages_form``). Where the scope's ``feedback_form`` source profile does not
allow personal data (``redact`` or ``summary_only``; a workspace's default redacts, shared/source_profiles.py), such a
reader gets:

- every contact_info answer (``{name?, email?, phone?, company?}``) with each field's value ``WITHHELD``, so the
  answer still counts as answered (Results' ``contacts``) but names no one: a real response's were redacted at
  ingest by the same policy, a test response's never were (test responses are kept as answered, shared/
  form_test_responses.py);
- a test response's other text answers and hidden values through the policy's pattern pass (shared/pii_redaction.py
  ``redact_text`` with no language: the patterns only, no model call on a read), as a real response's text was at
  ingest. A real response's stored answers are left as the policy stored them.

Editors, admins and the form's creator read the responses as stored, as before. Nothing here writes.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import Any, Final, TypeGuard

from shared.forms_v2 import CONTACT_FIELDS
from shared.forms_v2_results import ResultRow
from shared.pii_redaction import redact_text
from shared.source_profiles import PII_ALLOW

__all__ = ['WITHHELD', 'hides_contacts', 'is_contact_answer', 'reader_rows']

#: What a withheld contact field reads as (shared/pii_redaction.py withholds a text it cannot judge the same way).
WITHHELD: Final = '[withheld]'


def is_contact_answer(answer: object) -> TypeGuard[Mapping[str, Any]]:
    """A contact_info answer, ``{name?, email?, phone?, company?}``: no other question type's answer has that shape (a
    choice is ``{code}`` or ``{codes}`` with ``other``, a matrix ``{rows}``, the rest a text, a number or true)."""
    return isinstance(answer, Mapping) and bool(answer) and set(answer) <= set(CONTACT_FIELDS)


def hides_contacts(profile: Mapping[str, Any]) -> bool:
    """Whether ``profile`` (the scope's ``feedback_form`` source profile) keeps personal data from a reader: any PII
    policy but ``allow``. An unknown value hides (fails closed)."""
    return profile.get('pii') != PII_ALLOW


def _patterns_only(value: object) -> object:
    """``value`` with every string through the pattern pass, recursing into maps and lists."""
    if isinstance(value, str):
        return redact_text(value).text
    if isinstance(value, Mapping):
        return _patterns_only_map(value)
    if isinstance(value, list | tuple):
        return [_patterns_only(item) for item in value]
    return value


def _patterns_only_map(values: Mapping[str, Any]) -> dict[str, Any]:
    return {key: _patterns_only(item) for key, item in values.items()}


def _reader_answer(answer: object, *, test: bool) -> object:
    if is_contact_answer(answer):
        return dict.fromkeys(answer, WITHHELD)
    return _patterns_only(answer) if test else answer


def _reader_row(row: ResultRow) -> ResultRow:
    answers = {qid: _reader_answer(answer, test=row.is_test) for qid, answer in row.answers.items()}
    return replace(row, answers=answers, hidden=_patterns_only_map(row.hidden) if row.is_test else row.hidden)


def reader_rows(rows: list[ResultRow], *, hide: bool) -> list[ResultRow]:
    """``rows`` as a reader who does not manage the form sees them when ``hide`` (``hides_contacts`` of the scope's
    profile, for such a reader); unchanged otherwise."""
    return [_reader_row(row) for row in rows] if hide else rows
