"""voc-retention: an erasure by email reaches an engineering run's conversation and its reactions reads (8.00.00, G70;
TENETS.md D5; jobs/retention/engineering_messages.py, in engineering_actors.py's walk).

Before 8.00.00 the actors walk never read a run's ``MSG#`` rows (a person's steering: their sub as the sender, their
own words) or its ``REACTIONS#`` reads (``asked_by``, ``human:<sub>`` for a person's hand trigger), so both kept the
person after a completed erasure, and a live run naming them only there was not counted. End to end in moto, the
messages written as the conversation store writes them (voc-msg/1 JSON in ``message``), the reads as the reactions
store records them:

- an ended run the person steered: their message's sender is the erased marker, the address in any message's summary
  is ``[removed]`` (the rest of the words, every other field and every other sender kept), their reactions read's
  ``asked_by`` the board's marker; counted in ``engineering_actors_cleared`` and ``free_text_redacted``;
- another person's message on that run, without the address, is left byte for byte;
- a run under way naming the person only in its conversation is counted under way and left as it is;
- a body that is not voc-msg/1 JSON is left as it is.
"""
from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any, Final

from engineering.bus.schema import Message, Party
from engineering.connectors.identity import DEFAULT_WORKSPACE as ENGINEERING_WORKSPACE
from engineering.learning.reactions import ReactionsStore
from engineering.runtime import runs as engineering_runs
from jobs.retention import engineering_messages
from jobs.retention.test import test_engineering_erasure as erasure
from jobs.retention.test.test_engineering_actor_erasure import (
    CLEARED,
    COMPLETE,
    ERASED,
    ERASED_ON_THE_BOARD,
    NOVEMBER,
    RUN_ENDED,
    RUN_LIVE,
    UNDER_WAY,
    _rows,
    _started,
    dana_and_oscar,
)
from jobs.retention.test.test_engineering_erasure import ADDRESS, ENGINEERING_TABLE, _erase
from jobs.retention.test.test_radar_people_fields import _job
from shared.erasure_redact import LiteralRedactor

engineering = erasure.engineering   # (voc-engineering, voc-agents and the user pool: the fixture)

FREE_TEXT: Final = 'free_text_redacted'
READ_AT: Final = '2026-11-21T09:05:00.000000Z'


def _said(eng: Mapping[str, Any], run_id: str, seq: int, sub: str, summary: str) -> str:
    """A person's steering on the run, stored as the conversation store stores it: its ``MSG#`` sort key."""
    message = Message(event_id=f'01JE00000000000000000000{seq:02d}', ws=ENGINEERING_WORKSPACE, run_id=run_id,
                      thread_id=run_id, attempt=0, sender=Party('human', sub), to=Party('conductor', run_id),
                      type='msg.steer', summary=summary, at='2026-11-21T09:00:30Z')
    sk = f'{engineering_messages.PREFIX}{seq:08d}'
    eng['engineering'].put_item(Item={'pk': engineering_runs.run_pk(run_id), 'sk': sk, 'event_id': message.event_id,
                                      'type': message.type, 'at': message.at, 'message': message.to_json()})
    return sk


def _asked(eng: Mapping[str, Any], run_id: str, sub: str) -> str:
    """A reactions read the person asked for by hand (``human:<sub>``): its ``REACTIONS#`` sort key."""
    store = ReactionsStore(eng['client'], ENGINEERING_TABLE, now=lambda: datetime(2026, 11, 21, 9, 5, tzinfo=UTC))
    assert store.record(ENGINEERING_WORKSPACE, run_id, {'state': 'open', 'items': []}, f'human:{sub}') == READ_AT
    return f'REACTIONS#{READ_AT}'


def _body(rows: Mapping[str, Mapping[str, Any]], sk: str) -> dict[str, Any]:
    return json.loads(str(rows[sk]['message']))


class TestAnEndedRun:
    def test_the_person_s_messages_and_reactions_read_name_the_marker(self, aws, engineering, worker_context):
        dana, oscar = dana_and_oscar(engineering)
        store = _started(engineering, RUN_ENDED, oscar)
        theirs = _said(engineering, RUN_ENDED, 1, dana, 'Keep the export small, ask me at ' + ADDRESS.upper())
        others = _said(engineering, RUN_ENDED, 2, oscar, 'Agreed, ship it')
        quoted = _said(engineering, RUN_ENDED, 3, oscar, f'Dana ({ADDRESS}) asked for this.')
        read = _asked(engineering, RUN_ENDED, dana)
        store.end(RUN_ENDED, 'done', now=NOVEMBER + 300, actor=oscar)
        before = _rows(engineering, RUN_ENDED)

        assert _erase(aws, worker_context)['status'] == 'completed'

        after = _rows(engineering, RUN_ENDED)
        mine = _body(after, theirs)
        assert mine == {**_body(before, theirs), 'from': {'kind': 'human', 'id': ERASED},
                        'summary': 'Keep the export small, ask me at [removed]'}
        assert after[others] == before[others]
        assert _body(after, quoted) == {**_body(before, quoted), 'summary': 'Dana ([removed]) asked for this.'}
        assert {**after[read], 'asked_by': before[read]['asked_by']} == before[read]
        assert after[read]['asked_by'] == ERASED_ON_THE_BOARD
        assert ADDRESS not in json.dumps({sk: row for sk, row in after.items() if sk.startswith('MSG#')}).lower()
        job = _job(aws)
        assert (job.get(FREE_TEXT), job.get(CLEARED, 0) >= 2) == (2, True)

    def test_a_body_that_is_not_a_message_is_left(self, aws, engineering, worker_context):
        dana, _ = dana_and_oscar(engineering)
        store = _started(engineering, RUN_ENDED, dana)
        engineering['engineering'].put_item(Item={'pk': engineering_runs.run_pk(RUN_ENDED), 'sk': 'MSG#00000009',
                                                  'message': f'not json {ADDRESS}'})
        store.end(RUN_ENDED, 'done', now=NOVEMBER + 300, actor=dana)

        _erase(aws, worker_context)

        assert _rows(engineering, RUN_ENDED)['MSG#00000009']['message'] == f'not json {ADDRESS}'


class TestARunUnderWay:
    def test_named_only_in_its_conversation_is_counted_and_left(self, aws, engineering, worker_context):
        dana, oscar = dana_and_oscar(engineering)
        _started(engineering, RUN_LIVE, oscar)
        _said(engineering, RUN_LIVE, 1, dana, 'Please hold on')
        before = _rows(engineering, RUN_LIVE)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert _rows(engineering, RUN_LIVE) == before
        assert (_job(aws).get(UNDER_WAY), _job(aws).get(COMPLETE)) == (1, False)


def test_the_message_rule_alone():
    """``rewrite``: the person's sender and the address, nothing else; None for a message naming neither."""
    body = json.dumps({'from': {'kind': 'human', 'id': 'sub-1'}, 'summary': 'mail an@example.com, not jan@example.com',
                       'type': 'msg.steer'})
    change = engineering_messages.rewrite({'message': body}, {'sub-1'}, LiteralRedactor('an@example.com'), ERASED)
    assert change is not None
    assert (change.sender, change.summary) == (True, True)
    assert json.loads(change.body) == {'from': {'kind': 'human', 'id': ERASED}, 'type': 'msg.steer',
                                       'summary': 'mail [removed], not jan@example.com'}
    agent = json.dumps({'from': {'kind': 'agent', 'id': 'sub-1'}, 'summary': 'done'})
    assert engineering_messages.rewrite({'message': agent}, {'sub-1'}, LiteralRedactor('an@example.com'), ERASED) is None
