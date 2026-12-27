"""(8.00.00, the owner's decision of 2026-12-26) A flow's memory write of scope ``person`` (runtime/person_note.py): a
short note of what the run did, from the run's own record only, sent to the memory API's ``POST /memory`` as the run's
agent principal acting for the person who started it, in the run's scope; what the API answered is the step's record;
no starter, no API and a refusal each pass and say so."""
from __future__ import annotations

from engineering.flow.conductor import TASK_DONE, BoardState, Flow, Plan, StepTask, conduct
from engineering.flow.test.fixtures import STORED_7_47
from engineering.runtime.flow_steps import RunFacts, Written
from engineering.runtime.person_note import MEMORY_PATH, NO_STARTER, NOT_WIRED, note_statement, save_person_note
from engineering.runtime.test.test_company_memory import RUN, STARTER, WORKSPACE, Api
from shared.mcp_delegate import DelegationUnavailable, DomainResult
from shared.project_access import caller_from_claims

FACTS = RunFacts('conn-1', 'Fix the refund total in the export', STARTER, commit='c3' * 20,
                 repo='example-org/harbor')
PR = 'https://github.com/example-org/harbor/pull/7'
SAVED = DomainResult(200, {'memory': {'memory_id': 'mem_0123456789abcdef', 'status': 'proposed'},
                           'deduplicated': False})


def plan(*done: str) -> Plan:
    """The stored bug hunt's plan with ``done`` done: its hunter step by a done task (an agent step is done by its
    task), its board as the coordinator recorded it."""
    tasks = tuple(StepTask(f'task-{step}', step, 'hunter', TASK_DONE) for step in done if step == 'hunt')
    return conduct(Flow.from_definition(STORED_7_47['bug-hunt-and-fix']),
                   BoardState(tasks=tasks, completed=frozenset(done) - {'hunt'}))


def save(api: Api, facts: RunFacts = FACTS, ws: str = 'default', *, function_name: str = 'voc-memory-api',
         link: str = PR) -> Written:
    return save_person_note(ws, RUN, 'note', facts, plan('hunt'), function_name=function_name,
                            pull_request=lambda: link, call=api)


def test_the_note_says_the_run_its_goal_how_far_it_got_and_its_pull_request_and_nothing_else():
    said = note_statement(RUN, FACTS, plan('hunt', 'board'), PR)
    assert said == (f'Engineering run {RUN} on example-org/harbor, goal "Fix the refund total in the export": 2 of '
                    f'its 6 flow steps done; its pull request: {PR}.')
    assert note_statement(RUN, FACTS, plan(), '').endswith(': 0 of its 6 flow steps done; no pull request yet.')
    long_goal = note_statement(RUN, RunFacts('conn-1', 'word ' * 100, STARTER), plan(), '')
    assert '…"' in long_goal
    assert len(long_goal) <= 500


def test_it_posts_the_note_as_the_runs_agent_acting_for_its_starter_and_records_what_the_api_answered():
    api = Api(SAVED)
    written = save(api)
    assert [(item.scope, item.memory_id, item.outcome) for item in written.saved] == [
        ('person', 'mem_0123456789abcdef', 'proposed')]
    (call, claims, workspace), = api.asked
    assert (call.function_name, call.method, call.path) == ('voc-memory-api', 'POST', MEMORY_PATH)
    assert call.body is not None
    assert (call.body['scope'], call.body['kind'], call.body['step']) == ('personal', 'agents', 'note')
    assert PR in call.body['statement']
    assert workspace is None
    caller = caller_from_claims(claims, [])
    assert (caller.agent_id, caller.subject, caller.delegated, caller.is_admin) == (
        f'engineering-run-{RUN}', STARTER, True, False)   # (only the starter's own memory, never an admin)


def test_a_workspaces_run_writes_in_its_own_scope():
    api = Api(SAVED)
    save(api, ws=WORKSPACE)
    assert api.asked[0][2] == WORKSPACE


def test_no_starter_no_api_and_a_refusal_save_nothing_and_say_why():
    api = Api(SAVED)
    assert save(api, RunFacts('conn-1', 'goal', 'agent:fixer')).notes == (NO_STARTER,)
    assert save(api, function_name='').notes == (NOT_WIRED,)
    assert api.asked == []
    refused = save(Api(DomainResult(403, {'error': 'Workspace editor access required'})))
    assert (refused.saved, refused.notes) == ((), ('the memory API answered 403: Workspace editor access required',))
    down = save(Api(DelegationUnavailable('throttled')))
    assert down.notes == ('the memory API could not be asked (throttled)',)
