"""voc-retention: a persona's representative quotes of an erased review go with it, on the persona, its saved
revisions and a persona job's result (8.00.00, Q7; TENETS.md D1, D5).

A generated persona keeps up to five representative quotes (``quotes``: ``[{text, source_feedback_id, context}]``,
schemas/persona.schema.json): each ``text`` is the exact words of the review ``source_feedback_id`` names. Once that
review is erased, its quote is the erased person's words, as a document's quotation is (lineage_text.py, Q6), so the
lineage passes (lineage.py) take the whole quote out of the list; the quotes of kept reviews, and a quote that names
no review (a hand-made one), stay. The erased review's own text is never read (it is deleted): only the quote's
``source_feedback_id`` identifies it. A quote's source is a lineage id like a listed one (the lookup reads it, the
mark's ``count`` counts it once when no list names it), and the mark's ``quotes_removed`` (lineage_text.py
``QUOTES_REMOVED``, adding up over runs) counts the quotes taken out.

The same treatment reaches:

- a persona job's result in voc-jobs (lineage_jobs.py ``filtered``: each persona there with its lists, evidence
  refreshes and quotes held to the kept reviews);
- a persona's saved revisions (``PERSONA_REVISION#{persona id}#{revision}`` rows of the project's version partition,
  shared/persona_history.py): their ``persona`` map, the persona as it was, rewritten the same way (``revision_update``)
  and the revision row marked, as an unmanaged document's revision is (lineage.py ``_persona_revisions_page``).
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import Any, Final

from jobs.retention.lineage_text import TextUpdate
from shared.brief_redaction import MARK_FIELD
from shared.company_personas import QUOTES_FIELD, quote_source
from shared.dynamo_values import mapping_list
from shared.feedback_sampling import INPUT_FEATURE_REQUEST_IDS_FIELD, INPUT_FEEDBACK_IDS_FIELD
from shared.persona_evidence import EVIDENCE_FEEDBACK_IDS_FIELD, listed_ids
from shared.persona_grounding import EVIDENCE_UPDATES_FIELD, evidence_update_entries

#: The id lists a persona carries (lineage.py and lineage_jobs.py ``ID_FIELDS``).
ID_FIELDS: Final = (INPUT_FEEDBACK_IDS_FIELD, EVIDENCE_FEEDBACK_IDS_FIELD, INPUT_FEATURE_REQUEST_IDS_FIELD)
#: A saved revision's persona, as it was (shared/persona_history.py ``snapshot_of``).
PERSONA_FIELD: Final = 'persona'
#: What a mark may rewrite on a persona's saved revision (lib/stacks/retention-review-copies.ts
#: ``REVISION_UPDATE_ATTRIBUTES`` holds these and a document revision's; a test holds the two equal).
PERSONA_REVISION_UPDATE_ATTRIBUTES: Final = ('pk', 'sk', PERSONA_FIELD, MARK_FIELD)


def quote_source_ids(persona: Mapping[str, Any]) -> list[str]:
    """The reviews the persona's quotes name (``source_feedback_id``), each once."""
    return list(dict.fromkeys(source for quote in mapping_list(persona.get(QUOTES_FIELD))
                              if (source := quote_source(quote))))


def kept_quotes(quotes: list[Any], erased: Collection[str]) -> tuple[list[Any], int]:
    """``quotes`` without those whose source review is in ``erased`` (every other entry kept as it is), and how many
    went."""
    kept = [quote for quote in quotes if not (isinstance(quote, Mapping) and quote_source(quote) in erased)]
    return kept, len(quotes) - len(kept)


def kept_updates(entries: list[Any], erased: Collection[str]) -> tuple[list[Any], int]:
    """``evidence_updates`` without ``erased`` in any entry's ``feedback_ids`` (every entry kept), and how many went."""
    kept: list[Any] = []
    removed = 0
    for entry in entries:
        ids = entry.get('feedback_ids') if isinstance(entry, Mapping) else None
        if not isinstance(ids, list):
            kept.append(entry)
            continue
        left = [value for value in ids if value not in erased]
        removed += len(ids) - len(left)
        kept.append({**entry, 'feedback_ids': left})
    return kept, removed


def listed(persona: Mapping[str, Any]) -> set[str]:
    """The ids the persona's lists and evidence refreshes name (a quote's source one of them counts there)."""
    named = {value for field in ID_FIELDS for value in listed_ids(persona.get(field))}
    named.update(value for entry in evidence_update_entries(persona) for value in listed_ids(entry.get('feedback_ids')))
    return named


def persona_filtered(persona: Mapping[str, Any], erased: Collection[str]) -> tuple[dict[str, Any], int, int]:
    """``persona`` with ``erased`` out of its id lists, its evidence refreshes and its quotes (every other field kept);
    the ids removed (each list's occurrences, and a quote's source no list names once) and the quotes removed."""
    changed = dict(persona)
    removed = 0
    for field in ID_FIELDS:
        ids = persona.get(field)
        if isinstance(ids, list):
            changed[field] = [value for value in ids if value not in erased]
            removed += len(ids) - len(changed[field])
    updates = persona.get(EVIDENCE_UPDATES_FIELD)
    if isinstance(updates, list):
        changed[EVIDENCE_UPDATES_FIELD], gone = kept_updates(updates, erased)
        removed += gone
    quotes = persona.get(QUOTES_FIELD)
    quotes_gone = 0
    if isinstance(quotes, list):
        changed[QUOTES_FIELD], quotes_gone = kept_quotes(quotes, erased)
        removed += len(set(quote_source_ids(persona)).intersection(erased) - listed(persona))
    return changed, removed, quotes_gone


def quotes_update(row: Mapping[str, Any], erased: Collection[str]) -> TextUpdate:
    """The part of a persona row's mark that takes the quotes of ``erased`` out, conditional on the quotes read
    (``removed`` the erased ids its quotes named, ``quotes`` how many went); empty when none goes."""
    quotes = row.get(QUOTES_FIELD)
    if not isinstance(quotes, list):
        return TextUpdate()
    kept, gone = kept_quotes(quotes, erased)
    if not gone:
        return TextUpdate()
    return TextUpdate(sets=['#fq = :newq'], conditions=['#fq = :oldq'], names={'#fq': QUOTES_FIELD},
                      values={':oldq': quotes, ':newq': kept},
                      removed=set(quote_source_ids(row)).intersection(erased), quotes=gone)


def revision_update(row: Mapping[str, Any], erased: Collection[str]) -> tuple[list[str], list[str], dict[str, str],
                                                                             dict[str, Any], int, int]:
    """``(sets, conditions, names, values, removed, quotes)`` of a persona revision's mark (lineage.py
    ``mark_artifact``'s shape): its ``persona`` map rewritten by ``persona_filtered``, conditional on the map read."""
    persona = row.get(PERSONA_FIELD)
    if not isinstance(persona, Mapping):
        return [], [], {}, {}, 0, 0
    changed, removed, quotes = persona_filtered(persona, erased)
    return (['#fp = :newp'], ['#fp = :oldp'], {'#fp': PERSONA_FIELD}, {':oldp': persona, ':newp': changed},
            removed, quotes)


def revision_artifact(row: Mapping[str, Any]) -> Mapping[str, Any]:
    """A persona revision seen as an artifact for the lookup: the persona it keeps."""
    persona = row.get(PERSONA_FIELD)
    return persona if isinstance(persona, Mapping) else {}
