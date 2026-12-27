"""Apply a source profile's data-protection policy at ingestion.

Every producer (plugin ingestors and webhooks, manual import, the feedback-form
submit, the data explorer) calls ``apply_source_policy`` on each message BEFORE
it archives anything and before it queues the message, and archives only what
``archive_mode`` allows:

- ``allow``: the message travels unchanged; raw archives as today.
- ``redact``: ``text``, ``title``, ``url`` and ``source_url`` go through
  ``shared.pii_redaction`` (a query string can carry an email), ``author`` (and
  the author's avatar URL) are dropped, every string metadata value is redacted
  — at any depth, inside nested maps such as ``custom_fields`` and inside lists
  — and no raw copy is archived (the redacted message is the only copy that exists). A caller that names its
  messages' free text (``quiet_policy``'s ``free_text``: a form import's open answers and hidden values) sends only
  that, the text and the title to the entity model; their ids, codes and URLs get the patterns alone. A top-level
  field the queue's schema does not declare is first folded into ``metadata`` under every policy (8.00.00,
  ``shared.message_fold``), so this redaction covers it. With
  ``strict`` (every redacting upload, shared/ingest_archive.py) a text the entity model should have read and could not
  raises ``EntityModelFailed`` instead of keeping its pattern-only redaction; one live record (``apply_source_policy``:
  a form's submission, a plugin's or a webhook's item, an edit) keeps the pattern result marked
  ``pii_check: pending`` (8.01.00, G121: the processor runs the owed check again, shared/pii_check.py).
- ``summary_only``: the same redaction; the processor then stores derived
  fields only (``shared.source_profiles`` contract).

``archive_mode`` also says HOW an allowed source is archived: a source with a
retention period archives per item (``raw/{source}/{y}/{m}/{d}/{id}.json``) so
the retention worker can delete each item's copy; a keep-forever source may keep
a whole uploaded file (``raw/csv_upload/...``), which only a whole-source erasure
of that source deletes (``shared/retention.py``).
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from typing import Any, Final

from shared.ingest_schemas import MAX_METADATA_VALUE_LENGTH, MAX_TEXT_LENGTH, MAX_URL_LENGTH
from shared.logging import logger, metrics
from shared.message_fold import fold_unknown_fields
from shared.pii_check import PII_CHECK_FIELD, PII_CHECK_PENDING, count_pending
from shared.pii_redaction import redact_text
from shared.retention_defaults import WINDOW_UNKNOWN, refused
from shared.source_profiles import PII_ALLOW, PII_POLICIES, SourceProfilesUnavailable, cached_source_profile_strict
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope

__all__ = [
    'ARCHIVE_FILE',
    'ARCHIVE_ITEM',
    'FreeText',
    'apply_source_policy',
    'archive_mode',
    'policy_message',
    'quiet_policy',
    'raw_archive_allowed',
    'recheck_message_entities',
]

ARCHIVE_NONE: Final = 'none'
ARCHIVE_ITEM: Final = 'item'
ARCHIVE_FILE: Final = 'file'

# Message fields that identify the author and are dropped outright under a
# non-allow policy (redacting a name with patterns alone would keep it).
_AUTHOR_FIELDS: Final = ('author',)
_AUTHOR_METADATA_FIELDS: Final = frozenset({
    'author_image', 'author_name', 'author_url', 'username', 'submitter_name'})
# Raw producer payload carried only when the S3 archive failed: never sent redacted.
_RAW_FIELDS: Final = ('raw_data', 's3_raw_uri')
# A placeholder can be longer than what it replaces ("a@b.io" -> "[EMAIL]"), so
# redacted values are re-bounded to the queue schema's limits.
_MAX_TITLE_LENGTH: Final = 500
# Top-level message fields holding a URL, whose query string may carry PII.
_URL_FIELDS: Final = ('url', 'source_url')
# The metadata keys an erasure by email matches (``shared.retention``): stored lower-cased.
EMAIL_METADATA_FIELDS: Final = ('email', 'submitter_email')
#: The metadata paths (keys from ``metadata`` down, a list's items under their list's path) of a message's free text:
#: only those, beside ``text`` and ``title``, reach the entity model (``shared.pii_redaction``'s Comprehend pass);
#: every other string (an id, a code, a URL) gets the pattern pass only. None: every string reaches it.
FreeText = Collection[tuple[str, ...]] | None


def _bounded(text: str, limit: int) -> str:
    return text[:limit]


def _pii(profile: Mapping[str, Any]) -> str:
    pii = profile.get('pii')
    return pii if isinstance(pii, str) and pii in PII_POLICIES else PII_ALLOW


def raw_archive_allowed(profile: Mapping[str, Any]) -> bool:
    """True when the source may keep a raw copy of what it ingests (pii ``allow``)."""
    return _pii(profile) == PII_ALLOW


def archive_mode(profile: Mapping[str, Any]) -> str:
    """How a source's raw data may be archived: ``none``, ``item`` or ``file``.

    ``none`` for a redact/summary-only source; ``item`` (one JSON per item, which
    the retention worker can delete) when a retention period is set; ``file``
    (a whole uploaded file may be kept) for an allow, keep-forever source.

    The one reader for which a window decides something (7.133.00): a profile whose window is unknown (the platform's
    row absent or unreadable, shared/retention_defaults.py ``WINDOW_UNKNOWN``) and that allows personal data is
    refused, ``SourceProfilesUnavailable`` (the 503 its caller retries), logged and counted as
    ``RetentionDefaultsMissing``: neither mode can be chosen without the window.
    """
    if not raw_archive_allowed(profile):
        return ARCHIVE_NONE
    if profile.get(WINDOW_UNKNOWN):
        raise SourceProfilesUnavailable from refused(str(profile[WINDOW_UNKNOWN]))
    return ARCHIVE_ITEM if profile.get('retention_days') is not None else ARCHIVE_FILE


@dataclass
class _Check:
    """One message's redaction: whether any text in it is still owed the entity model's check (8.01.00, G121)."""

    strict: bool = False
    pending: bool = False

    def text(self, value: str, language: str | None, limit: int) -> str:
        result = redact_text(value, language, strict=self.strict)
        self.pending = self.pending or result.pending
        return _bounded(result.text, limit)


def _redacted(value: object, language: str | None, check: _Check, free_text: FreeText = None,
              path: tuple[str, ...] = ()) -> object:
    """``value`` with every string redacted: recursing into maps and lists, author keys dropped; a string off
    ``free_text``'s paths by the patterns alone."""
    if isinstance(value, str):
        model_language = language if free_text is None or path in free_text else None
        return check.text(value, model_language, MAX_METADATA_VALUE_LENGTH)
    if isinstance(value, Mapping):
        return {key: _redacted(item, language, check, free_text, (*path, str(key)))
                for key, item in value.items() if key not in _AUTHOR_METADATA_FIELDS}
    if isinstance(value, list | tuple):
        return [_redacted(item, language, check, free_text, path) for item in value]
    return value


