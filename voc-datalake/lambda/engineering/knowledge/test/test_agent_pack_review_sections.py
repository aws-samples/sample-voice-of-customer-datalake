"""The agents' read of an approved pack leaves out what is there for its approver only (7.210.00): a claim flagged for
review (it contradicts a person's edit and is not applied) and a claim a refresh dropped are not knowledge, so
``PackStore.for_agent`` holds neither their sections nor their claims, while the version's documents, the approver's,
still show both.

Before 7.210.00 the agents read each approved document as it was stored, the "Flagged for review" section included
(and, with 7.210.00's marks, the "Dropped since version N" one), labelled but handed over all the same.
"""
from __future__ import annotations

from engineering.knowledge.notes import Note
from engineering.knowledge.reduce import Edit, Origin, apply_edits, reduce_package
from engineering.knowledge.test.fixtures import SHA_A, SHA_B, rules
from engineering.knowledge.test.test_store import ADMIN, AGENT, CONN, WEB, World, world

__all__ = ['world']   # (the fixture, taken from the store's tests)

ERRORS = Note('convention', WEB, 'Errors are typed results.', ('packages/web/src/app.ts:12',), 'errors')
LOGGING = Note('convention', WEB, 'One logger per module.', ('packages/web/src/app.ts:3',), 'logging')
EDIT = Note('convention', WEB, 'Errors are raised as exceptions.', (), 'errors', ADMIN.id)
CONTRADICTION = Note('convention', WEB, 'Errors are returned as values.', (SHA_B,), 'errors')
FLAGGED, DROPPED = '## Flagged for review: contradicts an edit, not applied', '## Dropped since version 1'


def _approved_v2(world: World) -> None:
    """v1 (two claims, one replaced by a person's edit) approved; v2, a refresh that contradicts the edit and does
    not find the logging claim again, approved too."""
    v1 = apply_edits(reduce_package(WEB, [ERRORS, LOGGING]), [Edit(EDIT, ERRORS.id)], rules=rules())
    world.store.publish('default', CONN, v1, author=AGENT, reason='refresh', built_from=SHA_A)
    world.store.approve('default', CONN, WEB, 1, ADMIN)
    v2 = reduce_package(WEB, [CONTRADICTION], v1, base=Origin(1, SHA_A))
    world.store.publish('default', CONN, v2, author=AGENT, reason='refresh', built_from=SHA_B, base_version=1)
    world.store.approve('default', CONN, WEB, 2, ADMIN)


def test_the_agents_read_holds_no_flagged_or_dropped_claim(world: World) -> None:
    _approved_v2(world)
    read = world.store.for_agent('default', CONN, WEB)
    assert read is not None
    assert read.version == 2
    assert FLAGGED not in read.text
    assert DROPPED not in read.text
    assert CONTRADICTION.claim not in read.text
    assert LOGGING.claim not in read.text
    assert SHA_B not in read.text   # (the flagged claim's citation is not left behind as a footnote)
    assert EDIT.claim in read.text   # (what is approved is still read)


def test_the_approvers_documents_still_show_both(world: World) -> None:
    _approved_v2(world)
    convention = world.store.load('default', CONN, WEB, 2).documents['convention']
    assert FLAGGED in convention
    assert DROPPED in convention
    assert CONTRADICTION.claim in convention
    assert LOGGING.claim in convention
