"""A document sentence traced back to the lake (8.00.00, G138; TENETS.md D4; docs/project-workspace.md → Lineage).

``GET /projects/{id}/documents/{document_id}/lineage`` (shared/document_lineage_routes.py; the MCP tool
``documents_get`` with ``lineage: true``) answers, for one document the caller may view:

- ``sentences``: each sentence of its text that cites reviews as ``[fb:<id>]`` (the citation the focus groups, the
  voice transcripts, "Revise from comments" and the generated PR/FAQs and PRDs write: shared/focus_group_documents.py
  ``CITATION``, shared/document_citations.py), with its place
  among the document's sentences (``index``), its words as a reader sees them (``text``, the citations taken out) and
  the ids it cites (``feedback_ids``), in order;
- ``reviews``: each cited review resolved, in the order first cited, to its Silver row (``voc-feedback``: its source,
  dates, category, sentiment and how it was made, never its words, author or contact fields) and its objects in the
  raw bucket: the Bronze versions (``raw``: the folder of ``s3_raw_uri``, every ``{sha16}.json`` version in it,
  shared/raw_versions.py) and the Silver history (``silver``: every version kept before an in-place change,
  shared/silver_provenance.py). Keys only: no object is read.

A review is resolved only when the caller may see it, read in the request's scope as every by-id read of the
projects API is (shared/persona_grounding.py ``visible_ids``: the caller's category and source access, never the VoC
app's own micro-feedback). Any other id, one erased since or one that never existed, is ``unavailable``, one answer
for all three, so the read tells nobody that a hidden review exists. Its keys are listed only under the bronze and
Silver roots of the review's own scope (``raw_root``; ``silver_item_prefix``), so a deployment review never names a
workspace's object, nor one workspace another's.

A document whose text cites nothing (one generated before 8.00.00, or whose sentences rest on no review) is traced
by its own lineage instead:
the reviews it was written from (``input_feedback_ids``), resolved the same way. ``ids`` (a comma list, at most
``MAX_RESOLVED``) asks for named ids of either list; any other id is a 400.

Load: one Query of the document's project partition (projected) and one GetItem (shared/document_series.py
``find_document``), then per resolved review one Query of ``gsi4-by-feedback-id`` and at most two ListObjectsV2 of one
page (``MAX_KEYS``); at most ``MAX_RESOLVED`` reviews a request, inside ``LINEAGE_SECONDS``. What is left is named in
``pending_ids`` (at most ``MAX_PENDING``, with ``pending_count``), to ask for with ``ids``.
"""
from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Final

from shared.document_series import plain_text
from shared.exceptions import ValidationError
from shared.feedback_sampling import INPUT_FEEDBACK_IDS_FIELD
from shared.focus_group_documents import CITATION
from shared.persona_grounding import Reader, visible_ids
from shared.raw_versions import ItemArchive, parse_item_key, raw_root
from shared.silver_provenance import silver_item_prefix
from shared.text_clip import collapse_whitespace
from shared.time_budget import WalkBudget
from shared.ws_repo import WorkspaceScope

__all__ = ['Lake', 'lineage']

#: Reviews resolved in one request (the stream's and API Gateway's 29 s bound the read, not the document).
MAX_RESOLVED: Final = 25
#: Keys listed per review and tier (one ListObjectsV2 page): more is ``truncated``.
MAX_KEYS: Final = 50
#: Cited sentences answered; a longer document says ``sentences_truncated``.
MAX_SENTENCES: Final = 300
MAX_SENTENCE_CHARS: Final = 600
#: The ids named in ``pending_ids`` at most (``pending_count`` says how many there are).
MAX_PENDING: Final = 500
#: One request's resolving, in seconds: past it the rest are pending.
LINEAGE_SECONDS: Final = 15.0
MAX_ID_CHARS: Final = 128
#: The Silver row's fields a resolved review names: where it came from and how it was made, never its words, its
#: author or a contact field (shared/feedback_catalogue_fields.py describes each).
SUMMARY_FIELDS: Final = ('source_platform', 'source_channel', 'source_created_at', 'processed_at', 'category',
                         'subcategory', 'sentiment_label', 'pii_policy', 'pipeline_version', 'enrichment_mode',
                         'updated_at', 'change_reason')
RESOLVED: Final = 'resolved'
UNAVAILABLE: Final = 'unavailable'

#: A sentence ends at ``.``, ``!`` or ``?`` and the space after it; a citation right after it is the sentence's.
_SENTENCE_END: Final = re.compile(r'(?<=[.!?])\s+')
_LEADING_CITATIONS: Final = re.compile(rf'^(?:\s*{CITATION.pattern})+')


