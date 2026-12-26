"""Where a review is cited or quoted in a person's assistant conversation or memory, and its removal (8.00.00, W7b
item 6; TENETS.md D5; docs/source-policies.md "Erasure", docs/memory.md "Erasure").

What cites a review (``cited_ids``): a stored value that names its id, walked whole (an assistant session's
``messages_json`` holds JSON, a tool's content holds more JSON as text, cut at 4,000 characters when stored):

- a mapping's ``feedback_id`` (a review's record in a tool result, a source card), ``feedback_ids`` (a list of ids) or
  ``feedbackId`` (the review on screen, a session's page);
- a ``[fb:<id>]`` citation in text (the persona focus groups', the voice transcripts');
- in text that holds JSON, the JSON it holds; in text that holds cut JSON, each ``"feedback_id": "<id>"`` in it.

What quotes a review (``QuoteGrams``): a run of ``RUN_WORDS`` (6) words of its text, or the whole text when it is
shorter (``MIN_WORDS``, 3, or more words; shorter is no quote), compared as words, lower-cased, whatever the spacing
and punctuation between them. The review's text is not kept for that: an erasure keeps one hash per run
(``grams``: sha256 of the review id and the run, cut to 16 hex characters, at most ``MAX_GRAMS``), so a later reader
of the hashes can find the quote, never read it.

What its removal does (``redact``): a mapping citing the review becomes ``{"erased": true}`` (its record, every field
of it, the model's summary of it too); the id leaves every ``feedback_ids`` list, a ``feedbackId`` naming it goes; each quote, and each ``[fb:<id>]``,
becomes ``ERASED_TEXT``; in cut JSON, the id itself becomes ``ERASED_TEXT`` too. A reworded or translated sentence of
the review is not a quote: it stays, and the artifact says ``erased_evidence``.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

#: The fields of a feedback item that hold its words (shared/feedback_catalogue.py; the processor writes them).
REVIEW_TEXT_FIELDS: Final = ('original_text', 'translated_text', 'text', 'title', 'direct_customer_quote',
                             'problem_summary')
RUN_WORDS: Final = 6
MIN_WORDS: Final = 3
MAX_GRAMS: Final = 2000
ERASED_TEXT: Final = '[removed: erased review]'
ERASED_RECORD: Final = {'erased': True}
ID_FIELD: Final = 'feedback_id'
IDS_FIELD: Final = 'feedback_ids'
#: The page a conversation was held on (its ``page_json``: the review on screen): cited, and the key removed.
PAGE_ID_FIELD: Final = 'feedbackId'
#: The longest id an index row is kept for (as the briefs' index).
MAX_ID_CHARS: Final = 256

#: A word: a run of letters and digits (shared/scope_names.py reads names by it too).
WORD: Final = re.compile(r'[^\W_]+', re.UNICODE)
_CITATION: Final = re.compile(r'\[fb:([A-Za-z0-9_\-:.]{1,256})\]')
_CUT_JSON_ID: Final = re.compile(r'\\*"feedback_id\\*"\s*:\s*\\*"([^"\\]{1,256})')


def _usable(value: object) -> bool:
    return isinstance(value, str) and 0 < len(value) <= MAX_ID_CHARS


def _json_of(text: str) -> tuple[bool, Any]:
    """``(True, value)`` when ``text`` is JSON of an object or a list, else ``(False, None)``."""
    stripped = text.lstrip()
    if not stripped.startswith(('{', '[')):
        return False, None
    try:
        return True, json.loads(text)
    except ValueError:
        return False, None


def _ids_in_text(text: str) -> list[str]:
    parsed, value = _json_of(text)
    if parsed:
        return cited_ids(value)
    found = _CITATION.findall(text)
    if '"feedback_id' in text or '\\"feedback_id' in text:
        found += _CUT_JSON_ID.findall(text)
    return found


def _ids_walk(value: object, out: list[str]) -> None:
    if isinstance(value, str):
        out.extend(_ids_in_text(value))
    elif isinstance(value, Mapping):
        out.extend(str(value[name]) for name in (ID_FIELD, PAGE_ID_FIELD) if _usable(value.get(name)))
        listed = value.get(IDS_FIELD)
        if isinstance(listed, list):
            out.extend(one for one in listed if _usable(one))
        for inner in value.values():
            _ids_walk(inner, out)
    elif isinstance(value, list):
        for inner in value:
            _ids_walk(inner, out)


def cited_ids(value: object) -> list[str]:
    """Every review id ``value`` cites (the module docstring), once each, in the order met."""
    out: list[str] = []
    _ids_walk(value, out)
    return list(dict.fromkeys(one for one in out if _usable(one)))


def _words(text: str) -> list[re.Match[str]]:
    """The text's words with their places: runs of letters and digits, as shared/scope_names.py reads names (``WORD``)."""
    return list(WORD.finditer(text))


