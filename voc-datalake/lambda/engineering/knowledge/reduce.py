"""The reduce step: a package's notes become its seven documents; the root package's are the repository's overview.

- **Merge.** Within one document, notes making the same claim (``Note.key``: case, spacing and the final full stop
  aside) become one claim with the union of their citations (at most ``MAX_CITATIONS``, in order).
- **Kept unless learned again** (7.186.00). A document the refresh's notes do not touch (no note of its kind for the
  package) is the previous version's as it was: its claims, their citations (as of the commit that version was built
  from, not checked again) and its flags. Only a document the refresh learned something for is built from its notes
  (and then wholly from them, people's edits aside), so a document it learned nothing for is never blanked.
- **What a refresh kept and dropped is shown** (7.210.00), when the refresh names the version it starts from
  (``base``, ``refresh.publish_refresh``): a kept document (with claims) names the version and commit its claims come
  from (``Pack.kept``, carried through each refresh that keeps it again, so it names where they first came from); a
  document learned again lists the previous version's machine claims the refresh did not find again
  (``Pack.dropped``, under "Dropped since version N", as flagged claims are); and a kept citation that the refresh's
  commit no longer holds (``check``: the Understand flow's, which has the repository's files; a deleted file or a
  line past its end) is marked in its footnote (``Pack.stale``). None of it is applied: it is for the approver.
- **A cited claim a refresh contradicts is kept** (the owner's 08:40, KB P2). In a document the refresh learns again,
  a previous machine claim it does not say again, on a subject it does speak to (so it says something else there),
  stays when it is cited and its citations are not known gone (``check``); the refreshed claims on that subject are
  flagged against it (``Flagged.since``: the version the refresh starts from), not applied, with both claims'
  citations shown.
  A subject is contested only when the refresh says something new on it, and a claim the previous version made on
  that same subject, said again, is applied beside the kept one, never flagged; a claim without a subject contradicts
  nothing.
- **A likely rewording no longer contests a kept claim** (7.218.00, the b- check's P3). The kept claim always stays;
  what is new on its subject is settled in turn (``_settled``):
  - when it ``opposes`` the kept claim (a negation, a quantifier of another class, another value on the same word or
    a word of ``OPPOSITES``), it is flagged as before;
  - with no live citation, it is left out, unflagged;
  - when every claim of it is the ``same_fact`` as a kept one (one shared value, two shared content words, the same
    numbers), it is a likely rewording: never applied, never flagged, listed beside the kept claim for the approver
    (``Pack.reworded``, "Said again in other words by this refresh"): approving keeps the kept claim and the new
    wording is not applied (a draft is approved or rejected, never edited).
    A word-level rule cannot tell "reads" from "writes", so it never replaces a claim on its own reading;
  - else the subject is contested as before. Each refreshed claim is then flagged against each kept claim on
    the subject, the pair saying whether it ``opposes`` it ("contradicts") or only differs from it ("differs from
    version N's claim on this subject", ``Flagged.opposed``; the Mac's b- check of 7.223.00): either stays in the
    flagged section, never applied.
  People's edits are outside this rule: on an edit's subject any other claim is flagged against the edit, as before.
- **A kept claim said again under another subject** (the Mac's b- check of 7.225.00, ``_renamed``): a previous machine
  claim the refresh did not find again pairs with a claim new to this refresh under another subject when both say
  the same fact (``same_fact``, not ``opposes``) and share a cited line. The kept claim stays, the new one is listed
  beside it (``Pack.reworded``), never applied; one to one, uncited claims never, nor a kept claim the refresh's
  commit no longer holds (``check``, where given).
- **Human edits win.** The claims a person wrote (``Note.author``) are carried from the version the refresh starts
  from. A refreshed claim saying what an edit says adds its citations to the edit; a refreshed claim on the same
  ``subject`` that says something else **contradicts** the edit: it is flagged (``Pack.flagged``, shown for review
  in the version's ``pack.json`` and its documents), never applied. A claim without a subject contradicts nothing.
- **Deterministic.** Claims are ordered by subject (those without one last), then by their key; footnotes are
  numbered by first use within a document. The same notes on the same previous version always render the same
  bytes, so a refresh whose notes did not change renders documents equal to the last version's.

The overview is the root package's pack (``.``: the files no package holds, CI and repository-wide notes) with
the table of every package, its kinds and its owners at the top of its architecture document.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, Final

from engineering.knowledge.notes import (
    KINDS,
    MAX_CITATIONS,
    MAX_CLAIM,
    CitationRules,
    Note,
    safe_text,
    subject_of,
)
from engineering.knowledge.render_docs import ESCAPED as _ESCAPED
from engineering.knowledge.render_docs import PACK_SCHEMA, TITLES
from engineering.knowledge.workspaces import KINDS as PACKAGE_KINDS
from engineering.knowledge.workspaces import ROOT, Package
from engineering.runtime.outputs import CAMEL, cited_span
from engineering.workspace.layout import SHA

#: (7.218.00) What tells an opposing claim from a rewording (``opposes``). English only: the claims a mapper writes
#: are English (mapper.SYSTEM), and a claim in another language opposes nothing it does not share a value with.
#: (a) Negations, counted per clause.
NEGATIONS: Final = frozenset({'not', 'no', 'never', 'none', 'nothing', 'neither', 'nor', 'without', 'cannot'})
#: (b) Quantifiers by class; a quantifier governs the next content word.
QUANTIFIERS: Final = {
    **dict.fromkeys(('all', 'every', 'each', 'always'), 'all'),
    **dict.fromkeys(('none', 'no', 'never', 'nothing'), 'none'),
    **dict.fromkeys(('only', 'solely', 'alone'), 'only'),
    **dict.fromkeys(('some', 'most', 'few', 'several', 'sometimes', 'often', 'rarely'), 'some'),
}
#: Words that carry no content: never shared words, never a quantifier's word or a value's anchor.
STOP_WORDS: Final = frozenset((
    'a', 'an', 'the', 'and', 'or', 'but', 'if', 'so', 'as', 'than', 'then', 'that', 'this', 'these', 'those', 'which',
    'who', 'whom', 'whose', 'what', 'when', 'where', 'while', 'there', 'here', 'it', 'its', "it's", 'they', 'them',
    'their', 'theirs', 'he', 'she', 'his', 'her', 'we', 'our', 'you', 'your', 'i', 'me', 'my', 'is', 'are', 'was',
    'were', 'be', 'been', 'being', 'am', 'do', 'does', 'did', 'done', 'has', 'have', 'had', 'having', 'can', 'could',
    'will', 'would', 'shall', 'should', 'may', 'might', 'must', 'of', 'in', 'on', 'at', 'to', 'for', 'from', 'by',
    'with', 'into', 'onto', 'over', 'under', 'via', 'per', 'about', 'through', 'across', 'after', 'before', 'between',
    'up', 'down', 'out', 'off', 'also', 'too', 'very', 'just', 'own', 'same', 'other', 'such', 'any', 'both',
    'either', 'one', 'ones', 'itself', 'themselves'
))
#: (a) How many content words two clauses share before their polarity is compared.
MIN_SHARED_WORDS: Final = 2
#: (d) Words that say the opposite of each other: one claim saying one and the other its pair opposes.
OPPOSITES: Final = (
    ('on', 'off'), ('before', 'after'), ('required', 'optional'), ('enabled', 'disabled'), ('enable', 'disable'),
    ('sync', 'async'), ('synchronous', 'asynchronous'), ('true', 'false'), ('may', 'must'), ('public', 'private'),
    ('allowed', 'forbidden'), ('allow', 'forbid'), ('mutable', 'immutable'), ('inside', 'outside'),
    ('above', 'below'), ('first', 'last'), ('minimum', 'maximum'), ('include', 'exclude'), ('included', 'excluded'),
    ('internal', 'external'), ('open', 'closed'), ('accept', 'reject'), ('accepted', 'rejected'),
    ('increase', 'decrease'), ('blocking', 'non-blocking'), ('strict', 'lenient'), ('open', 'close'))
#: The listed words, looked up before a word is stemmed (``always`` stays ``always``).
_LISTED: Final = STOP_WORDS | NEGATIONS | QUANTIFIERS.keys()
#: Curly quotes as a mapper may write them (U+2019, U+2018), read as the plain apostrophe: "aren't" either way.
_QUOTES: Final = str.maketrans({chr(0x2019): "'", chr(0x2018): "'"})
_TOKEN: Final = re.compile(r"\.?[A-Za-z0-9_][A-Za-z0-9_./'-]*(?:\(\))?")
_CLAUSE: Final = re.compile(r';|:\s|\.(?=\s|\Z)')
_NUMBER: Final = re.compile(r'\d+(?:\.\d+)*')
_FILE: Final = re.compile(r'\.(?:py|ts|tsx|js|mjs|rs|java|kt|go|rb|md|json|toml|ya?ml|cfg|ini|txt|sh)\Z')


def _token(raw: str) -> tuple[str, str]:
    """A token's kind (``word``, ``number``, ``path``, ``code``) and its normal form (a word stemmed)."""
    text = raw.lower().rstrip(".'-")
    text = text.removesuffix("'s")
    if _NUMBER.fullmatch(text):
        return 'number', text
    if '/' in text or _FILE.search(text):
        return 'path', text
    if (text.endswith('()') or '_' in text or text.startswith('.') or '.' in text
            or CAMEL.search(raw) is not None):
        return 'code', text.removesuffix('()')
    if text.endswith("n't"):
        return 'word', 'not'
    if text in _LISTED:
        return 'word', text
    if len(text) > 4 and text.endswith('ed'):
        text = text[:-2]
    elif len(text) > 3 and text.endswith('s') and not text.endswith('ss'):
        text = text[:-1]
    return 'word', text