def _lower_cased_emails(message: Mapping[str, Any]) -> dict[str, Any]:
    """``message`` with ``metadata.email`` / ``metadata.submitter_email`` lower-cased (erasure matches them)."""
    out = dict(message)
    metadata = message.get('metadata')
    if isinstance(metadata, Mapping) and any(isinstance(metadata.get(k), str) for k in EMAIL_METADATA_FIELDS):
        out['metadata'] = {key: value.strip().lower() if key in EMAIL_METADATA_FIELDS and isinstance(value, str)
                           else value for key, value in metadata.items()}
    return out


def _redact_message(message: Mapping[str, Any], check: _Check, free_text: FreeText = None) -> dict[str, Any]:
    language = message.get('language') if isinstance(message.get('language'), str) else None
    out = {key: value for key, value in message.items()
           if key not in _AUTHOR_FIELDS and key not in _RAW_FIELDS and key != PII_CHECK_FIELD}
    # The caller passes only a non-blank string ``text``, and a placeholder is never empty.
    out['text'] = check.text(message['text'], language, MAX_TEXT_LENGTH)
    if isinstance(message.get('title'), str):
        out['title'] = check.text(message['title'], language, _MAX_TITLE_LENGTH)
    for field in _URL_FIELDS:
        if isinstance(message.get(field), str):
            out[field] = check.text(message[field], language if free_text is None else None, MAX_URL_LENGTH)
    if 'metadata' in message:
        out['metadata'] = _redacted(message['metadata'], language, check, free_text)
    if check.pending:
        out[PII_CHECK_FIELD] = PII_CHECK_PENDING
    return out


