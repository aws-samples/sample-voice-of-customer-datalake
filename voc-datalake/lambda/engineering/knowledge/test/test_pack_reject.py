"""A knowledge-pack version can be rejected, with a reason (the owner's 08:48): an administrator's ``PackStore.reject``
marks a draft ``rejected`` with who, when and why, and logs it (``KPACKLOG#…#rejected``, never content); a rejected
version stays (D1), can no longer be approved, and the agents never read it."""
from __future__ import annotations

import pytest

from engineering.board.test.table import TABLE
from engineering.knowledge.notes import Note
from engineering.knowledge.reduce import reduce_package
from engineering.knowledge.store import Actor, PackConflict, PackError, PackForbidden, PackStore
from engineering.knowledge.test.fixtures import SHA_A
from engineering.knowledge.test.test_store import ADMIN, AGENT, CONN, MEMBER, WEB, World, world

__all__ = ['world']   # (the fixture, taken from the store's tests)

REASON = 'The architecture document misreads the routes.'


def _draft(world: World, claim: str = 'Routes live under src/routes.') -> int:
    pack = reduce_package(WEB, [Note('architecture', WEB, claim, ('packages/web/src/routes/home.ts:1',), 'routes')])
    return world.store.publish('default', CONN, pack, author=AGENT, reason='refresh', built_from=SHA_A).version


def test_an_administrator_rejects_a_draft_with_its_reason_and_who_and_when(world: World) -> None:
    number = _draft(world)
    rejected = world.store.reject('default', CONN, WEB, number, ADMIN, REASON)
    assert (rejected.status, rejected.rejected_by, rejected.rejected_reason) == ('rejected', ADMIN.id, REASON)
    assert rejected.rejected_at
    view = rejected.view()
    assert (view['status'], view['rejected_by'], view['rejected_reason']) == ('rejected', ADMIN.id, REASON)


def test_the_rejection_is_logged_without_content(world: World) -> None:
    number = _draft(world)
    world.store.reject('default', CONN, WEB, number, ADMIN, REASON)
    sk = {'S': f'KPACKLOG#packages=2Fweb#{number:06d}#rejected'}
    # (8.00.00, stream A4) in the connection's knowledge audit partition: who (their sub) and when, never the typed
    # reason (the version row keeps it, where an erasure can redact it)
    row = world.client.get_item(TableName=TABLE, Key={
        'pk': {'S': 'WS#default#AUDIT#engineering#knowledge#conn-harbor'}, 'sk': sk})['Item']
    assert {key: value for key, value in row.items() if key not in ('pk', 'sk')} == {
        'by': {'S': ADMIN.id}, 'at': row['at'], 'version': {'N': str(number)}}
    assert 'Item' not in world.client.get_item(TableName=TABLE, Key={'pk': {'S': 'WS#default#REPO#conn-harbor'}, 'sk': sk})


def test_a_rejected_version_can_no_longer_be_approved(world: World) -> None:
    number = _draft(world)
    world.store.reject('default', CONN, WEB, number, ADMIN, REASON)
    with pytest.raises(PackConflict, match='rejected'):
        world.store.approve('default', CONN, WEB, number, ADMIN)
    assert world.store.approved_version('default', CONN, WEB) == 0


def test_only_a_draft_is_rejected(world: World) -> None:
    number = _draft(world)
    world.store.approve('default', CONN, WEB, number, ADMIN)
    with pytest.raises(PackConflict, match='only a draft'):
        world.store.reject('default', CONN, WEB, number, ADMIN, REASON)
    later = _draft(world, 'Routes are named by their path.')
    world.store.reject('default', CONN, WEB, later, ADMIN, REASON)
    with pytest.raises(PackConflict, match='only a draft'):
        world.store.reject('default', CONN, WEB, later, ADMIN, REASON)


@pytest.mark.parametrize('who', [MEMBER, AGENT])
def test_only_an_administrator_rejects(world: World, who: Actor) -> None:
    number = _draft(world)
    with pytest.raises(PackForbidden):
        world.store.reject('default', CONN, WEB, number, who, REASON)
    assert world.store.version('default', CONN, WEB, number).status == 'draft'


@pytest.mark.parametrize('reason', ['', '   ', 'x' * 501])
def test_a_rejection_has_a_reason_of_at_most_its_bound(world: World, reason: str) -> None:
    number = _draft(world)
    with pytest.raises(PackError, match='reason'):
        world.store.reject('default', CONN, WEB, number, ADMIN, reason)


def test_a_version_approved_between_the_read_and_the_write_is_not_rejected(world: World,
                                                                          monkeypatch: pytest.MonkeyPatch) -> None:
    number = _draft(world)
    read_as_draft = world.store.version('default', CONN, WEB, number)
    world.store.approve('default', CONN, WEB, number, ADMIN)
    # (the read before the approval; the store is frozen, so its class is patched)
    monkeypatch.setattr(PackStore, 'version', lambda *_args: read_as_draft)
    with pytest.raises(PackConflict):
        world.store.reject('default', CONN, WEB, number, ADMIN, REASON)
    row = world.client.get_item(TableName=TABLE, Key={
        'pk': {'S': 'WS#default#REPO#conn-harbor'}, 'sk': {'S': f'KPACKLOG#packages=2Fweb#{number:06d}#rejected'}})
    assert 'Item' not in row
    monkeypatch.undo()
    assert world.store.version('default', CONN, WEB, number).status == 'approved'


def test_the_approval_with_its_docs_refuses_a_rejected_version_before_it_renders(
        world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    from engineering.knowledge.docs import KnowledgeDocs
    number = _draft(world)
    world.store.reject('default', CONN, WEB, number, ADMIN, REASON)
    docs = KnowledgeDocs(world.store)

    def never(*_args: object) -> None:
        raise AssertionError('a rejected version is never rendered for approval')

    monkeypatch.setattr(KnowledgeDocs, 'with_approved', never)
    with pytest.raises(PackConflict, match='rejected'):
        docs.approve('default', CONN, WEB, number, ADMIN)


def test_the_agents_never_read_a_rejected_version(world: World) -> None:
    first = _draft(world)
    world.store.approve('default', CONN, WEB, first, ADMIN)
    later = _draft(world, 'Routes are named by their path.')
    world.store.reject('default', CONN, WEB, later, ADMIN, REASON)
    read = world.store.for_agent('default', CONN, WEB)
    assert read is not None
    assert read.version == first
    assert 'Routes are named by their path.' not in read.text