@dataclass(frozen=True)
class _Clause:
    content: frozenset[str]
    #: (a) the content words a negation governs: those after it, to the clause's end.
    negated: frozenset[str]
    #: (b) each quantified word's quantifier classes; (c) each anchor's values, by kind.
    quantified: Mapping[str, frozenset[str]]
    values: Mapping[tuple[str, str], frozenset[str]]


def _clause(text: str) -> _Clause:
    tokens = [_token(raw) for raw in _TOKEN.findall(text)]
    content = frozenset(word for kind, word in tokens if kind != 'word' or word not in _LISTED)
    first = next((i for i, (kind, word) in enumerate(tokens) if kind == 'word' and word in NEGATIONS), len(tokens))
    negated = frozenset(word for kind, word in tokens[first + 1:] if kind != 'word' or word not in _LISTED)
    quantified: dict[str, set[str]] = {}
    values: dict[tuple[str, str], set[str]] = {}
    anchor = ''
    for index, (kind, word) in enumerate(tokens):
        if kind == 'word' and word in QUANTIFIERS:
            governed = next((w for _k, w in tokens[index + 1:] if w not in _LISTED), '')
            if governed:
                quantified.setdefault(governed, set()).add(QUANTIFIERS[word])
        elif kind != 'word':
            if anchor:
                values.setdefault((anchor, kind), set()).add(word)
        elif word not in _LISTED:
            anchor = word
    return _Clause(content, negated, {w: frozenset(c) for w, c in quantified.items()},
                   {a: frozenset(v) for a, v in values.items()})


def _clauses(claim: str) -> list[_Clause]:
    return [_clause(part) for part in _CLAUSE.split(claim.translate(_QUOTES)) if part.strip()]


def _words(claim: str) -> set[str]:
    """``claim``'s words for ``OPPOSITES``: each as written, lower-cased, and its stem (``enables`` is ``enable``)."""
    raws = _TOKEN.findall(claim.translate(_QUOTES))
    return {raw.lower().rstrip(".'-") for raw in raws} | {word for kind, word in map(_token, raws) if kind == 'word'}


def _tokens(claim: str) -> list[tuple[str, str]]:
    return [_token(raw) for raw in _TOKEN.findall(claim.translate(_QUOTES))]


