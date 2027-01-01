"""voc-retention: the reviews a document's TEXT cites are lineage too, and their quoted words go with them (8.00.00,
Q5 and Q6; TENETS.md D1, D4, D5).

A stored document cites a review as ``[fb:<id>]`` (shared/focus_group_documents.py ``CITATION``). Since 8.00.00 (Q4,
shared/citation_lineage.py) every save lists the reviews its text cites in ``input_feedback_ids``, but a document
stored before then may cite a review its row does not list, so the lineage passes (lineage.py), which find artifacts by
their lists, would never reach it. Both passes therefore also read the text (``content``, and a generated document's
chain steps, ``analysis``: its string values) of the rows they already Query (the same pages, the same partitions; the
filter also keeps a row whose ``content`` holds a citation), and an erased id the text cites is a hit like a listed
one:

- the quotation the citation attributes to the erased review is replaced with ``ERASED_QUOTE_MARKERS``' placeholder in
  the document's language (Q6, the erasure being the legal obligation D5 names, its words are the person's): a pair of
  quotation marks on one line, outside code, however short, right before the erased citation (spaces between them
  allowed, and a run of citations when any of them is erased; shared/document_quotes.py ``quoted_passages``, where
  ``check_quotes`` puts the citation of a verbatim quote). The same words quoted elsewhere in the row with no citation
  after them go too; a quotation a kept review's citation follows stays. Only what the citation identifies is used:
  the erased review's own text is never read (it is deleted);
- the citation is removed from the text (every erased one, listed or not; the words around it kept, the space it
  leaves tidied by shared/focus_group_documents.py ``without_citations``), so no stored
  text cites an erased review, and a later save cannot bring the id back into the list from its earlier text
  (citation_lineage.py ``known``);
- the id is added to no list;
- the mark's ``count`` counts it once, beside the listed ids the same pass removed (an id both listed and cited counts
  once, as a list's), and its ``quotes_removed`` (``QUOTES_REMOVED``, adding up over runs) the quotations replaced,
  each distinct wording once (a PR/FAQ's ``analysis`` repeats its ``content``).

The rewrite is conditional on the text read, as the lists' is, so a document changed meanwhile is left for the next
run. An unmanaged document's earlier revisions (``REVISION#`` rows in its version partition) are read the same way
since Q6 (lineage.py ``_versions_page``), their ``content`` only (``REVISION_UPDATE_ATTRIBUTES``).
"""

from __future__ import annotations

import re
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Final

from shared.brief_redaction import MARK_FIELD
from shared.citation_lineage import cited_ids
from shared.document_quotes import marker_language, normalised, quoted_passages
from shared.focus_group_documents import CITATION, without_citations

CONTENT_FIELD: Final = 'content'
ANALYSIS_FIELD: Final = 'analysis'
#: The text a mark may rewrite, beside its lists (lineage.py ``LINEAGE_UPDATE_ATTRIBUTES``, IAM's too).
TEXT_FIELDS: Final = (CONTENT_FIELD, ANALYSIS_FIELD)
#: What a mark may rewrite on a saved revision (Q6; lib/stacks/retention-worker.ts, a test holds the two equal).
REVISION_UPDATE_ATTRIBUTES: Final = ('pk', 'sk', CONTENT_FIELD, MARK_FIELD)
#: The filter's value: a ``content`` holding this may cite a review.
CITATION_START: Final = '[fb:'
#: The mark's count of the quotations an erasure replaced (Q6).
QUOTES_REMOVED: Final = 'quotes_removed'

#: What an erased review's quotation becomes, by the document's language (shared/document_quotes.py
#: ``ILLUSTRATIVE_MARKERS``' languages; English otherwise).
ERASED_QUOTE_MARKERS: Final[Mapping[str, str]] = {
    'en': '[quote removed: the review was erased]',
    'es': '[cita eliminada: la reseña fue borrada]',
    'fr': "[citation supprimée : l'avis a été effacé]",
    'de': '[Zitat entfernt: die Bewertung wurde gelöscht]',
    'pt': '[citação removida: a avaliação foi apagada]',
    'it': '[citazione rimossa: la recensione è stata cancellata]',
    'pl': '[cytat usunięty: opinia została usunięta]',
    'ja': '[引用を削除しました: レビューは消去されました]',
    'ko': '[인용 삭제됨: 리뷰가 삭제되었습니다]',
    'zh': '[引文已删除: 该评论已被清除]',
}

#: The citations right after a quotation's closing mark (spaces between allowed).
_FOLLOWING_CITATIONS: Final = re.compile(rf'(?:[ \t]*{CITATION.pattern})+')


def _texts(row: Mapping[str, Any]) -> list[str]:
    """The row's text: its ``content``, then its ``analysis``'s string values."""
    content = row.get(CONTENT_FIELD)
    analysis = row.get(ANALYSIS_FIELD)
    steps = [value for value in analysis.values() if isinstance(value, str)] if isinstance(analysis, Mapping) else []
    return [*([content] if isinstance(content, str) else []), *steps]


