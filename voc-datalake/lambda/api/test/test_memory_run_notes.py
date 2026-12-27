"""(8.00.00, the owner's decision of 2026-12-26) An engineering run's note in its starter's own memory: ``POST /memory``
from ``agent:engineering-run-<run>`` acting for the person who started the run (api/memory_handler.py,
shared/memory_run_notes.py), on the memory world's moto tables.

The note lands in that person's personal memory only (in the request's workspace with one): live for a person working
AI-driven, ``proposed`` in their Needs review for anyone else (shared/ai_writing.py ``autonomous_write_is_live``, tenet
3); one note a run and step; any other agent, a company scope, no acting person or a workspace viewer is refused and
nothing is written."""
from __future__ import annotations

import boto3
import pytest
from cross_workspace_worlds import ADA_MEMBER_ONLY, WS_A, memory_world

from shared import ai_mode

RUN = '01J8ZQ5V9N3W7X2Y4Z6A8B0C1D'
NOTE = {'scope': 'personal', 'kind': 'agents', 'step': 'note',
        'statement': f'Engineering run {RUN} on example-org/harbor: 2 of its 6 flow steps done; no pull request yet.'}


def run_agent(acting: str = 'sub-ada', agent: str = f'engineering-run-{RUN}') -> dict[str, str]:
    """The run's principal as the engineering runtime sends it (runtime/company_memory.py ``principal_claims``)."""
    return {'sub': f'agent:{agent}', 'cognito:groups': '', 'email': f'agent:{agent}', 'voc:acting_subject': acting}


def _memories() -> list[dict]:
    table = boto3.resource('dynamodb', region_name='us-east-1').Table('memory')
    return [row for row in table.scan(ConsistentRead=True)['Items'] if str(row['sk']).startswith('MEM#')]


def _personal(owner: str, ws: str | None = None) -> list[dict]:
    pk = f'MEM#user#{owner}' if ws is None else f'WS#{ws}#MEM#user#{owner}'
    return [row for row in _memories() if row['pk'] == pk]


def test_a_note_for_a_person_working_ai_driven_lands_live_in_their_own_memory_only(lambda_context):
    with memory_world(lambda_context) as world:
        before = len(_memories())
        status, body = world.call('POST', '/memory', ws=WS_A, caller=run_agent(), body=NOTE)
        assert (status, body['memory']['status'], body['deduplicated']) == (200, 'active', False)
        [note] = _personal('sub-ada', WS_A)
        assert (note['scope'], note['kind'], note['source_kind'], note['statement']) == (
            'personal', 'agents', 'agent', NOTE['statement'])
        assert len(_memories()) == before + 1   # (no one else's memory, no company memory)
        status, listed = world.call('GET', '/memory', ws=WS_A, caller=ADA_MEMBER_ONLY, query={'scope': 'personal'})
        assert status == 200
        assert note['memory_id'] in {item['memory_id'] for item in listed['items']}


@pytest.mark.usefixtures('real_ai_modes')   # (the person's stored way of working is read for real)
def test_a_note_for_anyone_else_waits_as_proposed_in_their_needs_review(lambda_context):
    with memory_world(lambda_context) as world:
        aggregates = boto3.resource('dynamodb', region_name='us-east-1').Table('aggregates')
        ai_mode.set_ai_mode(aggregates, sub='sub-ada', changes={'ai_mode': ai_mode.MODE_AI_ASSISTED},
                            actor_sub='sub-admin')
        status, body = world.call('POST', '/memory', ws=WS_A, caller=run_agent(), body=NOTE)
        assert (status, body['memory']['status']) == (200, 'proposed')
        status, review = world.call('GET', '/memory/review', ws=WS_A, caller=ADA_MEMBER_ONLY)
        assert status == 200
        assert body['memory']['memory_id'] in {item['memory']['memory_id'] for item in review['items']}


def test_one_note_a_run_and_step_and_the_deployments_own_without_a_workspace(lambda_context):
    with memory_world(lambda_context) as world:
        first = world.call('POST', '/memory', ws=None, caller=run_agent(), body=NOTE)[1]
        status, again = world.call('POST', '/memory', ws=None, caller=run_agent(), body=NOTE)
        assert (status, again['deduplicated'], again['memory']['memory_id']) == (
            200, True, first['memory']['memory_id'])
        assert len(_personal('sub-ada')) == 1


def test_another_agent_a_company_scope_no_person_or_a_viewer_is_refused_and_nothing_is_written(lambda_context):
    with memory_world(lambda_context) as world:
        before = _memories()
        assert world.call('POST', '/memory', ws=WS_A, caller=run_agent(agent='a1'), body=NOTE)[0] == 403
        assert world.call('POST', '/memory', ws=WS_A, caller=run_agent(),
                          body={**NOTE, 'scope': 'company'})[0] == 403
        assert world.call('POST', '/memory', ws=None, caller=run_agent(acting=''), body=NOTE)[0] == 403
        assert world.call('POST', '/memory', ws=WS_A, caller=run_agent(acting='sub-vic'), body=NOTE)[0] == 403
        assert world.call('POST', '/memory', ws=WS_A, caller=run_agent(), body={**NOTE, 'step': '../x'})[0] == 400
        assert _memories() == before