def same_fact(claim: str, kept: str) -> bool:
    """(7.218.00) Evidence that ``claim`` is ``kept`` in other words, beyond its not opposing it: the two name one same
    value (a number or version, a path, a code identifier), share at least ``MIN_SHARED_WORDS`` content words, and
    name the same numbers (``MAX_RETRIES is 3`` is never ``MAX_RETRIES is 5`` reworded)."""
    ours, theirs = _tokens(claim), _tokens(kept)
    values = {w for k, w in ours if k != 'word'}, {w for k, w in theirs if k != 'word'}
    numbers = {w for k, w in ours if k == 'number'}, {w for k, w in theirs if k == 'number'}
    content = ({w for k, w in ours if k != 'word' or w not in _LISTED},
               {w for k, w in theirs if k != 'word' or w not in _LISTED})
    return (bool(values[0] & values[1]) and len(content[0] & content[1]) >= MIN_SHARED_WORDS
            and numbers[0] == numbers[1])


def _pooled(parts: Iterable[Mapping[Any, frozenset[str]]]) -> dict[Any, set[str]]:
    """Each key's sets over a claim's clauses, joined: a word's quantifier classes, an anchor's values."""
    pooled: dict[Any, set[str]] = {}
    for part in parts:
        for key, found in part.items():
            pooled.setdefault(key, set()).update(found)
    return pooled


def opposes(claim: str, kept: str) -> bool:
    """(7.218.00) ``claim`` asserts the opposite of ``kept``, not the same in other words: (a) a clause of each shares at
    least ``MIN_SHARED_WORDS`` content words, one of which one negates and the other does not (a word is negated when
    one of ``NEGATIONS`` comes before it in its clause; a clause ends at ``;``, ``: `` or a full stop); (b) the same
    word is governed by quantifiers of other classes in the two (``QUANTIFIERS``: all, none, only, some); or (c) the
    same anchor (the content word before a value) carries values of one kind (a number, a version, a path, a code
    identifier) that the two never share; or (d) one says a word of ``OPPOSITES`` and the other its pair. Pure,
    English only."""
    said, kept_said = _words(claim), _words(kept)
    for word, other in OPPOSITES:
        for one, two in ((said, kept_said), (kept_said, said)):
            if word in one and other not in one and other in two and word not in two:
                return True
    ours, theirs = _clauses(claim), _clauses(kept)
    for one in ours:
        for other in theirs:
            shared = one.content & other.content
            if len(shared) >= MIN_SHARED_WORDS and any((w in one.negated) != (w in other.negated) for w in shared):
                return True
    words, kept_words = _pooled(c.quantified for c in ours), _pooled(c.quantified for c in theirs)
    if any(w in kept_words and classes != kept_words[w] for w, classes in words.items()):
        return True
    values, kept_values = _pooled(c.values for c in ours), _pooled(c.values for c in theirs)
    return any(anchor in kept_values and not found & kept_values[anchor] for anchor, found in values.items())


@dataclass(frozen=True)
class Flagged:
    """A refreshed claim that contradicts a claim kept over it (or, ``opposed`` False, only differs from it on its
    subject): a person's edit, or (``since``: its version, KB P2) a previous version's cited claim. Kept for review,
    not applied."""

    claim: Note
    #: The claim it contradicts, which stays.
    edit: Note
    #: The version the refresh started from, when the contradicted claim is a kept machine claim; 0 for a person's
    #: edit (or a version unknown).
    since: int = 0
    #: (the Mac's b- check of 7.223.00) Whether the refreshed claim ``opposes`` the kept one: False when it is only a
    #: different claim on the same subject, which may add to the kept claim or replace it with no cue a lexical rule
    #: reads, so it is shown as differing; still flagged, with the same weight, and never applied. A person's edit's
    #: flag, and one from before, reads as opposed.
    opposed: bool = True


@dataclass(frozen=True)
class Edit:
    """A person's claim; ``replaces``: the id of the claim it takes the place of (``''``: an added claim)."""

    note: Note
    replaces: str = ''


@dataclass(frozen=True)
class Origin:
    """A version a document's claims come from: its number and the commit it was built from."""

    version: int
    built_from: str


@dataclass(frozen=True)
class Pack:
    package: str
    #: Each of ``KINDS`` -> its claims, in order.
    documents: Mapping[str, tuple[Note, ...]]
    flagged: tuple[Flagged, ...] = ()
    #: The packages the overview lists (the root package's pack only).
    packages: tuple[Package, ...] = field(default=())
    #: (7.210.00) Each kept document's kind -> the version its claims come from.
    kept: Mapping[str, Origin] = field(default_factory=dict[str, Origin])
    #: The previous version's machine claims a document learned again did not find again, and that version.
    dropped: tuple[Note, ...] = ()
    dropped_since: int = 0
    #: The kept documents' citations the refresh's commit no longer holds.
    stale: tuple[str, ...] = ()
    #: (7.218.00) What the refresh said again in other words (``same_fact``, no opposition cue): each refreshed claim
    #: (``claim``) beside the kept claim it rewords (``edit``), which stands; never applied, never flagged.
    reworded: tuple[Flagged, ...] = ()

    def human_claims(self) -> list[Note]:
        return [note for kind in KINDS for note in self.documents.get(kind, ()) if note.author]


def _order(note: Note) -> tuple[bool, str, str]:
    return not note.subject, note.subject, note.key


def _with_citations(note: Note, citations: Iterable[str], refused: int = 0) -> Note:
    return replace(note, citations=tuple(sorted({*note.citations, *citations}))[:MAX_CITATIONS],
                   refused=max(note.refused, refused))


def _merged(notes: Iterable[Note]) -> list[Note]:
    by_key: dict[str, Note] = {}
    for note in notes:
        known = by_key.get(note.key)
        by_key[note.key] = note if known is None else _with_citations(known, note.citations, note.refused)
    return sorted(by_key.values(), key=_order)


def _pairs(notes: Iterable[Note]) -> frozenset[tuple[str, str]]:
    """Each claim's (key, subject): what the same claim on the same subject is (KB P2)."""
    return frozenset((n.key, n.subject) for n in notes)