def text_cited_ids(row: Mapping[str, Any]) -> list[str]:
    """The review ids the row's text cites, each once, in first-cited order."""
    return list(dict.fromkeys(one for text in _texts(row) for one in cited_ids(text)))


def erased_quote_marker(language: str | None) -> str:
    """The placeholder of an erased review's quotation in ``language`` (English for one it has none in)."""
    return ERASED_QUOTE_MARKERS.get((language or 'en').split('-')[0].lower(), ERASED_QUOTE_MARKERS['en'])


def _language(texts: Sequence[str]) -> str | None:
    """The row's language as its text shows it: an earlier erasure's placeholder, else an illustrative mark."""
    joined = '\n'.join(texts)
    found = [(at, language) for language, marker in ERASED_QUOTE_MARKERS.items() if (at := joined.find(marker)) >= 0]
    return min(found)[1] if found else marker_language(joined)


def _key(text: str, match: re.Match[str]) -> str:
    """A quotation's words, its citations and its marks aside (shared/document_quotes.py ``normalised``)."""
    return normalised(CITATION.sub('', text[match.start() + 1:match.end() - 1]))


def _following(text: str, match: re.Match[str]) -> list[str]:
    """The ids of the citations right after the quotation's closing mark."""
    run = _FOLLOWING_CITATIONS.match(text, match.end())
    return CITATION.findall(run.group(0)) if run else []


def _erased_keys(texts: Sequence[str], erased: Collection[str]) -> set[str]:
    """The words of the quotations a citation of ``erased`` follows, in any of ``texts``."""
    return {key for text in texts for match in quoted_passages(text)
            if set(_following(text, match)).intersection(erased) and (key := _key(text, match))}


def _replaced(text: str, erased: Collection[str], keys: Collection[str], marker: str) -> tuple[str, set[str]]:
    """``text`` with each quotation of ``keys``' words that an erased citation follows, or none does, replaced with
    ``marker``; and the words replaced."""
    parts: list[str] = []
    gone: set[str] = set()
    end = 0
    for match in quoted_passages(text):
        key = _key(text, match)
        following = set(_following(text, match))
        if key in keys and (not following or following.intersection(erased)):
            parts += [text[end:match.start()], marker]
            end = match.end()
            gone.add(key)
    parts.append(text[end:])
    return ''.join(parts), gone


@dataclass
class TextUpdate:
    """What a mark sets on a row's text: the update's parts, each conditional on the text read; ``removed`` the erased
    ids the text cited, ``quotes`` the distinct quotations replaced."""

    sets: list[str] = field(default_factory=list)
    conditions: list[str] = field(default_factory=list)
    names: dict[str, str] = field(default_factory=dict)
    values: dict[str, Any] = field(default_factory=dict)
    removed: set[str] = field(default_factory=set)
    quotes: int = 0


def text_update(row: Mapping[str, Any], erased: Collection[str]) -> TextUpdate:
    """The update that takes the citations of ``erased`` out of the row's text and replaces the quotations they
    attribute (the module docstring)."""
    removed = set(text_cited_ids(row)).intersection(erased)
    if not removed:
        return TextUpdate()
    texts = _texts(row)
    keys = _erased_keys(texts, removed)
    marker = erased_quote_marker(_language(texts))
    gone: set[str] = set()

    def scrubbed(text: str) -> str:
        replaced, words = _replaced(text, removed, keys, marker)
        gone.update(words)
        return without_citations(replaced, removed)

    update = TextUpdate(removed=removed)
    content = row.get(CONTENT_FIELD)
    if isinstance(content, str) and (kept := scrubbed(content)) != content:
        update.names['#tc'] = CONTENT_FIELD
        update.values.update({':oldtc': content, ':newtc': kept})
        update.sets.append('#tc = :newtc')
        update.conditions.append('#tc = :oldtc')
    analysis = row.get(ANALYSIS_FIELD)
    if isinstance(analysis, Mapping):
        steps = {key: scrubbed(value) if isinstance(value, str) else value for key, value in analysis.items()}
        if steps != dict(analysis):
            update.names['#ta'] = ANALYSIS_FIELD
            update.values.update({':oldta': analysis, ':newta': steps})
            update.sets.append('#ta = :newta')
            update.conditions.append('#ta = :oldta')
    update.quotes = len(gone)
    return update


def with_quotes_removed(mark: Mapping[str, Any], row: Mapping[str, Any], quotes: int) -> dict[str, Any]:
    """``mark`` (runs.py ``erased_mark``) with the row's ``quotes_removed`` carried and ``quotes`` more added; none
    when no quotation was ever replaced."""
    previous = row.get(MARK_FIELD)
    before = previous.get(QUOTES_REMOVED) if isinstance(previous, Mapping) else 0
    total = int(before or 0) + quotes
    return {**mark, QUOTES_REMOVED: total} if total else dict(mark)
