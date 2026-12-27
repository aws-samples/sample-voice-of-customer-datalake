"""A review's sentences as the engineering write rules match them, and the hashes a run keeps of them instead of the
text (8.00.00, TENETS.md D4; docs/autonomous-engineering.md "What the write rules compare").

The broker refuses a write that quotes a review the run cited (engineering/connectors/write_policy.py
``text_refusals``): a sentence of the review, case, spacing and punctuation aside, on whole words. The run never holds
the review's text: when a trigger starts it from reviews (shared/engineering_agent_runs.py ``feedback_of``) it keeps,
per review, the hash of each sentence long enough to be its own words (``review_hashes``: ``<words>:<32 hex>``, the
sha256 of the sentence's normalised words), on its ``META``'s ``feedback`` beside the ids, and the broker matches a
write's text against them (``quotes_hashed``). An erased review's hashes go with its id (jobs/retention/
engineering_lineage.py). Shared by the agents' heartbeat, which hashes, and the broker, which matches.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata
from collections.abc import Iterable
from typing import Final

#: Punctuation is dropped before matching, so a quote without its full stop or inside quotation marks still matches.
_NOT_WORD: Final = re.compile(r'[^\w\s]')
#: A review splits into sentences at a full stop, ! or ? and at every line break (a review written in lines with no
#: full stops is matched line by line).
_SENTENCE_END: Final = re.compile(r'(?<=[.!?])\s+|\n+')
#: A review sentence shorter than this is too common a phrase to match on ("Great app").
MIN_REVIEW_MATCH: Final = 24
#: A kept sentence's hash: its word count and the first 32 hex digits of the sha256 of its words.
SENTENCE_HASH_RE: Final = re.compile(r'[1-9]\d{0,3}:[0-9a-f]{32}')
#: The sentences one review keeps at most (its first, of its original and its normalised text together).
MAX_HASHED_SENTENCES: Final = 20
#: Where a run keeps them: its ``META``'s ``feedback.review_hashes``, ``{feedback_id: [hash, …]}``.
REVIEW_HASHES_FIELD: Final = 'review_hashes'
_HASH_HEX: Final = 32


def normalise(text: str) -> str:
    """Words only: case, punctuation, whitespace, compatibility forms (NFKC: full-width letters, ligatures) and
    invisible format characters (Unicode Cf: zero-width spaces and joiners, bidi marks) aside, padded so a match is
    on whole words."""
    visible = ''.join(c for c in unicodedata.normalize('NFKC', text) if unicodedata.category(c) != 'Cf')
    return f" {' '.join(_NOT_WORD.sub(' ', visible.casefold()).split())} "


def sentences(review: str) -> list[str]:
    """The review's sentences long enough to be its own words, normalised."""
    return [s for s in (normalise(part) for part in _SENTENCE_END.split(review)) if len(s.strip()) >= MIN_REVIEW_MATCH]


def _digest(words: str) -> str:
    return hashlib.sha256(words.encode('utf-8')).hexdigest()[:_HASH_HEX]


def review_hashes(*texts: object) -> list[str]:
    """The hashes of a review's sentences (``SENTENCE_HASH_RE``), of each text given (its original and its normalised
    text), each once, at most ``MAX_HASHED_SENTENCES``; a text that is not a string has none."""
    found: list[str] = []
    for text in texts:
        if not isinstance(text, str):
            continue
        for sentence in sentences(text):
            words = sentence.split()
            hashed = f'{len(words)}:{_digest(" ".join(words))}'
            if hashed not in found:
                found.append(hashed)
            if len(found) >= MAX_HASHED_SENTENCES:
                return found
    return found


def quotes_hashed(text: str, hashes: Iterable[str]) -> bool:
    """Whether ``text`` holds a sentence one of ``hashes`` names, on whole words (as ``sentence in normalise(text)``
    for its text); a hash not of ``SENTENCE_HASH_RE``'s form is skipped."""
    wanted: dict[int, set[str]] = {}
    for hashed in hashes:
        if SENTENCE_HASH_RE.fullmatch(hashed):
            count, digest = hashed.split(':')
            wanted.setdefault(int(count), set()).add(digest)
    if not wanted:
        return False
    words = normalise(text).split()
    return any(_digest(' '.join(words[start:start + count])) in digests
               for count, digests in wanted.items() for start in range(len(words) - count + 1))
