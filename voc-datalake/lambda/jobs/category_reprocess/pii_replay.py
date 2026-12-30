"""A raw replay under the source's current PII policy, in the stricter direction only (8.00.00, G135; TENETS.md D3,
tenet 6 over D1).

A raw replay (``mode: raw``, handler.py ``_recategorise``) re-runs the processor's enrichment on a review's input: the
archived raw item when it links one, else its stored text. The policy it runs under is the STRICTER of two
(shared/source_profiles.py ``PII_POLICIES``' order: allow, redact, summary_only):

- the review's own ``pii_policy`` (the policy it was stored under; absent = ``allow``, as the processor stores an allow
  review untagged), and
- its source's policy today, in the review's own scope (``cached_source_profile_strict``: a workspace's review reads its
  workspace's profiles, the deployment's the deployment's; an unreadable profile raises
  ``SourceProfilesUnavailable``, so the review is counted ``failed`` and left as it was, never replayed under a
  guess).

A replay never loosens: a review stored under a stricter policy than its source's today keeps it, and its raw item
(archived while the source allowed personal data) is redacted before the model reads it, so a derived text never
brings back what the stored text no longer holds.

When today's policy is stricter than the review's (``tightened``), the replay also re-applies it to the texts the
review stores, through the ingestion path's own redaction (shared/source_policy.py ``quiet_policy``, strict: an entity
model that should have read a text and failed raises ``EntityModelFailed``, and the review is counted ``failed``):

- ``redact``: ``original_text``, ``title``, ``source_url`` and every string of ``metadata`` redacted (its author keys
  dropped), ``author`` removed, ``pii_policy`` set;
- ``summary_only``: the same policy's stored form (processor/handler.py ``apply_storage_policy``): the fields a
  summary-only source never stores removed (``SUMMARY_ONLY_DROPPED_FIELDS``, the replay's own translation and quote
  among them) and ``original_text`` the replay's own ``problem_summary`` (else ``[withheld]``).

The Silver version kept before that update is redacted too (the owner's rule of 2026-12-27 for a ``pii_check``
recheck, shared/pii_recheck.py): it holds those stricter texts and the enrichment's earlier derived texts redacted
strictly (``rechecked_fields``), and records under ``redacted`` which fields and the update's stamp, so the replay
keeps the personal data the policy now refuses in no new place. The raw item itself is write-once (D1) and stays as it
was archived: only ``voc-retention`` deletes it, for a retention period or an erasure. Each tightened review is counted
(``ReprocessPiiTightened``), and the job's comparison (shared/reprocess_changes.py) names its changed fields.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final

from shared.logging import metrics
from shared.pii_recheck import rechecked_fields
from shared.pii_redaction import WITHHELD_TEXT
from shared.silver_provenance import SilverRedaction
from shared.source_policy import quiet_policy
from shared.source_profiles import (
    PII_ALLOW,
    PII_POLICIES,
    PII_SUMMARY_ONLY,
    SUMMARY_ONLY_DROPPED_FIELDS,
    cached_source_profile_strict,
)
from shared.ws_repo import partition_scope

__all__ = ['ReplayPolicy', 'count_tightened', 'policed_input', 'replay_policy', 'silver_redaction', 'tightened_fields']

#: The metric counting the reviews whose stored texts a replay re-policed (counted once the update landed).
TIGHTENED_METRIC: Final = 'ReprocessPiiTightened'
#: A stored text field the policy redacts, and the queue message field it is redacted as (``quiet_policy``'s).
_STORED_AS_MESSAGE: Final = (('title', 'title'), ('source_url', 'url'), ('metadata', 'metadata'))


@dataclass(frozen=True)
class ReplayPolicy:
    """The policy a replay runs under, and whether it is stricter than the one the review was stored under."""

    policy: str
    tightened: bool


def _rank(policy: object) -> int:
    """A policy's place in ``PII_POLICIES``; a stored value this release does not know counts as the strictest (it is
    never loosened)."""
    return PII_POLICIES.index(policy) if isinstance(policy, str) and policy in PII_POLICIES else len(PII_POLICIES) - 1


def replay_policy(item: Mapping[str, Any]) -> ReplayPolicy:
    """The stricter of ``item``'s stored policy and its source's today, in its own scope (the module docstring).
    Raises ``SourceProfilesUnavailable`` when the source's profile cannot be read."""
    stored = PII_POLICIES[_rank(item.get('pii_policy') or PII_ALLOW)]
    source = str(item.get('source_platform') or 'unknown')
    current = cached_source_profile_strict(source, partition_scope(item.get('pk'))).get('pii')
    if _rank(current) > _rank(stored):
        return ReplayPolicy(PII_POLICIES[_rank(current)], tightened=True)
    return ReplayPolicy(stored, tightened=False)


