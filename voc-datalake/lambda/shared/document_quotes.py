"""The quotations a generated PR/FAQ or PRD holds, checked against the reviews its prompts held (8.00.00, Q1;
TENETS.md tenet 2; docs/project-workspace.md → Lineage, "Its quotations are checked").

The live demo runs found generated documents quoting customers who never said the words (a press release's customer
quote written in a persona's voice, read as testimony) and a PRD copying a reviewer's words with nothing saying whose
they were. The prompts ask for word-for-word quotes (api/prompts/prfaq-generation.json, prd-generation.json); this is
the check after generation, deterministic, that does not rest on the model having listened:

- **A quotation** is a passage between a pair of quotation marks on one line (``"…"``, ``“…”``, ``„…“``, ``«…»``,
  ``「…」``, ``『…』``) of at least ``MIN_QUOTE_WORDS`` words, or ``MIN_CJK_CHARS`` letters in a script written
  without spaces. Shorter ones (a button's label, a term) are not read as quotes, nor is a passage in code or a UI
  label named as one (shared/quote_exemptions.py: ``tap "…"``, ``the "…" button``; Q2).
- **Verbatim**: its words, case, spacing and punctuation aside (``normalised``), occur in one review's text as the
  prompts held it (``quote_evidence``: each ``### Review N`` block's text and key quote, never the enrichment's
  summary or root-cause lines, which are not the customer's words; and the quotes of an agent's ``<reviews>`` block).
  An elision (``...``, ``…``) splits it into parts found in that order in the same review. A verbatim quote is
  attributed: the review's ``[fb:<id>]`` follows the closing mark unless its line already cites it (the citation
  every lineage reader traces, shared/document_citations.py), for a review the document lists among its own
  (``input_feedback_ids``); a quote of the agent's block has no id to cite and stays as it is.
- **Illustrative**: any other quotation (a persona's voice, a leadership quote, a translation, a paraphrase) keeps its
  words and gets ``ILLUSTRATIVE_MARKERS``' mark in the document's language right after its closing mark, so no
  invented words read as a real customer's. A mark already there (a re-check) is not added twice.

The evidence is the reviews as stored, so under the source's policy (shared/source_policy.py): a verbatim quote is
redacted text, and a quotation holding words the redaction removed is not found, so it is never attributed to a
review. ``check_quotes`` counts what it saw (``QuoteCounts``), which the methodology block stores (``with_quote_counts``).

**A revision** (Revise from comments, shared/document_revision.py; 8.00.00, Q2) writes model text into an existing
version, so its quotations are checked the same way against the reviews its prompt held (``review_evidence``), with
one difference: a quotation the version it revised already held (``carried_quotes``, the same words) is the earlier
version's, not the revision's, and keeps its mark or the citation that followed it (restored when a change dropped
it), never judged again (``QuoteCounts.carried``). Each change is checked in its line's context
(``checked_changes``, so the proposal a person reviews carries the marks), and the revised document as a whole for its
counts (``checked_revision``). The document row stores no language, so a revision's mark is in the language of the
marks the version already holds (``marker_language``; English when it holds none).

**A merge** (jobs/document_merger; 8.00.00, Q3) writes one PR/FAQ or PRD from several documents: a quotation one of
them marked or cited is carried (``merged_carried``), any other is judged against the reviews the merge prompt held
(``checked_merge``), so a bare quotation of a document that was never checked is not passed on unchecked.

Pure functions, no AWS.
"""
from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

from shared.feedback import REVIEW_BLOCK_MARKER
from shared.quote_exemptions import code_masked, in_code, is_ui_label
from shared.review_quotes import WORD

__all__ = ['checked_changes', 'checked_document', 'checked_merge', 'checked_revision', 'marker_language',
           'quote_evidence', 'quoted_passages', 'received_quote_evidence', 'review_evidence', 'with_quote_counts',
           'without_quote_counts']

MIN_QUOTE_WORDS: Final = 6
MIN_CJK_CHARS: Final = 12
#: The longest quotation read (a longer run between two marks is more likely two quotes' marks apart).
MAX_QUOTE_CHARS: Final = 1500
#: The methodology block's key.
QUOTES_FIELD: Final = 'quotes'

