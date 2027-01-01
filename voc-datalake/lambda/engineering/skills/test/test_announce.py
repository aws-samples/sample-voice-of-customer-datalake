"""An administrator's skill decision said on the bus (8.00.00, skills/announce.py): to the run the changed version
came from, as the person, after the store's transaction; a change no run made is kept on its log row only."""
from __future__ import annotations

from collections.abc import Callable, Iterator
from datetime import UTC, datetime

import pytest
from botocore.exceptions import ClientError

from engineering.board.test.table import TABLE, engineering_table
from engineering.bus.publish import PublishError
from engineering.bus.schema import Message, parse
from engineering.bus.senders import judge
from engineering.knowledge.store import Actor
from engineering.skills.announce import NO_BUS, NO_RUN, NOT_A_PARTY, NOT_REACHED, UNREAD_RUN, say_decision
from engineering.skills.model import Reason, SkillContent, SkillError
from engineering.skills.store import Announcement, Change, SkillStore, SkillVersion
from engineering.skills.test.fixtures import RUN, content, stricter

WS = 'default'
#: A connection's own skill: a version's why may name the run it came from there (never on the shared skill).
CONN = 'conn-harbor'
AT = datetime(2026, 11, 12, 9, 30, tzinfo=UTC)
ADMIN = Actor('admin-sub-1', 'person', admin=True)
NO_GO = Reason(RUN, 'no_go', 'The gate caught an untested change.')
WHY = Reason(comment='The first Fixer skill.')


class Bus:
    def __init__(self, fails: bool = False) -> None:
        self.sent: list[Message] = []
        self.fails = fails

    def publish(self, message: Message) -> None:
        if self.fails:
            raise PublishError('the bus refused it')
        self.sent.append(message)


@pytest.fixture
def store() -> Iterator[SkillStore]:
    with engineering_table() as client:
        yield SkillStore(client, TABLE, now=lambda: AT)


def _version_of(store: SkillStore) -> Callable[[str, int], SkillVersion]:
    return lambda connection, number: store.version(WS, connection, 'fixer', number)


def _accepted(store: SkillStore, reason: Reason, skill: SkillContent | None = None) -> Change:
    """A version of the connection's skill proposed with ``reason`` on the one it runs, then accepted."""
    base = store.resolved(WS, CONN, 'fixer')
    proposed = store.propose_version(WS, CONN, 'fixer', skill or content(), proposer=ADMIN, reason=reason, base=base)
    return store.accept_version(WS, CONN, 'fixer', proposed.version.version, ADMIN)


def test_an_acceptance_of_a_version_a_run_made_is_said_to_that_run_as_the_person(store: SkillStore) -> None:
    change = _accepted(store, NO_GO)
    assert change.announcement is not None
    bus = Bus()
    said = say_decision(bus, change.announcement, change.version, by='admin-sub-1', version_of=_version_of(store))
    (message,) = bus.sent
    assert (said.published, said.run_id, said.event_id) == (True, RUN, message.event_id)
    assert (message.type, message.run_id, message.sender.kind, message.sender.id, message.to.kind, message.to.id) == (
        'skill.accepted', RUN, 'human', 'admin-sub-1', 'run', RUN)
    assert judge(parse(message.to_dict()), 'voc.engineering/api').allowed   # (the router takes it from the API)
    again = Bus()
    say_decision(again, change.announcement, change.version, by='admin-sub-1', version_of=_version_of(store))
    assert again.sent[0].event_id == message.event_id   # (made from the change: a second publish is a redelivery)


def _rolled_back(store: SkillStore) -> tuple[Change, Announcement]:
    """Two accepted versions, then a rollback to the first: the rollback and its announcement."""
    _accepted(store, WHY)
    _accepted(store, NO_GO, stricter())
    rolled = store.roll_back_to(WS, CONN, 'fixer', 1, ADMIN, 'The stricter rule doubled the run time.')
    assert rolled.announcement is not None
    return rolled, rolled.announcement


def test_a_rollback_is_said_to_the_run_of_the_version_it_replaced(store: SkillStore) -> None:
    rolled, announcement = _rolled_back(store)
    bus = Bus()
    said = say_decision(bus, announcement, rolled.version, by='admin-sub-1', version_of=_version_of(store))
    assert (said.published, said.run_id, bus.sent[0].type) == (True, RUN, 'skill.rolled_back')


@pytest.mark.parametrize('error', [
    ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'slow down'}}, 'GetItem'),
    SkillError('the stored version does not parse')])
def test_a_rollback_whose_replaced_version_cannot_be_read_is_a_reason_never_an_error(
        store: SkillStore, error: Exception) -> None:
    """(8.00.00 review, engineering-18) The rollback is committed before it is said: a throttled or unparsable read
    of the version it replaced is a reason on the answer, never a 5xx that a retry would meet as a 409."""
    rolled, announcement = _rolled_back(store)

    def unread(_connection: str, _number: int) -> SkillVersion:
        raise error

    bus = Bus()
    said = say_decision(bus, announcement, rolled.version, by='admin-sub-1', version_of=unread)
    assert (said.published, said.reason, bus.sent) == (False, UNREAD_RUN, [])


def test_a_change_no_run_made_is_kept_on_its_log_row_only(store: SkillStore) -> None:
    change = _accepted(store, WHY)
    assert change.announcement is not None
    bus = Bus()
    said = say_decision(bus, change.announcement, change.version, by='admin-sub-1', version_of=_version_of(store))
    assert (said.published, said.reason, bus.sent) == (False, NO_RUN, [])
    assert said.view() == {'published': False, 'reason': NO_RUN}


def test_no_bus_a_bus_that_fails_and_a_person_off_a_party_id_are_reasons_never_errors(store: SkillStore) -> None:
    change = _accepted(store, NO_GO)
    assert change.announcement is not None
    lookup = _version_of(store)
    assert say_decision(None, change.announcement, change.version, by='admin-sub-1', version_of=lookup).reason == NO_BUS
    assert say_decision(Bus(fails=True), change.announcement, change.version, by='admin-sub-1',
                        version_of=lookup).reason == NOT_REACHED
    assert say_decision(Bus(), change.announcement, change.version, by='not a party id',
                        version_of=lookup).reason == NOT_A_PARTY