def _language(item: Mapping[str, Any]) -> str | None:
    language = item.get('original_language') or item.get('language')
    return language if isinstance(language, str) and language else None


def _policed(message: Mapping[str, Any], policy: str) -> dict[str, Any] | None:
    """``message`` under ``policy`` through the ingestion path's redaction, strictly (None for a blank text)."""
    return quiet_policy(message, {'pii': policy}, strict=True)


def policed_input(raw_record: dict, item: Mapping[str, Any], replay: ReplayPolicy, *, archived: bool) -> dict:
    """The model's input under ``replay``: an archived raw item redacted under a non-allow policy, and the stored text
    when it is re-policed (tightened); else ``raw_record`` as it is (a stored text is already under its policy)."""
    if replay.policy == PII_ALLOW or not (archived or replay.tightened):
        return raw_record
    text = raw_record.get('text')
    if not isinstance(text, str) or not text.strip():
        return raw_record
    message = {'text': text, 'language': _language(item), 'source_platform': raw_record.get('source_platform')}
    out = _policed(message, replay.policy)
    return raw_record if out is None else {**raw_record, 'text': out['text']}


def tightened_fields(item: Mapping[str, Any], policy: str, attributes: Mapping[str, Any]) -> dict[str, Any]:
    """The stored texts of ``item`` under ``policy``, stricter than its own (the module docstring); a None value is a
    field the update removes. ``attributes``: the replay's enrichment (a summary-only review's text is its summary)."""
    fields: dict[str, Any] = {'pii_policy': policy}
    if policy == PII_SUMMARY_ONLY:
        # Every one removed, also one only the replay's enrichment wrote (its translation, its quote).
        fields.update(dict.fromkeys(SUMMARY_ONLY_DROPPED_FIELDS))
        summary = attributes.get('problem_summary') or item.get('problem_summary')
        fields['original_text'] = summary if isinstance(summary, str) and summary else WITHHELD_TEXT
    else:
        message: dict[str, Any] = {'text': item.get('original_text') or '', 'language': _language(item),
                                   'source_platform': item.get('source_platform')}
        stored = [(field, message_field) for field, message_field in _STORED_AS_MESSAGE if field in item]
        message.update({message_field: item[field] for field, message_field in stored})
        out = _policed(message, policy) or {}
        if 'text' in out:
            fields['original_text'] = out['text']
        fields.update({field: out.get(message_field) for field, message_field in stored})
        if 'author' in item:
            fields['author'] = None
    return fields


def count_tightened() -> None:
    """Count one review whose stored texts a replay re-policed (after its update landed)."""
    metrics.add_metric(name=TIGHTENED_METRIC, unit='Count', value=1)


def silver_redaction(item: Mapping[str, Any], tightened: Mapping[str, Any], stamp: Mapping[str, Any],
                     primary_language: str) -> SilverRedaction:
    """What the version kept before a tightening update holds instead of the item's texts: the stricter stored texts
    and the item's other texts redacted strictly (shared/pii_recheck.py ``rechecked_fields``), with the update's
    ``stamp``. ``EntityModelFailed`` when the entity model fails."""
    others = {name: value for name, value in item.items() if name not in tightened}
    return SilverRedaction(fields={**rechecked_fields(others, primary_language), **tightened}, stamp=stamp)