#: The mark an illustrative quotation gets, by the document's language (``response_language``; English otherwise).
ILLUSTRATIVE_MARKERS: Final[Mapping[str, str]] = {
    'en': '(illustrative quote)', 'es': '(cita ilustrativa)', 'fr': '(citation illustrative)',
    'de': '(illustratives Zitat)', 'pt': '(citação ilustrativa)', 'it': '(citazione illustrativa)',
    'pl': '(cytat ilustracyjny)', 'ja': '(例示的な引用)', 'ko': '(예시 인용)', 'zh': '(示意性引用)',
}

_QUOTATION: Final = re.compile(
    rf'"(?P<a>[^"\n]{{1,{MAX_QUOTE_CHARS}}})"|“(?P<b>[^”\n]{{1,{MAX_QUOTE_CHARS}}})”'
    rf'|„(?P<c>[^“”\n]{{1,{MAX_QUOTE_CHARS}}})[“”]|«(?P<d>[^»\n]{{1,{MAX_QUOTE_CHARS}}})»'
    rf'|「(?P<e>[^」\n]{{1,{MAX_QUOTE_CHARS}}})」|『(?P<f>[^』\n]{{1,{MAX_QUOTE_CHARS}}})』')
_ELISION: Final = re.compile(r'\[\s*(?:\.{3}|…)\s*\]|\(\s*(?:\.{3}|…)\s*\)|\.{3}|…')
_CJK: Final = re.compile(r'[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]')
_CITATION: Final = re.compile(r'\[fb:[^\]\s]{1,256}\]')
#: A citation right after a closing mark (where ``check_quotes`` puts one; a space allowed).
_FOLLOWING_CITATION: Final = re.compile(r' ?(\[fb:([^\]\s]{1,256})\])')
_REVIEW_HEAD: Final = re.compile(rf'^{re.escape(REVIEW_BLOCK_MARKER)}(\d+)\s*$', re.MULTILINE)
#: The lines of a review block that hold the customer's words (shared/feedback.py ``format_feedback_for_llm``), and
#: the lines that end them (the enrichment's own words).
_WORDS_FROM: Final = '- Full Text:'
_WORDS_UNTIL: Final = ('- Problem Summary:', '- Root Cause Hypothesis:')
_LABELS: Final = re.compile(r'^- (?:Full Text|Key Quote):\s*', re.MULTILINE)
#: An agent's ``<reviews>`` block (agents/nodes/documents.py) and its quote lines (agents/nodes/base.py
#: ``evidence_text``: ``- (<problem>) "<quote>"``).
_REVIEWS_BLOCK: Final = re.compile(r'<reviews>(.*?)</reviews>', re.DOTALL)
_AGENT_QUOTE: Final = re.compile(r'^- \([^\n]*?\) "(.+)"\s*$', re.MULTILINE)


def normalised(text: str) -> str:
    """``text``'s letters and digits, case-folded, nothing between them: what two copies of one quote share."""
    return ''.join(WORD.findall(text.casefold()))


def _review_words(block: str) -> str:
    """A review block's customer words: from its Full Text line to its enrichment's summary (the whole block when the
    format holds no Full Text line)."""
    start = block.find(_WORDS_FROM)
    words = block[start:] if start >= 0 else block
    ends = [index for index in (words.find(marker) for marker in _WORDS_UNTIL) if index >= 0]
    return _LABELS.sub('', words[:min(ends)] if ends else words)


def quote_evidence(feedback_context: str, review_ids: Sequence[str], writer_context: str = '') -> list[list[str]]:
    """The reviews' words the prompts held, as ``[feedback_id, normalised words]`` pairs (JSON-safe: the Step
    Functions path stashes them): each ``### Review N`` block of ``feedback_context`` with the id its number names
    (``review_ids``, ``''`` when none), then each quote of ``writer_context``'s ``<reviews>`` block with ``''``."""
    evidence: list[list[str]] = []
    heads = list(_REVIEW_HEAD.finditer(feedback_context))
    for index, head in enumerate(heads):
        end = heads[index + 1].start() if index + 1 < len(heads) else len(feedback_context)
        number = int(head.group(1))
        feedback_id = review_ids[number - 1] if 1 <= number <= len(review_ids) else ''
        words = normalised(_review_words(feedback_context[head.end():end]))
        if words:
            evidence.append([feedback_id, words])
    for block in _REVIEWS_BLOCK.findall(writer_context or ''):
        evidence.extend(['', words] for quote in _AGENT_QUOTE.findall(block) if (words := normalised(quote)))
    return evidence


