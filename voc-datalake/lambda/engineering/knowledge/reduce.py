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
  The same rule as people's edits: a contradiction is the same ``subject`` and another claim; a claim without a
  subject contradicts nothing. A subject is contested only when the refresh says something new on it, and a claim
  the previous version made on that same subject, said again, is applied beside the kept one, never flagged.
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

from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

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
from engineering.workspace.layout import SHA


@dataclass(frozen=True)
class Flagged:
    """A refreshed claim that contradicts a claim kept over it: a person's edit, or (``since``: its version, KB P2) a
    previous version's cited claim. Kept for review, not applied."""

    claim: Note
    #: The claim it contradicts, which stays.
    edit: Note
    #: The version the refresh started from, when the contradicted claim is a kept machine claim; 0 for a person's
    #: edit (or a version unknown).
    since: int = 0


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

    def human_claims(self) -> list[Note]:
        return [note for kind in KINDS for note in self.documents.get(kind, ()) if note.author]


def _order(note: Note) -> tuple[bool, str, str]:
    return not note.subject, note.subject, note.key


def _with_citations(note: Note, citations: Iterable[str]) -> Note:
    return replace(note, citations=tuple(sorted({*note.citations, *citations}))[:MAX_CITATIONS])


def _merged(notes: Iterable[Note]) -> list[Note]:
    by_key: dict[str, Note] = {}
    for note in notes:
        known = by_key.get(note.key)
        by_key[note.key] = note if known is None else _with_citations(known, note.citations)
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
    edits = previous.human_claims() if previous is not None else []
    learned = {note.kind for note in own}
    documents: dict[str, tuple[Note, ...]] = {}
    flagged: list[Flagged] = []
    kept: dict[str, Origin] = {}
    dropped: list[Note] = []
    stale: tuple[str, ...] = ()
    if previous is not None and base is not None and check is not None:
        # (asked before the contradictions' check below, so its read bounds go to the kept documents first)
        cited = dict.fromkeys(c for kind in KINDS if kind not in learned for n in previous.documents.get(kind, ())
                              for c in n.citations)
        stale = tuple(c for c in cited if check(c) is False)
    for kind in KINDS:
        if previous is not None and kind not in learned:
            documents[kind] = tuple(previous.documents.get(kind, ()))
            flagged.extend(f for f in previous.flagged if f.claim.kind == kind)
            if base is not None and documents[kind]:
                kept[kind] = previous.kept.get(kind, base)
            continue
        mapped = [n for n in own if n.kind == kind]
        own_edits = [e for e in edits if e.kind == kind]
        held = _contested(previous, kind, mapped, check, own_edits) if previous is not None else []
        said_again = _pairs(previous.documents.get(kind, ())) if held and previous is not None else frozenset()
        claims, contradicted = _document(mapped, [*held, *own_edits], said_again=said_again,
                                         held_subjects={n.subject for n in held})
        documents[kind] = tuple(claims)
        flagged.extend(_against_each(contradicted, held, base.version if base is not None else 0))
        if previous is not None and base is not None:
            # (a claim found again but flagged, against an edit made since, was found: it is listed as flagged only)
            found = {claim.key for claim in claims} | {f.claim.key for f in contradicted}
            dropped.extend(n for n in previous.documents.get(kind, ()) if not n.author and n.key not in found)
    return Pack(package, documents, tuple(flagged), tuple(packages) if package == ROOT else (), kept=kept,
                dropped=tuple(dropped), dropped_since=base.version if dropped and base is not None else 0,
                stale=stale)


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
            flags.extend(Flagged(flag.claim, kept, since) for kept in by_subject[flag.claim.subject])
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
    superseded = {f.edit.id: said[(f.claim.kind, f.claim.key)] for f in pack.flagged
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
    return replace(pack, documents={kind: tuple(sorted(claims, key=_order)) for kind, claims in documents.items()},
                   flagged=flagged, dropped=dropped, dropped_since=pack.dropped_since if dropped else 0)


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


def _claims(claims: Sequence[Note], numbers: dict[str, int]) -> list[str]:
    lines = []
    for note in claims:
        marks = ''.join(f'[^{numbers.setdefault(c, len(numbers) + 1)}]' for c in note.citations)
        about = f'**{_escape(note.subject)}**: ' if note.subject else ''
        lines.append(f'- {about}{_escape(note.claim)}{marks}{" (edited by a person)" if note.author else ""}')
    return lines


def _contradictions(flags: Sequence[Flagged], numbers: dict[str, int]) -> list[str]:
    """(KB P2) Each refreshed claim with the kept claim it contradicts, both with their citations."""
    lines = []
    for flag in flags:
        (claim,) = _claims([flag.claim], numbers)
        kept = ''.join(f'[^{numbers.setdefault(c, len(numbers) + 1)}]' for c in flag.edit.citations)
        lines.append(f'{claim} (contradicts: "{_escape(flag.edit.claim)}"{kept})')
    return lines


def _package_table(packages: Sequence[Package]) -> list[str]:
    rows = ['| Package | Name | Kinds | Owners |', '|---|---|---|---|']
    rows += [f'| `{p.path}` | {_escape(p.name)} | {", ".join(p.kinds) or "none"} | '
             f'{_escape(" ".join(p.owners)) or "none"} |' for p in packages]
    return [*rows, '']


def render(pack: Pack, kind: str, *, review: bool = True) -> str:
    """One document of the pack as Markdown, its citations as footnotes. ``review`` False (7.210.00, the agents' read):
    without what is there for the approver only: the claims flagged for review and those a refresh dropped (neither
    is knowledge, so their footnotes go too), the kept line and the stale citations' marks; an unmarked pack's
    document is the same bytes either way."""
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
    lines += _claims(claims, numbers) if claims else ['Nothing is known about this yet.']
    contradicted = [f for f in pack.flagged if f.claim.kind == kind] if review else []
    against_edits = [f for f in contradicted if f.edit.author]
    if against_edits:
        lines += ['', '## Flagged for review: contradicts an edit, not applied', '']
        lines += _claims([f.claim for f in against_edits], numbers)
    for since in sorted({f.since for f in contradicted if not f.edit.author}):
        version = f"version {since}'s claim" if since else "the previous version's claim"
        lines += ['', f'## Flagged for review: contradicts {version}, which is kept; not applied', '']
        lines += _contradictions([f for f in contradicted if not f.edit.author and f.since == since], numbers)
    dropped = [n for n in pack.dropped if n.kind == kind] if review else []
    if dropped:
        lines += ['', f'## Dropped since version {pack.dropped_since}: not found again by this refresh', '']
        lines += _claims(dropped, numbers)
    if numbers:
        stale = pack.stale if review else ()
        lines += ['', *(f'[^{n}]: {_footnote(c, stale)}' for c, n in numbers.items())]
    return '\n'.join(lines) + '\n'


def _note_json(note: Note) -> dict[str, Any]:
    return {'claim': note.claim, 'citations': list(note.citations), 'subject': note.subject, 'author': note.author}


def to_json(pack: Pack) -> dict[str, Any]:
    return {'schema': PACK_SCHEMA, 'package': pack.package,
            'documents': {kind: [_note_json(n) for n in pack.documents.get(kind, ())] for kind in KINDS},
            'flagged': [{'kind': f.claim.kind, 'claim': _note_json(f.claim), 'edit': f.edit.id,
                         **({'since': f.since} if f.since else {})} for f in pack.flagged],
            # The overview's table of packages, so an edit of the overview (a pack read back from here) keeps it.
            'packages': [{'path': p.path, 'name': p.name, 'kinds': list(p.kinds), 'workspace': p.workspace,
                          'owners': list(p.owners)} for p in pack.packages],
            # (7.210.00) what the refresh kept and dropped, only when there is any: an unmarked pack's bytes as before
            **({'kept': {kind: {'version': o.version, 'built_from': o.built_from} for kind, o in pack.kept.items()}}
               if pack.kept else {}),
            **({'dropped': [{'kind': n.kind, 'claim': _note_json(n)} for n in pack.dropped],
                'dropped_since': pack.dropped_since} if pack.dropped else {}),
            **({'stale': list(pack.stale)} if pack.stale else {})}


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
    return Note(kind, package, safe_text(claim, MAX_CLAIM), tuple(str(c) for c in citations)[:MAX_CITATIONS],
                subject_of(raw.get('subject')), author[:200])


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
    flagged: list[Flagged] = []
    raws = data.get('flagged')
    for raw in raws if isinstance(raws, list) else []:
        if not isinstance(raw, dict) or raw.get('kind') not in KINDS:
            continue
        claim, edit = _note(package, str(raw['kind']), raw.get('claim')), edits.get(str(raw.get('edit')))
        if claim is not None and edit is not None:
            flagged.append(Flagged(claim, edit, 0 if edit.author else _version(raw.get('since'))))
    listed = data.get('packages')
    packages = [p for p in (_package(raw) for raw in (listed if isinstance(listed, list) else [])) if p is not None]
    dropped = _dropped(package, data.get('dropped'))
    since = data.get('dropped_since')
    stale = data.get('stale')
    return Pack(package, parsed, tuple(flagged), tuple(packages) if package == ROOT else (),
                kept=_kept(data.get('kept')), dropped=dropped,
                dropped_since=_version(since) if dropped else 0,
                stale=tuple(s for s in stale if isinstance(s, str))[:MAX_STALE] if isinstance(stale, list) else ())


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
