"""voc-retention: the reviews a document's TEXT cites are lineage too (8.00.00, Q5; TENETS.md D1, D4, D5).

A stored document cites a review as ``[fb:<id>]`` (shared/focus_group_documents.py ``CITATION``). Since 8.00.00 (Q4,
shared/citation_lineage.py) every save lists the reviews its text cites in ``input_feedback_ids``, but a document
stored before then may cite a review its row does not list, so the lineage passes (lineage.py), which find artifacts by
their lists, would never reach it. Both passes therefore also read the text (``content``, and a generated document's
chain steps, ``analysis``: its string values) of the rows they already Query (the same pages, the same partitions; the
filter also keeps a row whose ``content`` holds a citation), and an erased id the text cites is a hit like a listed
one:

- the citation is removed from the text (every erased one, listed or not; the words around it kept, the space it
  leaves tidied by shared/focus_group_documents.py ``without_citations``), so no stored
  text cites an erased review, and a later save cannot bring the id back into the list from its earlier text
  (citation_lineage.py ``known``);
- the id is added to no list;
- the mark's ``count`` counts it once, beside the listed ids the same pass removed (an id both listed and cited counts
  once, as a list's).

The rewrite is conditional on the text read, as the lists' is, so a document changed meanwhile is left for the next
run. Only the citation goes: a quotation of the erased review's words stays, the owner's text (the module docstring of
lineage.py). An unmanaged document's earlier revisions (``REVISION#`` rows in its version partition) are not read:
no pass reads that partition.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import Any, Final

from shared.citation_lineage import cited_ids
from shared.focus_group_documents import without_citations

CONTENT_FIELD: Final = 'content'
ANALYSIS_FIELD: Final = 'analysis'
#: The text a mark may rewrite, beside its lists (lineage.py ``LINEAGE_UPDATE_ATTRIBUTES``, IAM's too).
TEXT_FIELDS: Final = (CONTENT_FIELD, ANALYSIS_FIELD)
#: The filter's value: a ``content`` holding this may cite a review.
CITATION_START: Final = '[fb:'


def _texts(row: Mapping[str, Any]) -> list[str]:
    """The row's text: its ``content``, then its ``analysis``'s string values."""
    content = row.get(CONTENT_FIELD)
    analysis = row.get(ANALYSIS_FIELD)
    steps = [value for value in analysis.values() if isinstance(value, str)] if isinstance(analysis, Mapping) else []
    return [*([content] if isinstance(content, str) else []), *steps]


def text_cited_ids(row: Mapping[str, Any]) -> list[str]:
    """The review ids the row's text cites, each once, in first-cited order."""
    return list(dict.fromkeys(one for text in _texts(row) for one in cited_ids(text)))


def text_update(row: Mapping[str, Any], erased: Collection[str]) -> tuple[list[str], list[str], dict[str, str],
                                                                          dict[str, Any], set[str]]:
    """``(sets, conditions, names, values, removed)`` that take the citations of ``erased`` out of the row's text,
    each conditional on the text read; ``removed``: the erased ids the text cited."""
    removed = set(text_cited_ids(row)).intersection(erased)
    if not removed:
        return [], [], {}, {}, set()
    sets: list[str] = []
    conditions: list[str] = []
    names: dict[str, str] = {}
    values: dict[str, Any] = {}
    content = row.get(CONTENT_FIELD)
    if isinstance(content, str) and (kept := without_citations(content, removed)) != content:
        names['#tc'] = CONTENT_FIELD
        values.update({':oldtc': content, ':newtc': kept})
        sets.append('#tc = :newtc')
        conditions.append('#tc = :oldtc')
    analysis = row.get(ANALYSIS_FIELD)
    if isinstance(analysis, Mapping):
        steps = {key: without_citations(value, removed) if isinstance(value, str) else value
                 for key, value in analysis.items()}
        if steps != dict(analysis):
            names['#ta'] = ANALYSIS_FIELD
            values.update({':oldta': analysis, ':newta': steps})
            sets.append('#ta = :newta')
            conditions.append('#ta = :oldta')
    return sets, conditions, names, values, removed