def _document(mapped: Iterable[Note], edits: Iterable[Note], *, said_again: Collection[tuple[str, str]] = (),
              held_subjects: Collection[str] = ()) -> tuple[list[Note], list[Flagged]]:
    """``said_again`` (KB P2): the previous document's (key, subject) pairs; a refreshed claim it holds, on a subject a
    kept machine claim holds (``held_subjects``), is applied, never flagged against it (a claim true in both
    versions). The same text on another subject is a new claim there."""
    claims = {note.key: note for note in edits}
    edited_subjects = {note.subject: note.key for note in claims.values() if note.subject}
    contradicting: list[Note] = []
    for note in _merged(mapped):
        if note.key in claims:
            # (here the claim is a person's edit: a held machine claim is one the refresh did not say again,
            # ``_contested``. The edit takes the refresh's citations, never its refused-citations mark: it is the
            # person's claim, not a mapper's; round 1)
            claims[note.key] = _with_citations(claims[note.key], note.citations)
        elif note.subject in edited_subjects and not ((note.key, note.subject) in said_again
                                                      and note.subject in held_subjects):
            contradicting.append(note)
        else:
            claims[note.key] = note
    flagged = [Flagged(note, claims[edited_subjects[note.subject]]) for note in contradicting]
    return sorted(claims.values(), key=_order), flagged


def reduce_package(package: str, notes: Iterable[Note], previous: Pack | None = None,
                   packages: Sequence[Package] = (), *, base: Origin | None = None,
                   check: Callable[[str], bool | None] | None = None) -> Pack:
    """``package``'s pack from its notes (others are ignored), keeping the human edits of ``previous`` and, for each
    document no note of the package's touches, ``previous``'s document as it was (its claims, citations and flags).
    ``base`` (7.210.00): the version ``previous`` is, so what was kept and dropped is marked (none: nothing marked);
    ``check(citation)``: whether the refresh's commit holds a kept citation (False: gone, marked; None: not known)."""
    own = [note for note in notes if note.package == package and note.kind in KINDS]
    # (the Mac's b- check of 7.223.00) only this refresh's claims carry the refused-citations mark: a claim kept from
    # an approved version was judged with it there
    previous = _unmarked(previous) if previous is not None else None
    edits = previous.human_claims() if previous is not None else []
    learned = {note.kind for note in own}
    documents: dict[str, tuple[Note, ...]] = {}
    flagged: list[Flagged] = []
    reworded: list[Flagged] = []
    kept: dict[str, Origin] = {}
    dropped: list[Note] = []
    stale: tuple[str, ...] = ()
    if previous is not None and base is not None and check is not None:
        # (asked before the contradictions' check below, so its read bounds go to the kept documents first)
        cited = dict.fromkeys(c for kind in KINDS if kind not in learned for n in previous.documents.get(kind, ())
                              for c in n.citations)
        stale = tuple(c for c in cited if check(c) is False)
    # (7.218.00) Every kind's kept claims checked before any refreshed claim's citations (``_settled``), so the check's
    # read bounds go to the kept claims first, as they did before.
    contested = {kind: _contested(previous, kind, [n for n in own if n.kind == kind], check,
                                  [e for e in edits if e.kind == kind])
                 for kind in KINDS if kind in learned} if previous is not None else {}
    for kind in KINDS:
        if previous is not None and kind not in learned:
            documents[kind] = tuple(previous.documents.get(kind, ()))
            flagged.extend(f for f in previous.flagged if f.claim.kind == kind)
            reworded.extend(f for f in previous.reworded if f.claim.kind == kind)
            if base is not None and documents[kind]:
                kept[kind] = previous.kept.get(kind, base)
            continue
        mapped = [n for n in own if n.kind == kind]
        own_edits = [e for e in edits if e.kind == kind]
        held = contested.get(kind, [])
        if previous is not None:
            mapped, said_in_other_words = _settled(held, mapped, _pairs(previous.documents.get(kind, ())), check,
                                                   base.version if base is not None else 0)
            reworded.extend(said_in_other_words)
        said_again = _pairs(previous.documents.get(kind, ())) if held and previous is not None else frozenset()
        claims, contradicted = _document(mapped, [*held, *own_edits], said_again=said_again,
                                         held_subjects={n.subject for n in held})
        flagged.extend(_against_each(contradicted, held, base.version if base is not None else 0))
        if previous is not None and base is not None:
            # (a claim found again but flagged, against an edit made since, was found: it is listed as flagged only)
            found = {claim.key for claim in claims} | {f.claim.key for f in contradicted}
            gone = [n for n in previous.documents.get(kind, ()) if not n.author and n.key not in found]
            # (only a claim new to this refresh may say a kept claim again: one the previous document holds, word for
            # word, was found again and stays; round 1)
            new = {n.key for n in mapped} - {n.key for n in previous.documents.get(kind, ())}
            claims, renamed, gone = _renamed(gone, claims, new, check, base.version)
            reworded.extend(renamed)
            dropped.extend(gone)
        documents[kind] = tuple(claims)
    return Pack(package, documents, tuple(flagged), tuple(packages) if package == ROOT else (), kept=kept,
                dropped=tuple(dropped), dropped_since=base.version if dropped and base is not None else 0,
                stale=stale, reworded=tuple(reworded))


def _unmarked(pack: Pack) -> Pack:
    """``pack`` with no claim marked as having had citations refused (``Note.refused``)."""
    return replace(pack, documents={kind: tuple(replace(n, refused=0) for n in notes)
                                    for kind, notes in pack.documents.items()})


def _contested(previous: Pack, kind: str, mapped: Sequence[Note], check: Callable[[str], bool | None] | None,
               edits: Sequence[Note]) -> list[Note]:
    """(KB P2) ``previous``'s machine claims of ``kind`` a refresh contradicts and that stay: cited, on a subject the
    refresh speaks to and no person's edit holds (an edit is what the subject says, and what the refresh is flagged
    against), not said again by it (another claim on that subject, so a contradiction), and no citation known gone
    (``check``, asked only for these). A claim the refresh says again is merged as before."""
    # (contested: a subject the refresh says something new on, not only what the previous document said there)
    before = _pairs(previous.documents.get(kind, ()))
    subjects = ({n.subject for n in mapped if n.subject and (n.key, n.subject) not in before}
                - {e.subject for e in edits if e.subject})
    said = {n.key for n in mapped}
    return [n for n in previous.documents.get(kind, ())
            if not n.author and n.citations and n.subject in subjects and n.key not in said
            and not (check is not None and any(check(c) is False for c in n.citations))]


