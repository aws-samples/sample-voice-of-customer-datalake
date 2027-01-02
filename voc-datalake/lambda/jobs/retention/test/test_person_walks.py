"""voc-retention: person_walks.py's walks of a scope past its Radar rows, a page a step (7.498.00, VBF-2).

The erasure's own cases, end to end: test_persona_copier_erasure.py, test_plan_approver_erasure.py and
test_run_journal_erasure.py. Here, ``scope_start`` / ``scope_step`` alone, in moto: the walks in their order (the
agents', the personas', the plans' (a workspace's by its registry since 8.00.00), each part carried as JSON (a hand-over may come at
any step); a persona partition and the person's plans listing longer than a page; a scope with neither table walks
nothing; a carried part of the wrong shape fails the job.
"""
from __future__ import annotations

from typing import Any, Final
from unittest.mock import patch

import pytest

from jobs.retention import person_walks, plan_approvers
from jobs.retention.test import test_agent_people_fields as people
from jobs.retention.test.people_records_support import approved_plan, walked
from jobs.retention.test.test_agent_people_walk import _Starts
from jobs.retention.test.test_board_ballots import PERSON, _run
from jobs.retention.test.test_persona_copier_erasure import DEPLOYMENT_PROJECT, _copiers, _persona, _seed
from jobs.retention.test.test_plan_approver_erasure import _cap, _meta
from jobs.retention.test.test_workspace_erasure import WS
from shared.ws_repo import WorkspaceScope

agents = people.agents
#: The second sub the person's saved row may name (an earlier account of the same address).
EARLIER: Final = '00000000-0000-4000-8000-0000000000e1'


def _walk(run: dict[str, Any], tables: dict[str, Any], scope: WorkspaceScope | None,
          people_subs: list[str]) -> list[dict[str, Any]]:
    """Every part of the scope's walks from their start to their end, each carried as JSON (a hand-over)."""
    return walked(person_walks.scope_start(run, tables, scope), lambda part: person_walks.scope_step(
        run, tables, scope, part, people_subs, [people.USERNAME], _Starts()))


class TestTheOrder:
    def test_the_deployment_s_scope_walks_the_agents_the_personas_then_the_plans(self, aws, agents):
        # (8.00.00, G69) the plans walk records the approver's cap row's delete in voc-aggregates, as the handler's
        # tables always hold it (handler.py ``_tables``)
        tables = {'agents': agents, 'projects': aws['projects'], 'aggregates': aws['aggregates']}
        parts = _walk(_run(), tables, None, [PERSON])

        # then (8.00.00, the deployment's scope only) the flag rows the person edited (flag_editors.py)
        assert list(dict.fromkeys(next(iter(part)) for part in parts)) == ['fields', 'personas', 'plans', 'flags']

    def test_a_workspace_s_scope_walks_its_own_plans_too(self, aws, agents):
        """8.00.00 (G68): by its agents registry (plan_approvers.py)."""
        parts = _walk(_run(), {'agents': agents, 'projects': aws['projects']}, WorkspaceScope(WS), [PERSON])

        assert list(dict.fromkeys(next(iter(part)) for part in parts)) == ['fields', 'personas', 'plans']

    def test_without_either_table_there_is_no_walk(self):
        assert person_walks.scope_start({}, {}, None) is None


class TestAcrossPages:
    def test_a_persona_partition_longer_than_a_page(self, aws):
        _seed(aws, PERSON)
        _persona(aws, None, DEPLOYMENT_PROJECT, 'persona_dep_two', PERSON)
        run = _run()

        with patch.object(person_walks, 'PERSONAS_PAGE', 1):
            parts = _walk(run, {'projects': aws['projects']}, None, [PERSON])

        assert any(part['personas']['at'] is not None for part in parts)
        assert _copiers(aws, None) == (None, None)
        assert run['persona_copiers_cleared'] == 3

    def test_each_sub_s_plans_listing_longer_than_a_page(self, aws, agents):
        plans = [approved_plan(agents, sub, people.USERNAME) for sub in (PERSON, PERSON, EARLIER)]

        with patch.object(plan_approvers, 'PLANS_PAGE', 1):
            parts = _walk(_run(), {'agents': agents, 'aggregates': aws['aggregates']}, None, [PERSON, EARLIER])

        assert any(part.get('plans', {}).get('from') is not None for part in parts)
        assert [('approver_sub' in _meta(agents, plan_id)) for plan_id in plans] == [False, False, False]
        # 8.00.00 (G69): each sub's listing, then its hidden listing, then its cap row, deleted.
        listings = [part['plans'].get('listing') for part in parts if 'plans' in part]
        assert listings[0] == 'live'
        assert {'hidden', 'cap'} <= set(listings)
        assert [_cap(agents, sub) for sub in (PERSON, EARLIER)] == [None, None]


BAD_PARTS = [
    {'personas': {'from': None, 'listed': False, 'ids': [], 'at': None}},
    {'personas': {'from': None, 'listed': 'no', 'ids': [], 'at': None, 'library': False}},
    {'personas': {'from': None, 'listed': False, 'ids': ['bad id!'], 'at': None, 'library': False}},
    {'personas': {'from': None, 'listed': False, 'ids': [], 'at': None, 'library': 1}},
    {'plans': {'person': 0}},
    {'plans': {'person': 0, 'from': None, 'found': False}},
    {'plans': {'person': 2, 'from': None}},
    {'plans': {'person': True, 'from': None}},
    {'plans': {'person': 0, 'from': 'x'}},
    {'plans': {'person': 0, 'from': None}, 'personas': {}},
    {'board': {'from': None}},
    {},
]


@pytest.mark.parametrize('bad', BAD_PARTS)
def test_a_malformed_part_fails_the_job(aws, agents, bad):
    tables = {'agents': agents, 'projects': aws['projects']}
    with pytest.raises(ValueError, match=r'a carried (person walk|key|personas walk|plans walk) is not'):
        person_walks.scope_step(_run(), tables, None, bad, [PERSON], [people.USERNAME], _Starts())


def test_a_workspace_s_part_never_names_the_deployment_s_plans(agents):
    with pytest.raises(ValueError, match='a carried plans walk is not one'):
        person_walks.scope_step(_run(), {'agents': agents}, WorkspaceScope(WS),
                                {'plans': {'person': 0, 'from': None}}, [PERSON], [people.USERNAME], _Starts())