def quiet_policy(message: Mapping[str, Any], profile: Mapping[str, Any], *,
                 free_text: FreeText = None, strict: bool = False) -> dict[str, Any] | None:
    """``apply_source_policy`` without its metric, for a caller that applies the policy to many messages on worker
    threads (shared/ingest_archive.py ``policy_applied``) and counts them itself, once, on its own thread.
    ``free_text`` (``FreeText``): the metadata paths that hold a person's own words, the only metadata the entity
    model reads (None: all of it). ``strict``: a text the entity model should have read and could not raises
    shared/pii_redaction.py ``EntityModelFailed`` (see the module docstring)."""
    pii = _pii(profile)
    # (8.00.00, G208) A field the queue's schema does not declare goes into the metadata first, so the redaction
    # below covers it (shared/message_fold.py).
    # (8.01.00, G121) ``pii_check`` is this policy's own mark: one the content carries is dropped, never trusted.
    message = {key: value for key, value in _lower_cased_emails(fold_unknown_fields(message)).items()
               if key not in (WORKSPACE_FIELD, PII_CHECK_FIELD)}
    if pii == PII_ALLOW:
        return {**message, 'pii_policy_applied': PII_ALLOW}
    if not isinstance(message.get('text'), str) or not message['text'].strip():
        return None
    out = _redact_message(message, _Check(strict=strict), free_text)
    out['pii_policy_applied'] = pii
    return out


def recheck_message_entities(message: Mapping[str, Any]) -> dict[str, Any]:
    """A policed message marked ``pii_check: pending`` with its texts read again, strictly (8.01.00, G121): the
    patterns are kept (they find nothing new in their own placeholders) and the entity model reads every text it
    owed, the mark removed. ``EntityModelFailed`` when the model fails again (the message keeps its mark). The
    processor calls it before it enriches a marked message, so a passing fault leaves no pattern-only item."""
    if not isinstance(message.get('text'), str) or not message['text'].strip():
        return {key: value for key, value in message.items() if key != PII_CHECK_FIELD}
    return _redact_message(message, _Check(strict=True))


def apply_source_policy(message: Mapping[str, Any], profile: Mapping[str, Any]) -> dict[str, Any] | None:
    """The message to archive/queue under ``profile``, with ``pii_policy_applied`` set.

    An ``allow`` message always passes (the queue schema judges it as before).
    Under a non-allow policy a message without text is None: there is nothing
    to redact and nothing worth queueing. The input is never mutated.

    Never returns ``workspace_id`` (docs/multi-workspace.md): the field names the workspace the processor stores
    the message in, so only a plugin ingestor's run in a workspace sets it, from its verified scope, AFTER this
    policy (``BaseIngestor.send_to_queue``). A producer's content (a request body, a source payload) can never
    choose it.
    """
    out = quiet_policy(message, profile)
    if out is not None and out['pii_policy_applied'] != PII_ALLOW:
        metrics.add_metric(name='PiiPolicyApplied', unit='Count', value=1)
        if out.get(PII_CHECK_FIELD) == PII_CHECK_PENDING:
            count_pending()
    return out


def policy_message(message: Mapping[str, Any],
                   scope: WorkspaceScope | None = None) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """``apply_source_policy`` under the cached profile of the message's ``source_platform``: ``scope``'s
    workspace's for a producer in a workspace (a plugin run in one, a workspace's webhook), the deployment's
    without one.

    Returns ``(message or None, profile)`` so the caller can also ask
    ``archive_mode(profile)``. FAILS CLOSED: raises ``SourceProfilesUnavailable``
    when the profiles cannot be read, so the message is retried rather than
    queued under the allow default.
    """
    source_id = str(message.get('source_platform') or '')
    profile = cached_source_profile_strict(source_id, scope)
    out = apply_source_policy(message, profile)
    if out is None:
        logger.warning('Message without text skipped by the source policy', extra={'source_platform': source_id})
    return out, profile