def _live(note: Note, check: Callable[[str], bool | None] | None) -> bool:
    """``note`` has a citation not known gone at the refresh's commit."""
    return bool(note.citations) and not (check is not None and all(check(c) is False for c in note.citations))


def _settled(held: Sequence[Note], mapped: Sequence[Note], before: Collection[tuple[str, str]],
             check: Callable[[str], bool | None] | None, since: int) -> tuple[list[Note], list[Flagged]]:
    """(7.218.00) Each contested subject settled by what the refresh says there that is new (not in ``before``, the
    previous document's pairs). The kept claims always stay; what is new there, in turn:
    - any of it ``opposes`` a kept claim: contested as before (the refreshed claims are flagged against the kept);
    - none of it has a live citation (``_live``): it is left out, unflagged;
    - every claim of it is the ``same_fact`` as a kept claim: a likely rewording. It is left out of the document and
      listed beside the kept claim it rewords (``Pack.reworded``, ``since``), its claims with a live citation only;
      never applied, so a lexical rule's miss (reads against writes) never replaces a correct claim;
    - else contested as before.
    The refreshed claims applied (as flagged where contested), and the likely rewordings."""
    left_out: set[tuple[str, str]] = set()
    reworded: list[Flagged] = []
    for subject in dict.fromkeys(n.subject for n in held):
        kept = [n for n in held if n.subject == subject]
        new = [n for n in mapped if n.subject == subject and (n.key, n.subject) not in before]
        if any(opposes(n.claim, k.claim) for n in new for k in kept):
            continue
        # (asked only here: an opposed subject's refreshed citations are never checked)
        live = [n for n in new if _live(n, check)]
        matched = {n.key: next((k for k in kept if same_fact(n.claim, k.claim)), None) for n in new}
        if live and any(k is None for k in matched.values()):
            continue
        left_out.update((subject, n.key) for n in new)
        # (merged by key, as the document's claims are: one rewording said by two map tasks is listed once)
        reworded.extend(Flagged(n, kept_claim, since) for n in _merged(live)
                        if (kept_claim := matched[n.key]) is not None)
    return [n for n in mapped if (n.subject, n.key) not in left_out], reworded


def _cited_lines(citation: str) -> tuple[str, int, int] | None:
    """A ``path:line`` or ``path:first-last`` citation's path and first and last line, read by runtime/outputs.py
    ``cited_span``; None for a sha, a URL, any other shape or a span from line 0 (which names no line)."""
    span = cited_span(citation)
    return span if span is not None and span[1] > 0 else None


def _shares_line(claim: Note, kept: Note) -> bool:
    """``claim`` and ``kept`` cite one same line of one same file (their lines or spans overlap)."""
    theirs = [span for span in map(_cited_lines, kept.citations) if span is not None]
    return any(path == other and first <= other_last and other_first <= last
               for path, first, last in filter(None, map(_cited_lines, claim.citations))
               for other, other_first, other_last in theirs)


def _renamed(gone: Sequence[Note], claims: Sequence[Note], refreshed: Collection[str],
             check: Callable[[str], bool | None] | None, since: int) -> tuple[list[Note], list[Flagged], list[Note]]:
    """(the Mac's b- check of 7.225.00, where calculator v9 said v8's claims again under new subject names) Each
    previous machine claim the refresh did not find again (``gone``, in the previous document's order) that a claim new
    to this refresh (``refreshed``: their keys; never one the previous document holds word for word, nor a person's
    edit, which comes from it) says again under
    another subject: the same fact (``same_fact``,
    not ``opposes``) and a shared cited line (``_shares_line``), both. As on one subject (``_settled``), the kept claim
    stays and the refreshed one is left out and listed beside it (``Pack.reworded``), never applied. One to one: a
    kept claim takes the first such claim in the document's order, and a refreshed claim pairs once. A kept claim with
    no citation never pairs, nor one with a citation ``check`` says the refresh's commit no longer holds (with no
    check, as at a run's end whose mappers listed nothing (8.00.00: a mapper's listing gives one), the two tests
    decide). The document's claims, the pairs, and the
    claims still gone."""
    taken: set[str] = set()
    pairs: list[Flagged] = []
    left: list[Note] = []
    for kept in gone:
        match = next((n for n in claims if n.key in refreshed and n.key not in taken
                      and n.subject != kept.subject and _shares_line(n, kept) and same_fact(n.claim, kept.claim)
                      and not opposes(n.claim, kept.claim)), None)
        # (asked last, and only for a claim that would pair: a shared line already means the kept claim has a
        # citation. After the kept documents' and the refreshed claims' own questions, so under the check's read
        # bounds the answer may be "not known", which pairs, as a kept claim not known gone stays elsewhere)
        if match is None or (check is not None and any(check(c) is False for c in kept.citations)):
            left.append(kept)
            continue
        taken.add(match.key)
        pairs.append(Flagged(match, kept, since))
    if not pairs:
        return list(claims), pairs, left
    return sorted([n for n in claims if n.key not in taken] + [f.edit for f in pairs], key=_order), pairs, left


def _contradicts(claim: str, kept: str) -> bool:
    """(the Mac's b- check of 7.229.00) Whether a flagged pair reads "contradicts": ``opposes`` and not the
    ``same_fact``. When the two say the same fact by 7.218.00's evidence and oppose by its rules too ("All logic lives
    in ops.py; __init__.py ... holds no logic" against "... __init__.py, which holds no logic"), the lexicon cannot tell
    a contradiction from a rewording, so the pair reads as differing (7.231.00's heading: the approver checks whether
    it adds or replaces): still flagged, with the same weight, never applied and never "said again". Four rules that
    tried to decide it by shared words each missed a real contradiction or opposed a rewording (review rounds)."""
    return opposes(claim, kept) and not same_fact(claim, kept)