def _gram_hash(feedback_id: str, words: Sequence[str]) -> str:
    joined = ' '.join(word.lower() for word in words)
    return hashlib.sha256(f'{feedback_id}\u0000{joined}'.encode()).hexdigest()[:16]


def quote_grams(feedback_id: str, texts: Iterable[str]) -> list[str]:
    """The hashed runs of the review's ``texts`` (``{length}:{hash}``, at most ``MAX_GRAMS``): what a reader needs to
    find its quotes, never its words."""
    grams: list[str] = []
    for text in texts:
        words = [match.group(0) for match in _words(text)]
        if len(words) < MIN_WORDS:
            continue
        size = min(RUN_WORDS, len(words))
        grams.extend(f'{size}:{_gram_hash(feedback_id, words[i:i + size])}' for i in range(len(words) - size + 1))
    return list(dict.fromkeys(grams))[:MAX_GRAMS]


def review_texts(item: Mapping[str, Any]) -> list[str]:
    """The feedback item's words (``REVIEW_TEXT_FIELDS``), the non-empty ones."""
    return [value for name in REVIEW_TEXT_FIELDS if isinstance(value := item.get(name), str) and value.strip()]


@dataclass(frozen=True)
class QuoteGrams:
    """One erased review as a remover sees it: its id and its hashed runs (``quote_grams``)."""

    feedback_id: str
    grams: frozenset[str]
    #: The run lengths the grams hold (read once, at ``of``): each is slid over a text once.
    sizes: frozenset[int]

    @classmethod
    def of(cls, feedback_id: str, grams: Iterable[object]) -> QuoteGrams:
        kept = frozenset(one for one in grams if isinstance(one, str))
        heads = (gram.partition(':')[0] for gram in kept)
        return cls(feedback_id, kept, frozenset(int(head) for head in heads
                                                if head.isdigit() and MIN_WORDS <= int(head) <= RUN_WORDS))

    def quote_spans(self, text: str) -> list[tuple[int, int]]:
        """The character spans of ``text`` that quote the review, merged."""
        words = _words(text)
        covered = [False] * len(words)
        for size in self.sizes:
            for i in range(len(words) - size + 1):
                if f'{size}:{_gram_hash(self.feedback_id, [m.group(0) for m in words[i:i + size]])}' in self.grams:
                    covered[i:i + size] = [True] * size
        spans: list[tuple[int, int]] = []
        for index, match in enumerate(words):
            if not covered[index]:
                continue
            if spans and index > 0 and covered[index - 1]:
                spans[-1] = (spans[-1][0], match.end())
            else:
                spans.append((match.start(), match.end()))
        return spans

    def strip_text(self, text: str, *, cut_json: bool = False) -> tuple[str, int]:
        """``text`` without the review's quotes and ``[fb:<id>]`` citations (and, in cut JSON, its id): the text and
        how many it removed."""
        hits = 0
        for start, end in reversed(self.quote_spans(text)):
            text = f'{text[:start]}{ERASED_TEXT}{text[end:]}'
            hits += 1
        citation = f'[fb:{self.feedback_id}]'
        if citation in text:
            hits += text.count(citation)
            text = text.replace(citation, ERASED_TEXT)
        if cut_json:
            pattern = re.compile(rf'(?<![A-Za-z0-9_\-]){re.escape(self.feedback_id)}(?![A-Za-z0-9_\-])')
            text, count = pattern.subn(ERASED_TEXT, text)
            hits += count
        return text, hits


def _redact_text(text: str, review: QuoteGrams) -> tuple[str, int]:
    parsed, value = _json_of(text)
    if parsed:
        redacted, hits = redact(value, review)
        return (json.dumps(redacted, ensure_ascii=False), hits) if hits else (text, 0)
    cut = '"feedback_id' in text or '\\"feedback_id' in text
    return review.strip_text(text, cut_json=cut)


def redact(value: Any, review: QuoteGrams) -> tuple[Any, int]:
    """``value`` without the review (the module docstring): the value and how many removals it made (0: unchanged,
    the value itself returned)."""
    if isinstance(value, str):
        return _redact_text(value, review)
    if isinstance(value, Mapping):
        if value.get(ID_FIELD) == review.feedback_id:
            return dict(ERASED_RECORD), 1
        hits, out = 0, {}
        for name, inner in value.items():
            if name == PAGE_ID_FIELD and inner == review.feedback_id:
                hits += 1
                continue
            if name == IDS_FIELD and isinstance(inner, list) and review.feedback_id in inner:
                out[name] = [one for one in inner if one != review.feedback_id]
                hits += 1
                continue
            out[name], found = redact(inner, review)
            hits += found
        return (out, hits) if hits else (value, 0)
    if isinstance(value, list):
        pairs = [redact(inner, review) for inner in value]
        hits = sum(found for _, found in pairs)
        return ([inner for inner, _ in pairs], hits) if hits else (value, 0)
    return value, 0
