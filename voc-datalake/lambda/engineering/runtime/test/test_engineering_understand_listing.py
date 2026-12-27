"""An Understand run's draft checks the claims it keeps against the run's commit (8.00.00, G249's mapper path): the
mapper's listing of its package (runtime/listing.py ``listing.json``, recorded on its task beside its notes) feeds
knowledge/understand.py ``citation_check``, so a kept claim whose file is gone, or whose line is past the file's end,
is marked stale on the draft. Before, the run's end held no file list and checked nothing (the ``understand_package``
path that had one ran only in tests)."""
from __future__ import annotations

import json
from typing import Any

import pytest

from engineering.board.test.table import TABLE
from engineering.knowledge.notes import Note
from engineering.knowledge.test.fixtures import BUCKET
from engineering.runtime.listing import LISTING_FILE, Listing, listing_body
from engineering.runtime.test.test_engineering_understand_carry import LATER, V1_TESTS
from engineering.runtime.test.test_engineering_understand_end import (
    ADMIN,
    CONN,
    LATER_RUN,
    RUN,
    SHA,
    WEB,
    WEB_NOTE,
    World,
    _fan_out,
    _key,
    _meta,
    _notes,
    _task,
    world,
)
from engineering.workspace.layout import knowledge_key
from engineering.workspace.test.agent_keys import agent_shard_key

__all__ = ['world']   # (the fixture, taken from the end's tests)

TEST_FILE = f'{WEB}/test/app.test.ts'
HOME = f'{WEB}/src/routes/home.ts'
#: A claim kept from v1 whose file stays at the later commit, but shorter than its citation.
V1_HOME = Note('architecture', WEB, 'The home route renders the shell.', (f'{HOME}:7',), 'shell')


def _listing_key(run_id: str) -> str:
    return agent_shard_key('default', run_id, 'mapper-1', SHA, WEB, 1, LISTING_FILE)


def _web_run(world: World, run_id: str, notes: tuple[Note, ...], listing: bytes | None = None, *,
             recorded: bool = True) -> None:
    """An Understand run waiting at its approval step, its web mapper done with ``notes`` and (when given) its
    listing, recorded on its task unless ``recorded`` is False; then its draft."""
    from engineering.runtime.understand_end import DRAFTED, draft_pack
    _meta(world, run_id, status='needs_human')
    world.client.update_item(
        TableName=TABLE, Key={'pk': {'S': f'WS#default#RUN#{run_id}'}, 'sk': {'S': 'META'}},
        UpdateExpression='SET needs_human = :reason', ExpressionAttributeValues={':reason': {'S': 'flow:approval'}})
    _fan_out(world, (WEB,), run_id)
    notes_key = _key(WEB, 'mapper-1', run_id=run_id)
    keys = [notes_key]
    if listing is not None:
        world.s3.put_object(Bucket=BUCKET, Key=_listing_key(run_id), Body=listing)
        if recorded:
            keys.append(_listing_key(run_id))
    _task(world, 't-1', WEB, tuple(keys), agent='mapper-1', run_id=run_id)
    _notes(world, notes_key, *notes)
    drafts = draft_pack(run_id, client=world.client, table=TABLE, workspace=world.workspace, store=world.store(),
                        at_approval=True)
    assert drafts.outcome == DRAFTED


def _later_pack(world: World, listing: bytes | None, *, recorded: bool = True) -> dict[str, Any]:
    """v1 (WEB_NOTE, V1_TESTS, V1_HOME) approved, then a later run learning conventions only: v2's pack.json."""
    _web_run(world, RUN, (WEB_NOTE, V1_TESTS, V1_HOME))
    world.store().approve('default', CONN, WEB, 1, ADMIN)
    _web_run(world, LATER_RUN, (LATER,), listing, recorded=recorded)
    return json.loads(world.workspace.read_text(knowledge_key('default', CONN, WEB, 2, 'pack.json')) or '')


def _listing(files: dict[str, tuple[int, int | None]], *, complete: bool = True) -> bytes:
    return listing_body(Listing(files=files, complete=complete))


def test_a_kept_claim_whose_file_is_gone_or_line_past_its_end_is_marked_stale(world: World) -> None:
    pack = _later_pack(world, _listing({HOME: (120, 3), f'{WEB}/src/app.ts': (40, 2)}))   # (the test file deleted)
    assert sorted(pack['stale']) == [f'{HOME}:7', f'{TEST_FILE}:1']
    v2 = world.store().load('default', CONN, WEB, 2)
    assert f"`{TEST_FILE}:1` (not found at this refresh's commit)" in v2.documents['test-strategy']


def test_kept_claims_the_commit_still_holds_are_not_marked(world: World) -> None:
    pack = _later_pack(world, _listing({HOME: (300, 12), TEST_FILE: (60, 4)}))
    assert 'stale' not in pack
    assert {'test-strategy', 'architecture'} <= set(pack['kept'])


def test_a_listing_cut_at_its_bound_never_says_a_file_is_gone(world: World) -> None:
    pack = _later_pack(world, _listing({HOME: (300, 12)}, complete=False))
    assert 'stale' not in pack   # (the test file may be past the cut: not known gone)


def test_a_file_the_listing_did_not_count_is_not_known(world: World) -> None:
    pack = _later_pack(world, _listing({HOME: (300, None), TEST_FILE: (60, 4)}))
    assert 'stale' not in pack   # (home.ts:7 is not known: the end reads no repository file)


@pytest.mark.parametrize(('body', 'recorded'), [
    (_listing({HOME: (120, 3)}), False),
    (b'{"schema": "voc-listing/2", "complete": true}', True),
], ids=['not-recorded-by-the-task', 'off-its-shape'])
def test_a_listing_the_task_did_not_record_or_that_does_not_read_back_checks_nothing(
        world: World, body: bytes, recorded: bool) -> None:
    pack = _later_pack(world, body, recorded=recorded)
    assert 'stale' not in pack   # (drafted unchecked, as before 8.00.00)
    assert {'test-strategy', 'architecture'} <= set(pack['kept'])