def _against_each(contradicted: Sequence[Flagged], held: Sequence[Note], since: int) -> list[Flagged]:
    """(KB P2) Each refreshed claim flagged against every kept claim on its subject (``_document`` names one), with
    ``since``; a flag against a person's edit as it is."""
    by_subject: dict[str, list[Note]] = {}
    for note in held:
        by_subject.setdefault(note.subject, []).append(note)
    held_ids = {n.id for n in held}
    flags: list[Flagged] = []
    for flag in contradicted:
        if flag.edit.id in held_ids:
            # (each pair says whether its claims oppose: the subject is contested when any do, but a claim beside the
            # opposing one may only differ from the kept claim)
            flags.extend(Flagged(flag.claim, kept, since, _contradicts(flag.claim.claim, kept.claim))
                         for kept in by_subject[flag.claim.subject])
        else:
            flags.append(flag)
    return flags


def _checked(edit: Edit, package: str, rules: CitationRules) -> Edit:
    """A person's claim held to the bar of a mapped one: one safe line (redacted, bounded), a subject of its shape,
    and only citations ``rules`` accepts (a person may cite nothing; an unchecked one refuses the edit)."""
    note = edit.note
    if not note.author or note.kind not in KINDS or note.package != package:
        raise ValueError('an edit is a person\'s claim for one of the pack\'s documents')
    claim = safe_text(note.claim, MAX_CLAIM)
    if not claim:
        raise ValueError('an edited claim has text')
    refused = [c for c in note.citations if not rules.valid(c)]
    if refused or len(set(note.citations)) > MAX_CITATIONS:
        raise ValueError(f'an edited claim cites at most {MAX_CITATIONS} of the repository\'s paths, commits or review '
                         f'comments; not one of them: {safe_text(refused[0], 80) if refused else "too many"}')
    return Edit(replace(note, claim=claim, subject=subject_of(note.subject), citations=tuple(sorted(set(note.citations)))),
                edit.replaces)


def apply_edits(pack: Pack, edits: Sequence[Edit], *, rules: CitationRules) -> Pack:
    """``pack`` with each person's claim added, or in place of the claim it replaces (a later edit of the same
    claim wins); each claim is checked first (``_checked``). A flagged claim that an edit now agrees with, or
    replaces, is no longer flagged."""
    checked = [_checked(edit, pack.package, rules) for edit in edits]
    documents = {kind: list(pack.documents.get(kind, ())) for kind in KINDS}
    # (KB P2) an edit that says a refreshed claim flagged against a kept one settles it for the refreshed claim: the
    # kept claim it contradicted goes, so the two are never both published
    said = {(e.note.kind, e.note.key): e.note for e in checked}
    # (each kept machine claim an edit superseded -> that edit, which its other flags now contradict instead)
    # (7.218.00: and each kept claim whose likely rewording an edit now says, so the two are never both published)
    superseded = {f.edit.id: said[(f.claim.kind, f.claim.key)] for f in (*pack.flagged, *pack.reworded)
                  if not f.edit.author and (f.claim.kind, f.claim.key) in said}
    documents = {kind: [c for c in claims if c.id not in superseded] for kind, claims in documents.items()}
    for edit in checked:
        note = edit.note
        for kind in KINDS:
            documents[kind] = [c for c in documents[kind] if c.id != edit.replaces
                               and not (kind == note.kind and c.key == note.key)]
        documents[note.kind].append(note)
    agreed = {(e.note.kind, e.note.key) for e in checked}
    replaced = {e.replaces for e in checked}
    flagged = tuple(Flagged(f.claim, superseded[f.edit.id]) if f.edit.id in superseded else f
                    for f in pack.flagged if (f.claim.kind, f.claim.key) not in agreed and f.edit.id not in replaced)
    # (7.210.00) the marks stay: they say where the version's machine claims came from, which an edit does not change;
    # a dropped claim an edit now says again (or replaces) is no longer listed as dropped
    dropped = tuple(n for n in pack.dropped if (n.kind, n.key) not in agreed and n.id not in replaced)
    # (7.218.00) a likely rewording is settled by an edit that takes its wording or replaces the claim it rewords
    reworded = tuple(f for f in pack.reworded if (f.claim.kind, f.claim.key) not in agreed
                     and f.edit.id not in replaced and f.edit.id not in superseded)
    return replace(pack, documents={kind: tuple(sorted(claims, key=_order)) for kind, claims in documents.items()},
                   flagged=flagged, dropped=dropped, dropped_since=pack.dropped_since if dropped else 0,
                   reworded=reworded)


def _escape(text: str) -> str:
    """Repository text as literal Markdown: no link, image, HTML, heading or table cell can come from it."""
    return ''.join(f'\\{ch}' if ch in _ESCAPED else ch for ch in text)


def _footnote(citation: str, stale: Collection[str] = ()) -> str:
    if citation in stale:
        return f"`{citation}` (not found at this refresh's commit)"
    if citation.startswith('https://'):
        return f'<{citation}>'
    if ':' in citation:
        return f'`{citation}`'
    return f'commit `{citation}`'


def _claims(claims: Sequence[Note], numbers: dict[str, int], *, review: bool = False) -> list[str]:
    """``review`` (the approver's render): a claim some of whose citations were refused says so (``refused_mark``)."""
    lines = []
    for note in claims:
        marks = ''.join(f'[^{numbers.setdefault(c, len(numbers) + 1)}]' for c in note.citations)
        about = f'**{_escape(note.subject)}**: ' if note.subject else ''
        thinned = f' {refused_mark(note.refused)}' if review and note.refused else ''
        lines.append(f'- {about}{_escape(note.claim)}{marks}{thinned}'
                     f'{" (edited by a person)" if note.author else ""}')
    return lines


def refused_mark(refused: int) -> str:
    """(the Mac's b- check of 7.223.00) What the approver reads after a claim kept with fewer citations than its
    mapper gave: the claim stands on the citations shown, so they check it holds on those."""
    return f'_(its other citations were refused: {refused})_'


