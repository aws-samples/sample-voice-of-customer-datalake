"""The run's coach saying its proposal on the bus (8.00.00, runtime/coach_voice.py): from its own run-scoped source,
on the coach role's session narrowed to putting events, best effort."""
from __future__ import annotations

import json
from typing import Any

from engineering.bus.publish import new_event_id
from engineering.bus.schema import parse
from engineering.bus.senders import judge
from engineering.runtime.coach_voice import COACH_AGENT, NOTHING_PROPOSED, say_proposal
from engineering.runtime.interface import RuntimeRefused
from engineering.runtime.launcher import VOICE_SESSION_POLICY, Launcher, RoleSession
from engineering.runtime.test.conftest import ROLE_ARNS, RUN, FakeSts
from engineering.test.fake_clients import FakeEventBus

SOURCE = f'voc.engineering/coach/default/{RUN}'
PROPOSED = {'schema': 'voc-msg/1', 'event_id': new_event_id(), 'ws': 'default', 'run_id': RUN, 'thread_id': 't-1',
            'task_id': 't-1', 'attempt': 1, 'from': {'kind': 'coach', 'id': f'coach-{RUN}'},
            'to': {'kind': 'run', 'id': RUN}, 'type': 'skill.proposed', 'summary': 'Fixer: run the whole suite.',
            'refs': {'s3': []}, 'at': '2026-11-12T09:00:00.000000Z'}
ANNOUNCEMENT = {'source': SOURCE, 'message': PROPOSED}


def _say(events: FakeEventBus, sts: FakeSts, announcement: dict[str, Any] | None = ANNOUNCEMENT,
         bus: str = 'voc-engineering-test') -> tuple[dict[str, Any], list[RoleSession]]:
    sessions: list[RoleSession] = []

    def client_for(session: RoleSession, region: str) -> FakeEventBus:
        assert region == 'us-west-2'
        sessions.append(session)
        return events

    said = say_proposal(announcement, launcher=Launcher(sts, ROLE_ARNS), bus_name=bus, region='us-west-2',
                        run_id=RUN, connection='conn-harbor', client_for=client_for)
    return said, sessions


def test_the_proposal_is_put_from_the_coachs_own_source_on_its_roles_narrowed_session():
    events, sts = FakeEventBus(), FakeSts()
    said, sessions = _say(events, sts)
    (entry,) = events.entries
    assert (entry['Source'], entry['DetailType'], entry['EventBusName']) == (SOURCE, 'skill.proposed',
                                                                            'voc-engineering-test')
    assert said == {'published': True, 'event_id': PROPOSED['event_id']}
    (call,) = sts.calls
    assert call['RoleArn'] == ROLE_ARNS['coach']
    assert json.loads(call['Policy']) == VOICE_SESSION_POLICY   # (putting events, nothing else of the role's)
    assert {tag['Key']: tag['Value'] for tag in call['Tags']} == {
        'ws': 'default', 'run': RUN, 'agent': COACH_AGENT, 'connection': 'conn-harbor'}
    assert call['RoleSessionName'] == f'{RUN}.0'
    assert len(sessions) == 1
    assert judge(parse(json.loads(entry['Detail'])), SOURCE).allowed   # (the router takes it from that source)


def test_nothing_proposed_no_bus_and_a_refusing_bus_are_outcomes_never_errors():
    sts = FakeSts()
    assert _say(FakeEventBus(), sts, announcement=None)[0] == {'published': False, 'reason': NOTHING_PROPOSED}
    assert _say(FakeEventBus(), sts, bus='')[0]['published'] is False
    assert sts.calls == []   # (no session for nothing to say)
    said, _ = _say(FakeEventBus(fails=True), sts)
    assert (said['published'], 'could not be reached' in said['reason']) == (False, True)


def test_an_announcement_off_the_schema_is_not_put():
    events = FakeEventBus()
    said, _ = _say(events, FakeSts(), announcement={'source': SOURCE, 'message': {**PROPOSED, 'type': 'nope'}})
    assert (said['published'], events.entries) == (False, [])


class _RefusingLauncher:
    def voice_for(self, *, role: str, connection: str, run_id: str, agent_id: str) -> RoleSession:
        del connection, run_id, agent_id   # (the protocol's signature)
        raise RuntimeRefused(f'no execution role for {role}')


def test_a_refused_coach_session_is_the_bus_not_reached_never_an_announcement_off_the_schema():
    # (RuntimeRefused is a ValueError: the schema's except must not take it)
    events = FakeEventBus()
    said = say_proposal(ANNOUNCEMENT, launcher=_RefusingLauncher(), bus_name='voc-engineering-test', region='us-west-2',
                        run_id=RUN, connection='conn-harbor', client_for=lambda _session, _region: events)
    assert said == {'published': False, 'reason': 'the bus could not be reached as the coach'}
    assert events.entries == []