def review_evidence(reviews: Iterable[tuple[str, str]]) -> list[tuple[str, str]]:
    """``(feedback_id, text)`` pairs of the reviews a prompt held as the evidence ``check_quotes`` compares with (their
    words normalised; a review with no words left out)."""
    return [(feedback_id, words) for feedback_id, text in reviews if (words := normalised(text))]


def received_quote_evidence(value: Any) -> list[tuple[str, str]] | None:
    """Stashed evidence read back: its well-formed pairs, or None when there is no list (an execution gathered before
    8.00.00's Q1 stashed none: its quotations are left unchecked rather than all marked)."""
    if not isinstance(value, list):
        return None
    return [(pair[0], pair[1]) for pair in value
            if isinstance(pair, list) and len(pair) == 2 and all(isinstance(one, str) for one in pair)]


@dataclass
class QuoteCounts:
    """What ``check_quotes`` saw: quotations checked, found verbatim, marked illustrative."""

    checked: int = 0
    verbatim: int = 0
    illustrative: int = 0
    #: A revision's: quotations kept from the version it revised (None for a generated document's check).
    carried: int | None = None

    def as_block(self) -> dict[str, int]:
        block = {'checked': self.checked, 'verbatim': self.verbatim, 'illustrative': self.illustrative}
        return block if self.carried is None else {**block, 'carried': self.carried}


@dataclass(frozen=True)
class Carried:
    """How the version a revision revised left one of its quotations: marked illustrative, or followed by a
    citation (``[fb:<id>]``, '' for none)."""

    illustrative: bool = False
    citation: str = ''


def _is_quotation(body: str) -> bool:
    words = WORD.findall(body)
    return len(words) >= MIN_QUOTE_WORDS or (bool(_CJK.search(body)) and len(''.join(words)) >= MIN_CJK_CHARS)


def _found_in(parts: Sequence[str], words: str) -> bool:
    at = 0
    for part in parts:
        found = words.find(part, at)
        if found < 0:
            return False
        at = found + len(part)
    return True


def _sources(body: str, evidence: Sequence[tuple[str, str]]) -> list[str] | None:
    """The ids of the reviews ``body`` quotes (``''`` for one without), or None when it quotes none."""
    parts = [part for part in (normalised(piece) for piece in _ELISION.split(_CITATION.sub('', body))) if part]
    if not parts:
        return None
    ids = [feedback_id for feedback_id, words in evidence if _found_in(parts, words)]
    return ids or None


def _marker(language: str | None) -> str:
    return ILLUSTRATIVE_MARKERS.get((language or 'en').split('-')[0].lower(), ILLUSTRATIVE_MARKERS['en'])


def _already_marked(rest: str) -> bool:
    head = rest.lstrip(' \t*_')
    return any(head.startswith(marker) for marker in ILLUSTRATIVE_MARKERS.values())


def _citation_to_add(ids: Sequence[str], allowed: Collection[str], line_rest: str, heading: bool) -> str:
    cited = [one for one in ids if one and one in allowed]
    if heading or not cited or any(f'[fb:{one}]' in line_rest for one in cited):
        return ''
    return f'[fb:{cited[0]}]'


@dataclass(frozen=True)
class _Quotation:
    """One quotation of a text: where its closing mark ends, its words, the rest of its line and whether the line is
    a heading."""

    end: int
    body: str
    line_rest: str
    heading: bool


def _quotations(text: str, head: str = '', tail: str = '') -> Iterator[_Quotation]:
    """``text``'s quotations in order, its code and UI labels left out (shared/quote_exemptions.py); ``head`` and
    ``tail`` are the rest of its first and last lines when ``text`` is a piece of a line (a revision's change)."""
    for match in _QUOTATION.finditer(code_masked(text)):
        body = text[match.start() + 1:match.end() - 1]
        if not _is_quotation(body):
            continue
        line_end = text.find('\n', match.end())
        line_rest = text[match.end():line_end] if line_end >= 0 else text[match.end():] + tail
        line_start = text.rfind('\n', 0, match.start()) + 1
        lead = text[line_start:match.start()] if line_start else head + text[:match.start()]
        if is_ui_label(lead, line_rest):
            continue
        yield _Quotation(match.end(), body, line_rest, lead.startswith('#'))