def _contradictions(flags: Sequence[Flagged], numbers: dict[str, int], *, word: str = 'contradicts') -> list[str]:
    """(KB P2) Each refreshed claim with the kept claim it contradicts (``word``: or differs from), both with their
    citations."""
    lines = []
    for flag in flags:
        (claim,) = _claims([flag.claim], numbers)
        kept = ''.join(f'[^{numbers.setdefault(c, len(numbers) + 1)}]' for c in flag.edit.citations)
        lines.append(f'{claim} ({word}: "{_escape(flag.edit.claim)}"{kept})')
    return lines


def differs_heading(version: str) -> str:
    """(the Mac's b- check of 7.223.00) The flagged section of refreshed claims that differ from ``version`` (its
    words: "version 3's claim") on their subject with no opposition cue: the approver decides what they are, with what
    the page offers (the Mac's 20:51 check: a draft is approved or rejected, never edited)."""
    return (f'## Flagged for review: differs from {version} on this subject: check whether it adds to it or replaces '
            f'it; not applied (approving applies the rest of this draft and keeps {version} as it is; rejecting '
            'applies nothing from this draft)')


def _rewordings(pairs: Sequence[Flagged], numbers: dict[str, int]) -> list[str]:
    """(7.218.00) Each likely rewording with the kept claim it says again, both with their citations."""
    lines = []
    for pair in pairs:
        (claim,) = _claims([pair.claim], numbers)
        kept = ''.join(f'[^{numbers.setdefault(c, len(numbers) + 1)}]' for c in pair.edit.citations)
        lines.append(f'{claim} (in other words: "{_escape(pair.edit.claim)}"{kept})')
    return lines


#: (7.218.00) The likely rewordings' section, and what approving does to a new wording: the kept claim stands, the
#: new wording is not applied (a draft is approved or rejected, never edited; a rejection's reason is recorded for
#: people and read by no refresh, so the help offers nothing a rejection cannot do).
REWORDED: Final = '## Said again in other words by this refresh (not applied)'
#: (it says what the rule cannot: a word swapped for its contrary reads as a rewording, so the approver checks)
REWORDED_HELP: Final = ('_Check that the two say the same. The kept claim stands when you approve; the new wording '
                        'is not applied._')


def _package_table(packages: Sequence[Package]) -> list[str]:
    rows = ['| Package | Name | Kinds | Owners |', '|---|---|---|---|']
    rows += [f'| `{p.path}` | {_escape(p.name)} | {", ".join(p.kinds) or "none"} | '
             f'{_escape(" ".join(p.owners)) or "none"} |' for p in packages]
    return [*rows, '']


def render(pack: Pack, kind: str, *, review: bool = True) -> str:
    """One document of the pack as Markdown, its citations as footnotes. ``review`` False (7.210.00, the agents' read):
    without what is there for the approver only: the claims flagged for review, those a refresh said in other words
    (7.218.00) and those it dropped (none is knowledge, so their footnotes go too), the kept line and the stale
    citations' marks; an unmarked pack's document is the same bytes either way."""
    name = 'the repository' if pack.package == ROOT else f'`{pack.package}`'
    lines = [f'# {TITLES[kind]}: {name}', '']
    if kind == 'architecture' and pack.packages:
        lines += ['## Packages', '', *_package_table(pack.packages)]
    origin = pack.kept.get(kind) if review else None
    if origin is not None:
        commit = f'commit `{origin.built_from[:12]}`' if SHA.fullmatch(origin.built_from) else 'an unknown commit'
        lines += [(f'_Kept from version {origin.version} (built from {commit}): this refresh learned nothing new '
                   "for this document, so its claims are that version's._"), '']
    numbers: dict[str, int] = {}
    claims = pack.documents.get(kind, ())
    lines += _claims(claims, numbers, review=review) if claims else ['Nothing is known about this yet.']
    contradicted = [f for f in pack.flagged if f.claim.kind == kind] if review else []
    against_edits = [f for f in contradicted if f.edit.author]
    if against_edits:
        lines += ['', '## Flagged for review: contradicts an edit, not applied', '']
        lines += _claims([f.claim for f in against_edits], numbers)
    for since in sorted({f.since for f in contradicted if not f.edit.author}):
        version = f"version {since}'s claim" if since else "the previous version's claim"
        pairs = [f for f in contradicted if not f.edit.author and f.since == since]
        if any(f.opposed for f in pairs):
            lines += ['', f'## Flagged for review: contradicts {version}, which is kept; not applied', '']
            lines += _contradictions([f for f in pairs if f.opposed], numbers)
        if not all(f.opposed for f in pairs):
            lines += ['', differs_heading(version), '']
            lines += _contradictions([f for f in pairs if not f.opposed], numbers, word='differs from')
    said_again = [f for f in pack.reworded if f.claim.kind == kind] if review else []
    if said_again:
        lines += ['', REWORDED, '', REWORDED_HELP, '', *_rewordings(said_again, numbers)]
    dropped = [n for n in pack.dropped if n.kind == kind] if review else []
    if dropped:
        lines += ['', f'## Dropped since version {pack.dropped_since}: not found again by this refresh', '']
        lines += _claims(dropped, numbers)
    if numbers:
        stale = pack.stale if review else ()
        lines += ['', *(f'[^{n}]: {_footnote(c, stale)}' for c, n in numbers.items())]
    return '\n'.join(lines) + '\n'


def _note_json(note: Note) -> dict[str, Any]:
    # (the refused-citations mark only when there is one: an unmarked claim's bytes as before)
    return {'claim': note.claim, 'citations': list(note.citations), 'subject': note.subject, 'author': note.author,
            **({'refused': note.refused} if note.refused else {})}


def to_json(pack: Pack) -> dict[str, Any]:
    return {'schema': PACK_SCHEMA, 'package': pack.package,
            'documents': {kind: [_note_json(n) for n in pack.documents.get(kind, ())] for kind in KINDS},
            'flagged': [_pair_json(f) for f in pack.flagged],
            # The overview's table of packages, so an edit of the overview (a pack read back from here) keeps it.
            'packages': [{'path': p.path, 'name': p.name, 'kinds': list(p.kinds), 'workspace': p.workspace,
                          'owners': list(p.owners)} for p in pack.packages],
            # (7.210.00) what the refresh kept and dropped, only when there is any: an unmarked pack's bytes as before
            **({'kept': {kind: {'version': o.version, 'built_from': o.built_from} for kind, o in pack.kept.items()}}
               if pack.kept else {}),
            **({'dropped': [{'kind': n.kind, 'claim': _note_json(n)} for n in pack.dropped],
                'dropped_since': pack.dropped_since} if pack.dropped else {}),
            **({'stale': list(pack.stale)} if pack.stale else {}),
            # (7.218.00) only when there is any: an older version's bytes as before
            **({'reworded': [_pair_json(f) for f in pack.reworded]} if pack.reworded else {})}


