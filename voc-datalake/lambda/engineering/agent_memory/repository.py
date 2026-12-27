"""(8.00.00, the owner's decision of 2026-12-26) What a run learned of its repository, kept as the connection's
repository memory: a flow's ``memory`` step with ``mode: write`` and ``scope: repo`` (runtime/repo_memory.py). Pure, no
I/O.

A few short entries, one per topic (``TOPICS``): how the repository builds, how it tests, its packages, its conventions
and where things live. ``repository_entries`` builds them from what the run recorded: the done mappers' notes, read as
the run's end reads them for the knowledge pack (runtime/understand_end.py ``read_notes``), each taken by its kind, and
the packages its maps fanned out. Bounded: at most ``len(TOPICS)`` entries a connection, each at most
``MAX_STATEMENT`` characters (an agent memory's statement bound) of at most ``MAX_CLAIMS`` claims, whole claims only.

The store keeps them (``store.AgentMemoryStore.remember_repository``) as the repository scope's memories of kind
``repository_fact``, one per topic (its subject), every version create-only with its provenance: the run, its step and
the run's commit (D1, D4). A later run's entry on the same topic is that memory's next version, approved at once, the
older versions kept, never deleted; a read recalls only the current one (the memory's approved version). The same
statement again writes nothing (``unchanged``: a second run of the same step, or a run that found the same); a memory an
administrator forgot is never written again by a run (``forgotten``), as automation never learns a forgotten memory
again.

Unlike a learned lesson, which waits for an administrator, a run's repository memory is approved at once (by the run's
step, its author): the owner's decision is that the next run on that repository recalls it in its ``repo`` read. An
administrator forgets or edits it as any other memory of the scope.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Final

from engineering.agent_memory.model import MAX_STATEMENT
from engineering.knowledge.notes import Note
from engineering.knowledge.workspaces import ROOT

#: The kind of a run's repository memory (``model.KINDS_BY_SCOPE``).
REPOSITORY_FACT: Final = 'repository_fact'
#: The topics, in order, each with the note kinds (runtime/outputs.py ``NOTE_KINDS``) it takes its claims from;
#: ``packages`` is the packages the run's maps fanned out.
TOPICS: Final[tuple[tuple[str, tuple[str, ...]], ...]] = (
    ('build', ('ci',)),
    ('test', ('test-strategy',)),
    ('packages', ()),
    ('conventions', ('convention', 'review-guide', 'how-we-work')),
    ('layout', ('architecture',)),
)
#: The claims one entry holds at most, and the packages the ``packages`` entry names before it counts the rest.
MAX_CLAIMS: Final = 4
MAX_PACKAGES_NAMED: Final = 12
#: What came of an entry (``RepositorySaved.outcome``): a new memory, its next version, or nothing written.
CREATED, SUPERSEDED, UNCHANGED, FORGOTTEN = 'created', 'superseded', 'unchanged', 'forgotten'
#: The outcomes whose memory now says the entry.
SAVED: Final = frozenset({CREATED, SUPERSEDED, UNCHANGED})
#: Who writes a run's repository memory: its run's step, as the version's author (an ``agent`` actor of the run's
#: connection, never a person).
RUN_AUTHOR_PREFIX: Final = 'engineering-run-'


@dataclass(frozen=True)
class RepositoryEntry:
    """One topic's entry: its subject (the topic) and its statement (whole claims, within ``MAX_STATEMENT``)."""

    subject: str
    statement: str


@dataclass(frozen=True)
class RepositorySaved:
    """What came of one entry: the memory (``''`` when none was kept), the version that says it now (0: none), its
    subject and the outcome (``CREATED``, ``SUPERSEDED``, ``UNCHANGED``, ``FORGOTTEN``, or why nothing was written)."""

    memory_id: str
    version: int
    subject: str
    outcome: str


def _sentence(text: str) -> str:
    flat = ' '.join(text.split())
    return flat if flat.endswith(('.', '!', '?')) else f'{flat}.'


def _joined(parts: Sequence[str]) -> str:
    """Whole ``parts`` while they fit ``MAX_STATEMENT``; the first cut short (with an ellipsis) when it alone does not."""
    kept: list[str] = []
    for part in parts:
        if len(' '.join([*kept, part])) > MAX_STATEMENT:
            break
        kept.append(part)
    if kept or not parts:
        return ' '.join(kept)
    return f'{parts[0][:MAX_STATEMENT - 1].rstrip()}…'


def _claims(notes: Mapping[str, Sequence[Note]], kinds: tuple[str, ...]) -> list[str]:
    """The claims of ``kinds``, by package in order, each once, prefixed with its package (none for the root)."""
    seen: set[str] = set()
    found: list[str] = []
    for package, listed in notes.items():
        for note in listed:
            if note.kind not in kinds or note.key in seen:
                continue
            seen.add(note.key)
            claim = _sentence(note.claim)
            found.append(claim if package == ROOT else f'{package}: {claim}')
    return found[:MAX_CLAIMS]


def _packages(packages: Sequence[str]) -> str:
    named = [package for package in dict.fromkeys(packages) if package]
    if not named:
        return ''
    if named == [ROOT]:
        return 'The repository was mapped as one package, its root.'
    more = len(named) - MAX_PACKAGES_NAMED
    listed = ', '.join('the root' if package == ROOT else package for package in named[:MAX_PACKAGES_NAMED])
    return _joined([f'{len(named)} package{"" if len(named) == 1 else "s"} mapped: {listed}'
                    f'{f" and {more} more" if more > 0 else ""}.'])


def repository_entries(notes: Mapping[str, Sequence[Note]], packages: Sequence[str]) -> tuple[RepositoryEntry, ...]:
    """The run's entries, one per topic that has anything (``TOPICS``' order): ``notes``, each package's notes as the
    run's end reads them; ``packages``, the packages its maps fanned out."""
    entries: list[RepositoryEntry] = []
    for topic, kinds in TOPICS:
        statement = _packages(packages) if not kinds else _joined(_claims(notes, kinds))
        if statement:
            entries.append(RepositoryEntry(topic, statement))
    return tuple(entries)