def quoted_passages(text: str) -> Iterator[re.Match[str]]:
    """Every pair of quotation marks on one line of ``text`` outside code, however short (an erasure's reading,
    jobs/retention/lineage_text.py: an erased review's quoted words go however few); spans are ``text``'s."""
    return _QUOTATION.finditer(code_masked(text))


def _carried_key(body: str) -> str:
    return normalised(_CITATION.sub('', body))


def carried_quotes(previous: str) -> dict[str, Carried]:
    """The quotations of the version a revision revised, by their words (``_carried_key``): how each was left."""
    states: dict[str, Carried] = {}
    for quotation in _quotations(previous):
        cited = _FOLLOWING_CITATION.match(quotation.line_rest)
        states.setdefault(_carried_key(quotation.body),
                          Carried(_already_marked(quotation.line_rest), cited.group(1) if cited else ''))
    return states


def _restored(state: Carried, quotation: _Quotation, allowed: Collection[str], marker: str) -> str:
    """What a carried quotation gets back: the mark or the citation the earlier version gave it, when a change
    dropped it (a citation only of a review the document still lists, never in a heading)."""
    if state.illustrative:
        return '' if _already_marked(quotation.line_rest) else f' {marker}'
    cited = _FOLLOWING_CITATION.fullmatch(state.citation)
    if cited is None or quotation.heading or cited.group(2) not in allowed or state.citation in quotation.line_rest:
        return ''
    return state.citation


def _judged(quotation: _Quotation, evidence: Sequence[tuple[str, str]], allowed: Collection[str], marker: str,
            tally: QuoteCounts) -> str:
    """What a quotation of the text's own gets (counted in ``tally``): its review's citation when verbatim, else the
    illustrative mark (none when already marked)."""
    ids = _sources(quotation.body, evidence)
    if ids is not None:
        tally.verbatim += 1
        return _citation_to_add(ids, allowed, quotation.line_rest, quotation.heading)
    tally.illustrative += 1
    return '' if _already_marked(quotation.line_rest) else f' {marker}'


def check_quotes(text: str, evidence: Sequence[tuple[str, str]], allowed: Collection[str],
                 language: str | None = None, counts: QuoteCounts | None = None, *,
                 carried: Mapping[str, Carried] | None = None, context: tuple[str, str] = ('', '')) -> str:
    """``text`` with each quotation checked (the module docstring): a verbatim one attributed, any other marked
    illustrative; ``counts``, when given, adds what it saw. A revision's check passes ``carried`` (the quotations of
    the version it revised, kept as they were) and, for one change, ``context`` (the rest of its first and last
    lines)."""
    tally = counts if counts is not None else QuoteCounts()
    if carried is not None and tally.carried is None:
        tally.carried = 0
    marker = _marker(language)
    parts: list[str] = []
    end = 0
    for quotation in _quotations(text, *context):
        tally.checked += 1
        state = carried.get(_carried_key(quotation.body)) if carried is not None else None
        if state is not None:
            tally.carried = (tally.carried or 0) + 1
            added = _restored(state, quotation, allowed, marker)
        else:
            added = _judged(quotation, evidence, allowed, marker, tally)
        parts += [text[end:quotation.end], added]
        end = quotation.end
    parts.append(text[end:])
    return ''.join(parts)


def checked_document(content: str, analysis: Mapping[str, Any], evidence: Sequence[tuple[str, str]],
                     allowed: Collection[str], language: str | None = None) -> tuple[str, dict[str, Any], QuoteCounts]:
    """The document's text and its stored step texts checked alike; the counts are the document's (a PR/FAQ's
    sections repeat its text, so they are not counted twice)."""
    counts = QuoteCounts()
    checked = check_quotes(content, evidence, allowed, language, counts)
    sections = {key: check_quotes(value, evidence, allowed, language) if isinstance(value, str) else value
                for key, value in analysis.items()}
    return checked, sections, counts


def marker_language(text: str) -> str | None:
    """The language of the first illustrative mark ``text`` holds (a version's, which a revision's marks follow),
    None when it holds none."""
    found = [(at, language) for language, marker in ILLUSTRATIVE_MARKERS.items() if (at := text.find(marker)) >= 0]
    return min(found)[1] if found else None