@dataclass(frozen=True)
class Lake:
    """The raw bucket a review's keys are listed in (``s3``: a client; ``bucket``: its name, '' when not
    configured, then nothing is listed)."""

    s3: Any
    bucket: str


# ── The document's sentences ───────────────────────────────────────────────────────────────────────────────────

def _line_sentences(line: str) -> list[str]:
    """``line``'s sentences, each with the citations that follow it (``Fine. [fb:a] Next.`` is ``Fine. [fb:a]`` and
    ``Next.``)."""
    out: list[str] = []
    for chunk in _SENTENCE_END.split(line):
        lead = _LEADING_CITATIONS.match(chunk)
        sentence = chunk
        if lead is not None and out:
            out[-1] = f'{out[-1]} {lead.group(0).strip()}'
            sentence = chunk[lead.end():]
        if sentence.strip():
            out.append(sentence.strip())
    return out


def _is_citations_only(sentence: str) -> bool:
    return not CITATION.sub('', sentence).strip()


def _sentences(content: str) -> list[str]:
    """Every sentence of ``content``, line by line; a line of citations alone belongs to the sentence before it."""
    out: list[str] = []
    for line in content.splitlines():
        for sentence in _line_sentences(line):
            if out and _is_citations_only(sentence):
                out[-1] = f'{out[-1]} {sentence}'
            else:
                out.append(sentence)
    return out


def cited_sentences(content: object) -> tuple[list[dict[str, Any]], bool]:
    """The sentences of ``content`` that cite reviews (``{index, text, feedback_ids}``, at most ``MAX_SENTENCES``)
    and whether more were left out. The ids are read from the raw text (an id's ``__`` is no emphasis), the words
    from its plain text."""
    if not isinstance(content, str):
        return [], False
    cited: list[dict[str, Any]] = []
    for index, sentence in enumerate(_sentences(content)):
        ids = list(dict.fromkeys(CITATION.findall(sentence)))
        if not ids:
            continue
        if len(cited) >= MAX_SENTENCES:
            return cited, True
        text = collapse_whitespace(plain_text(CITATION.sub(' ', sentence)))[:MAX_SENTENCE_CHARS]
        cited.append({'index': index, 'text': text, 'feedback_ids': ids})
    return cited, False


def _cited_ids(sentences: Sequence[Mapping[str, Any]]) -> list[str]:
    return list(dict.fromkeys(one for sentence in sentences for one in sentence['feedback_ids']))


def _evidence_ids(document: Mapping[str, Any]) -> list[str]:
    value = document.get(INPUT_FEEDBACK_IDS_FIELD)
    if not isinstance(value, list):
        return []
    return list(dict.fromkeys(one for one in value if isinstance(one, str) and 0 < len(one) <= MAX_ID_CHARS))


def requested_ids(raw: object, allowed: Sequence[str]) -> list[str] | None:
    """The ``ids`` query (a comma list): None when absent or empty, else its ids, each once, each one the document
    cites or was written from, at most ``MAX_RESOLVED`` (a 400 otherwise)."""
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return None
    if not isinstance(raw, str):
        raise ValidationError('ids must be a comma-separated list of review ids')
    ids = list(dict.fromkeys(part.strip() for part in raw.split(',') if part.strip()))
    if len(ids) > MAX_RESOLVED:
        raise ValidationError(f'ids may name at most {MAX_RESOLVED} reviews')
    known = set(allowed)
    unknown = [one for one in ids if one not in known]
    if unknown:
        raise ValidationError('ids must name reviews this document cites or was written from')
    return ids


# ── A review's lineage ─────────────────────────────────────────────────────────────────────────────────────────

def _iso(value: object) -> str | None:
    return value.isoformat() if isinstance(value, datetime) else None


def _listed(lake: Lake, prefix: str) -> tuple[list[dict[str, Any]], bool]:
    """The keys under ``prefix`` (one page of ``MAX_KEYS``, key order) and whether there are more."""
    if not lake.bucket:
        return [], False
    answer = lake.s3.list_objects_v2(Bucket=lake.bucket, Prefix=prefix, MaxKeys=MAX_KEYS)
    contents = answer.get('Contents') or []
    keys = [{'key': entry['Key'], 'last_modified': _iso(entry.get('LastModified'))}
            for entry in contents if isinstance(entry, Mapping) and isinstance(entry.get('Key'), str)]
    return keys, bool(answer.get('IsTruncated'))


