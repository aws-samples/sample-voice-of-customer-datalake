"""(8.00.00) A flow's memory step's company recall: the memory API's retrieve, as the run's agent principal acting for
the person who started it, in the run's own scope; every reason it recalls nothing is said."""
from __future__ import annotations

from typing import Any

import pytest

from engineering.runtime.company_memory import RETRIEVE_PATH, CompanyAnswer, principal_claims, recall_company
from shared.mcp_delegate import DelegationUnavailable, DomainCall, DomainResult
from shared.project_access import caller_from_claims

RUN = '01J8ZQ5V9N3W7X2Y4Z6A8B0C1D'
WORKSPACE = 'ws_01J8ZQ5V9N3W7X2Y4Z6A8B0C1E'
STARTER = '4f1c2d3e-0000-4000-8000-000000000001'


class Api:
    """The memory API as ``call_domain`` reaches it: what it was asked, and what it answers."""

    def __init__(self, result: DomainResult | Exception) -> None:
        self.result = result
        self.asked: list[tuple[DomainCall, dict[str, str], str | None]] = []

    def __call__(self, call: DomainCall, *, claims: dict[str, str], workspace: str | None = None) -> DomainResult:
        self.asked.append((call, claims, workspace))
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def recall(api: Api, **given: Any) -> CompanyAnswer:
    return recall_company(**{'run_id': RUN, 'ws': 'default', 'started_by': STARTER, 'goal': 'Fix the refund total',
                             'k': 10, 'function_name': 'voc-memory-api', 'call': api, **given})


ITEMS = {'items': [{'memory_id': 'mem_1', 'scope': 'company', 'kind': 'product',
                    'statement': 'Refunds are shown in the shop currency.', 'supporters': 2},
                   {'memory_id': '', 'statement': 'no id'}, 'not a row', {'memory_id': 'mem_2', 'statement': '  '}]}


def test_it_asks_retrieve_for_the_goal_as_the_runs_agent_principal_acting_for_its_starter() -> None:
    api = Api(DomainResult(200, ITEMS))
    answer = recall(api)
    assert answer == CompanyAnswer(items=(('mem_1', 'product', 'Refunds are shown in the shop currency.'),))
    (call, claims, workspace), = api.asked
    assert (call.function_name, call.method, call.path, call.body) == (
        'voc-memory-api', 'POST', RETRIEVE_PATH, {'query': 'Fix the refund total', 'k': 10})
    assert workspace is None   # (the deployment's run names no workspace)
    # The memory API reads it as a delegated agent, never an administrator, acting for the starter: so company memory
    # only, within the starter's categories (api/memory_handler.py retrieve_memories).
    caller = caller_from_claims(claims, [])
    assert (caller.agent_id, caller.subject, caller.is_admin, caller.delegated) == (
        f'engineering-run-{RUN}', STARTER, False, True)
    assert principal_claims(RUN, STARTER)['cognito:groups'] == ''


def test_a_workspaces_run_recalls_that_workspaces_own_company_memory() -> None:
    api = Api(DomainResult(200, {'items': []}))
    answer = recall(api, ws=WORKSPACE)
    assert api.asked[0][2] == WORKSPACE
    assert answer == CompanyAnswer(note="no company memory relevant to the goal in this workspace's own company memory")


@pytest.mark.parametrize(('given', 'said'), [
    ({'function_name': ''}, 'no memory API is wired to this runtime'),
    ({'goal': '   '}, 'the run has no goal to recall by'),
    ({'started_by': 'agent:fixer'}, 'the run names no person who started it'),
    ({'started_by': ''}, 'the run names no person who started it'),
])
def test_a_recall_that_cannot_be_made_asks_nothing_and_says_why(given: dict[str, Any], said: str) -> None:
    api = Api(DomainResult(200, ITEMS))
    answer = recall(api, **given)
    assert (answer.items, api.asked, said in answer.note) == ((), [], True)


@pytest.mark.parametrize(('result', 'said'), [
    (DomainResult(404, {'message': 'Workspace not found'}), 'the memory API answered 404: Workspace not found'),
    (DomainResult(500, None), 'the memory API answered 500'),
    (DelegationUnavailable('timed out'), 'the memory API could not be asked (timed out)'),
])
def test_an_answer_the_api_refused_is_a_note_never_an_error(result: DomainResult | Exception, said: str) -> None:
    answer = recall(Api(result))
    assert (answer.items, answer.note) == ((), f'company memory not recalled: {said}')
