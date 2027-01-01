"""The quotations a generated PR/FAQ or PRD holds, checked against the reviews its prompts held (8.00.00, Q1;
TENETS.md tenet 2; docs/project-workspace.md → Lineage, "Its quotations are checked").

The live demo runs found generated documents quoting customers who never said the words (a press release's customer
quote written in a persona's voice, read as testimony) and a PRD copying a reviewer's words with nothing saying whose
they were. The prompts ask for word-for-word quotes (api/prompts/prfaq-generation.json, prd-generation.json); this is
the check after generation, deterministic, that does not rest on the model having listened:

- **A quotation** is a passage between a pair of quotation marks on one line (``"…"``, ``“…”``, ``„…“``, ``«…»``,
  ``「…」``, ``『…』``) of at least ``MIN_QUOTE_WORDS`` words, or ``MIN_CJK_CHARS`` letters in a script written
  without spaces. Shorter ones (a button's label, a term) are not read as quotes.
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

Pure functions, no AWS.
"""
from __future__ import annotations

import re
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

from shared.feedback import REVIEW_BLOCK_MARKER
from shared.review_quotes import WORD

__all__ = ['checked_document', 'quote_evidence', 'received_quote_evidence', 'with_quote_counts']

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

    def as_block(self) -> dict[str, int]:
        return {'checked': self.checked, 'verbatim': self.verbatim, 'illustrative': self.illustrative}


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


def check_quotes(text: str, evidence: Sequence[tuple[str, str]], allowed: Collection[str],
                 language: str | None = None, counts: QuoteCounts | None = None) -> str:
    """``text`` with each quotation checked (the module docstring): a verbatim one attributed, any other marked
    illustrative; ``counts``, when given, adds what it saw."""
    tally = counts if counts is not None else QuoteCounts()
    marker = _marker(language)
    parts: list[str] = []
    end = 0
    for match in _QUOTATION.finditer(text):
        body = next(group for group in match.groups() if group is not None)
        if not _is_quotation(body):
            continue
        tally.checked += 1
        line_end = text.find('\n', match.end())
        line_rest = text[match.end():line_end if line_end >= 0 else len(text)]
        ids = _sources(body, evidence)
        if ids is not None:
            tally.verbatim += 1
            line_start = text.rfind('\n', 0, match.start()) + 1
            added = _citation_to_add(ids, allowed, line_rest, text[line_start:].startswith('#'))
        else:
            tally.illustrative += 1
            added = '' if _already_marked(line_rest) else f' {marker}'
        parts += [text[end:match.end()], added]
        end = match.end()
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


def with_quote_counts(block: Mapping[str, Any], counts: QuoteCounts | None) -> dict[str, Any]:
    """The methodology block with the quotations' counts (``QUOTES_FIELD``); an empty block (none was recorded) or no
    counts (nothing checked) left as it is."""
    if not block or counts is None:
        return dict(block)
    return {**block, QUOTES_FIELD: counts.as_block()}