def _raw_archive(row: Mapping[str, Any], lake: Lake, scope: WorkspaceScope | None) -> tuple[str, ItemArchive] | None:
    """The review's archived key and its item folder, when ``s3_raw_uri`` names an item archive of this bucket under
    the bronze root of the review's own scope (else None: a redact source archives no raw copy)."""
    uri = row.get('s3_raw_uri')
    bucket_prefix = f's3://{lake.bucket}/'
    if not lake.bucket or not isinstance(uri, str) or not uri.startswith(bucket_prefix):
        return None
    key = uri[len(bucket_prefix):]
    archive = parse_item_key(key)
    if archive is None or not key.startswith(raw_root(scope)):
        return None
    return key, archive


def _raw(row: Mapping[str, Any], lake: Lake, scope: WorkspaceScope | None) -> dict[str, Any]:
    """The Bronze versions: every object in the item's folder, and a legacy archive (``{stem}.json``, beside the
    folder) first."""
    found = _raw_archive(row, lake, scope)
    if found is None:
        return {'archived': False, 'current': None, 'versions': [], 'truncated': False}
    key, archive = found
    listed, truncated = _listed(lake, archive.folder)
    legacy = [{'key': key, 'last_modified': None}] if key == archive.legacy_key else []
    return {'archived': True, 'current': key, 'versions': legacy + listed, 'truncated': truncated}


def _silver(row: Mapping[str, Any], lake: Lake, scope: WorkspaceScope | None) -> dict[str, Any]:
    """The Silver history: every version kept before an in-place change, oldest first (the keys sort by time)."""
    prefix = silver_item_prefix(row, scope)
    if prefix is None:
        return {'versions': [], 'truncated': False}
    listed, truncated = _listed(lake, prefix)
    return {'versions': listed, 'truncated': truncated}


def _resolved(feedback_id: str, row: Mapping[str, Any], lake: Lake, scope: WorkspaceScope | None) -> dict[str, Any]:
    summary = {name: row[name] for name in SUMMARY_FIELDS if isinstance(row.get(name), str)}
    return {'feedback_id': feedback_id, 'status': RESOLVED, **summary, 'raw': _raw(row, lake, scope),
            'silver': _silver(row, lake, scope)}


def _review(reader: Reader, lake: Lake, feedback_id: str, workspace: WorkspaceScope | None) -> dict[str, Any]:
    """One review's lineage, or ``unavailable`` (hidden from the caller, erased or unknown alike)."""
    row = reader.rows.get(feedback_id) if visible_ids(reader, [feedback_id], workspace=workspace) else None
    if row is None:
        return {'feedback_id': feedback_id, 'status': UNAVAILABLE}
    return _resolved(feedback_id, row, lake, workspace)


def _resolve(reader: Reader, lake: Lake, ids: Sequence[str], workspace: WorkspaceScope | None,
             budget: WalkBudget) -> tuple[list[dict[str, Any]], list[str]]:
    """The first ``MAX_RESOLVED`` of ``ids`` resolved inside the budget, and the ids left."""
    reviews: list[dict[str, Any]] = []
    for position, feedback_id in enumerate(ids):
        if position >= MAX_RESOLVED or budget.exhausted():
            return reviews, list(ids[position:])
        reviews.append(_review(reader, lake, feedback_id, workspace))
    return reviews, []


def lineage(reader: Reader, lake: Lake, document: Mapping[str, Any], ids_query: object, *,
            workspace: WorkspaceScope | None, budget: WalkBudget | None = None) -> dict[str, Any]:
    """The lineage of ``document`` (a stored row the caller may view, in ``workspace``): the module docstring."""
    sentences, truncated = cited_sentences(document.get('content'))
    cited = _cited_ids(sentences)
    evidence = _evidence_ids(document)
    asked = requested_ids(ids_query, [*cited, *evidence])
    wanted = asked if asked is not None else (cited or evidence)
    reviews, pending = _resolve(reader, lake, wanted, workspace,
                                budget if budget is not None else WalkBudget(LINEAGE_SECONDS))
    return {
        'document_id': document.get('document_id'),
        'document_type': document.get('document_type'),
        'sentences': sentences,
        'sentences_truncated': truncated,
        'cited_ids': cited,
        'evidence_count': len(evidence),
        'traced_by': 'citations' if cited else 'evidence',
        'reviews': reviews,
        'pending_ids': pending[:MAX_PENDING],
        'pending_count': len(pending),
    }