def _line_context(text: str, start: int, end: int) -> tuple[str, str]:
    """The rest of the line before ``start`` and after ``end`` in ``text``."""
    line_end = text.find('\n', end)
    return text[text.rfind('\n', 0, start) + 1:start], text[end:line_end if line_end >= 0 else len(text)]


def checked_changes(previous: str, changes: Sequence[Mapping[str, Any]], evidence: Sequence[tuple[str, str]],
                    allowed: Collection[str], language: str | None = None) -> list[dict[str, Any]]:
    """A revision's grounded changes (each ``before`` occurs once in ``previous``) with the quotations of each
    ``after`` checked in its line's context: a new one attributed or marked illustrative, a carried one as the earlier
    version left it."""
    carried = carried_quotes(previous)
    checked = []
    for change in changes:
        start = previous.find(str(change['before']))
        if start < 0 or in_code(previous, start):
            # A change that starts in code is checked only in the whole revised document (``checked_revision``).
            checked.append(dict(change))
            continue
        context = _line_context(previous, start, start + len(str(change['before'])))
        checked.append({**change, 'after': check_quotes(str(change['after']), evidence, allowed, language,
                                                        carried=carried, context=context)})
    return checked


def checked_revision(previous: str, revised: str, evidence: Sequence[tuple[str, str]], allowed: Collection[str],
                     language: str | None = None) -> tuple[str, QuoteCounts]:
    """The revised document with every quotation checked as ``checked_changes`` does (it holds no change that did
    not go through it, so this adds only what a change's context hid), and its counts: ``carried`` the quotations
    ``previous`` held, ``verbatim`` and ``illustrative`` the revision's own."""
    counts = QuoteCounts()
    return check_quotes(revised, evidence, allowed, language, counts, carried=carried_quotes(previous)), counts


def _rank(state: Carried) -> int:
    """Which of two documents' states of one quotation a merge keeps: the higher (marked 2, cited 1, bare 0)."""
    return 2 if state.illustrative else 1 if state.citation else 0


def merged_carried(sources: Iterable[str]) -> dict[str, Carried]:
    """The quotations of the documents a merge merged that they marked or cited, by their words: an illustrative mark
    wins over a citation when two documents disagree (the conservative reading), else the first citation. One they
    left bare is not carried: its words were never checked, so the merge judges it as its own."""
    states: dict[str, Carried] = {}
    for text in sources:
        for key, state in carried_quotes(text).items():
            if _rank(state) > _rank(states.get(key, Carried())):
                states[key] = state
    return states


def checked_merge(sources: Sequence[str], merged: str, evidence: Sequence[tuple[str, str]], allowed: Collection[str],
                  language: str | None = None) -> tuple[str, QuoteCounts]:
    """A merged PR/FAQ or PRD (jobs/document_merger; 8.00.00, Q3) with every quotation checked: one the merged
    documents marked or cited (``merged_carried``) keeps its mark or citation (a citation only of a review ``allowed``
    lists), any other is judged against the reviews the merge prompt held; ``carried`` counts the first."""
    counts = QuoteCounts()
    return check_quotes(merged, evidence, allowed, language, counts, carried=merged_carried(sources)), counts


def without_quote_counts(row: Mapping[str, Any]) -> dict[str, Any]:
    """``row`` with no quotation counts on its methodology block, its other keys kept (8.00.00, Q3). A person's save
    or restore (shared/document_history.py) makes a version from ``row`` whose text the counts may no longer describe,
    and the reviews they were checked against are not stored on a version (their text stays where retention and erasure
    reach it), so they cannot be counted again: no numbers rather than stale ones. The person's text is never marked."""
    block = row.get('methodology')
    if not isinstance(block, Mapping) or QUOTES_FIELD not in block:
        return dict(row)
    return {**row, 'methodology': {key: value for key, value in block.items() if key != QUOTES_FIELD}}


def with_quote_counts(block: Mapping[str, Any], counts: QuoteCounts | None) -> dict[str, Any]:
    """The methodology block with the quotations' counts (``QUOTES_FIELD``); an empty block (none was recorded) or no
    counts (nothing checked) left as it is."""
    if not block or counts is None:
        return dict(block)
    return {**block, QUOTES_FIELD: counts.as_block()}