def _pair_json(pair: Flagged) -> dict[str, Any]:
    """A flagged claim or a likely rewording in ``pack.json``: the refreshed claim and the id of the claim it is about."""
    # (``opposed`` only when it is not: a flag from before, and an older version's bytes, as they were)
    return {'kind': pair.claim.kind, 'claim': _note_json(pair.claim), 'edit': pair.edit.id,
            **({'since': pair.since} if pair.since else {}), **({} if pair.opposed else {'opposed': False})}


def _strings(value: Any, allowed: Collection[str] | None = None) -> tuple[str, ...] | None:
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        return None
    return tuple(value) if allowed is None or set(value) <= set(allowed) else None


def _package(raw: Any) -> Package | None:
    if not isinstance(raw, dict):
        return None
    path, name, workspace = raw.get('path'), raw.get('name'), raw.get('workspace', '')
    kinds, owners = _strings(raw.get('kinds'), PACKAGE_KINDS), _strings(raw.get('owners'))
    if not (isinstance(path, str) and isinstance(name, str) and isinstance(workspace, str)) or kinds is None \
            or owners is None:
        return None
    return Package(path, name, kinds, workspace, owners)


def _note(package: str, kind: str, raw: Any) -> Note | None:
    if not isinstance(raw, dict):
        return None
    claim, citations, author = raw.get('claim'), raw.get('citations'), raw.get('author', '')
    if not isinstance(claim, str) or not isinstance(citations, list) or not isinstance(author, str):
        return None
    refused = raw.get('refused', 0)
    return Note(kind, package, safe_text(claim, MAX_CLAIM), tuple(str(c) for c in citations)[:MAX_CITATIONS],
                subject_of(raw.get('subject')), author[:200],
                refused=refused if type(refused) is int and 0 < refused <= MAX_REFUSED else 0)


def from_json(data: Mapping[str, Any]) -> Pack:
    """A stored ``pack.json`` back as a pack, with the flags whose edit it still holds and the overview's table of
    packages."""
    package = data.get('package')
    documents = data.get('documents')
    if data.get('schema') != PACK_SCHEMA or not isinstance(package, str) or not isinstance(documents, dict):
        raise ValueError(f'not a {PACK_SCHEMA} document')
    parsed: dict[str, tuple[Note, ...]] = {}
    for kind in KINDS:
        raws = documents.get(kind)
        notes = (_note(package, kind, raw) for raw in (raws if isinstance(raws, list) else []))
        parsed[kind] = tuple(sorted((n for n in notes if n is not None), key=_order))
    # (KB P2) a flag's claim is a person's edit or a previous version's kept claim: any claim the document holds
    edits = {note.id: note for kind in KINDS for note in parsed[kind]}
    flagged = _pairs_read(package, data.get('flagged'), edits)
    # (7.218.00) none in a version from before: it reads as it did
    reworded = _pairs_read(package, data.get('reworded'), edits)
    listed = data.get('packages')
    packages = [p for p in (_package(raw) for raw in (listed if isinstance(listed, list) else [])) if p is not None]
    dropped = _dropped(package, data.get('dropped'))
    since = data.get('dropped_since')
    stale = data.get('stale')
    return Pack(package, parsed, flagged, tuple(packages) if package == ROOT else (),
                kept=_kept(data.get('kept')), dropped=dropped,
                dropped_since=_version(since) if dropped else 0,
                stale=tuple(s for s in stale if isinstance(s, str))[:MAX_STALE] if isinstance(stale, list) else (),
                reworded=reworded)


def _pairs_read(package: str, raws: Any, edits: Mapping[str, Note]) -> tuple[Flagged, ...]:
    """``pack.json``'s flagged claims or likely rewordings, each whose claim it is about the document still holds."""
    pairs: list[Flagged] = []
    for raw in raws if isinstance(raws, list) else []:
        if not isinstance(raw, dict) or raw.get('kind') not in KINDS:
            continue
        claim, edit = _note(package, str(raw['kind']), raw.get('claim')), edits.get(str(raw.get('edit')))
        if claim is not None and edit is not None:
            pairs.append(Flagged(claim, edit, 0 if edit.author else _version(raw.get('since')),
                                 bool(edit.author) or raw.get('opposed') is not False))
    return tuple(pairs)


#: (the Mac's b- check of 7.223.00) The largest refused-citations count read back: a claim's mark, never a size.
MAX_REFUSED = 1000
#: (7.210.00) At most this many stale citations are read back (a pack's own, bounded by its claims).
MAX_STALE = 1000


def _version(value: Any) -> int:
    """A version number as ``pack.json`` holds one, a positive int and never a bool; 0 for anything else."""
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 0


def _kept(raw: Any) -> dict[str, Origin]:
    """``pack.json``'s ``kept`` back, each well-formed entry of a document kind (the rest dropped)."""
    kept: dict[str, Origin] = {}
    for kind, origin in (raw.items() if isinstance(raw, dict) else ()):
        if kind in KINDS and isinstance(origin, dict):
            version, built_from = _version(origin.get('version')), origin.get('built_from')
            if version and isinstance(built_from, str):
                kept[kind] = Origin(version, built_from[:64])
    return kept


def _dropped(package: str, raw: Any) -> tuple[Note, ...]:
    """``pack.json``'s ``dropped`` back, each well-formed claim of a document kind (the rest dropped)."""
    notes = (_note(package, str(item['kind']), item.get('claim')) for item in (raw if isinstance(raw, list) else [])
             if isinstance(item, dict) and item.get('kind') in KINDS)
    return tuple(n for n in notes if n is not None)
