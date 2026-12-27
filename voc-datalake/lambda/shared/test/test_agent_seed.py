"""shared/agent_seed.py: the once-per-scope default and engineering agents, against moto `voc-agents`."""
from datetime import timedelta
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from shared import agent_seed, workflow_schema
from shared import agents_store as store
from shared.engineering_scope import scope_of, use_scope
from shared.exceptions import ValidationError
from shared.project_access import Caller
from shared.test.agents_fixtures import CATEGORIES, agents_env, stored_workflow
from shared.ws_repo import WorkspaceScope

ADMIN = Caller(subject='admin-sub', is_admin=True, username='alice')


@pytest.fixture(autouse=True)
def _fresh_container():
    agent_seed._settled.clear()
    yield
    agent_seed._settled.clear()


def _categories() -> list[dict]:
    return CATEGORIES


def _marker(env) -> dict:
    """The marker row; {} when there is none."""
    return env.agents.get_item(Key=agent_seed.DEFAULT_SEED.key).get('Item') or {}


def _claimed(env, age: timedelta) -> None:
    env.agents.put_item(Item={**agent_seed.DEFAULT_SEED.key, 'state': 'seeding',
                              'claimed_at': store.iso(store.utc_now() - age)})


def test_seeds_once_and_returns_the_agent_id():
    with agents_env() as env:
        agent_id = agent_seed.ensure_default_agent(env.agents, ADMIN, _categories, workspace=None)
        assert store.is_agent_id(agent_id)
        assert _marker(env).get('state') == 'done'
        agent_seed._settled.clear()
        assert agent_seed.ensure_default_agent(env.agents, ADMIN, _categories, workspace=None) is None
        assert len(store.list_agents(env.agents, workspace=None)) == 1


def test_a_settled_marker_never_reads_the_categories():
    with agents_env() as env:
        env.agents.put_item(Item={**agent_seed.DEFAULT_SEED.key, 'state': 'skipped'})
        categories = MagicMock(return_value=CATEGORIES)
        assert agent_seed.ensure_default_agent(env.agents, ADMIN, categories, workspace=None) is None
        categories.assert_not_called()


def test_a_live_claim_is_left_alone_and_not_memoised():
    with agents_env() as env:
        _claimed(env, timedelta(seconds=5))
        assert agent_seed.ensure_default_agent(env.agents, ADMIN, _categories, workspace=None) is None
        assert store.list_agents(env.agents, workspace=None) == []
        # The other request failed meanwhile: this container still retries.
        env.agents.put_item(Item={**agent_seed.DEFAULT_SEED.key, 'state': 'failed'})
        assert agent_seed.ensure_default_agent(env.agents, ADMIN, _categories, workspace=None) is not None


def test_a_stale_claim_is_taken_over():
    with agents_env() as env:
        _claimed(env, agent_seed.STALE_CLAIM + timedelta(minutes=1))
        assert agent_seed.ensure_default_agent(env.agents, ADMIN, _categories, workspace=None) is not None
        assert _marker(env).get('state') == 'done'


def test_a_failed_listing_releases_the_claim_without_a_workflow():
    with agents_env() as env, patch.object(store, 'list_agents', side_effect=RuntimeError('boom')):
        assert agent_seed.ensure_default_agent(env.agents, ADMIN, _categories, workspace=None) is None
        assert _marker(env).get('state') == 'failed'
        assert [w for w in store.list_workflows(env.agents, workspace=None) if w.get('derived_from')] == []


def test_an_unexpected_claim_error_never_raises_and_writes_nothing():
    error = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'x'}}, 'PutItem')
    with agents_env() as env:
        with patch.object(env.agents, 'put_item', side_effect=error):
            assert agent_seed.ensure_default_agent(env.agents, ADMIN, _categories, workspace=None) is None
        assert _marker(env) == {}
        assert store.list_agents(env.agents, workspace=None) == []


def test_a_release_that_fails_is_logged_not_raised():
    with agents_env() as env, patch.object(store, 'create_agent', side_effect=RuntimeError('boom')), \
            patch.object(agent_seed, '_settle', side_effect=ClientError({'Error': {'Code': 'X'}}, 'PutItem')), \
            patch.object(agent_seed.logger, 'exception') as logged:
        assert agent_seed.ensure_default_agent(env.agents, ADMIN, _categories, workspace=None) is None
        messages = [c.args[0] for c in logged.call_args_list]
        assert 'Default agent seeding could not release its marker' in messages
        assert _marker(env).get('state') == 'seeding'


# --- The engineering agents (7.47.00): each with its own marker, seeded once per deployment ---------------------------

def _seeded(env) -> dict[str, dict]:
    return {agent['name']: agent for agent in store.list_agents(env.agents, workspace=None)}


def _marker_of(env, slug: str) -> dict:
    return env.agents.get_item(Key={'pk': f'AGENTSEED#{slug}', 'sk': 'META'}).get('Item') or {}


def test_the_engineering_agents_are_seeded_disabled_with_their_flows_and_a_starting_budget():
    with agents_env() as env:
        created = agent_seed.ensure_engineering_agents(env.agents, ADMIN, _categories, workspace=None)
        agents = _seeded(env)
        assert sorted(agents) == ['Bug fixer', 'Feature builder', 'Issue triage']
        assert len(created) == 3
        bug, feature, triage = agents['Bug fixer'], agents['Feature builder'], agents['Issue triage']
        assert (bug['enabled'], feature['enabled'], triage['enabled']) == (False, False, False)
        # Issue triage takes each labelled issue at its triage stage (its own claim); Bug fixer and Feature builder act
        # on one once its trusted triage says their kind (the heartbeat reads requires_triage on the issue trigger).
        assert triage['triggers'] == [{'kind': 'github_issue', 'label': 'voc-agent', 'trusted_authors': False,
                                       'lookback_days': 7, 'stage': 'triage'}]
        assert bug['engineering'] == {'connection': None, 'language': None, 'feedback_type': 'bug'}
        assert feature['engineering'] == {'connection': None, 'language': None, 'feedback_type': 'feature_request'}
        assert bug['triggers'] == [
            {'kind': 'github_issue', 'label': 'voc-agent', 'trusted_authors': False, 'lookback_days': 7,
             'requires_triage': 'bug'},
            {'kind': 'new_reviews', 'min_new': 5, 'cooldown_hours': 24}]
        assert feature['triggers'] == [
            {'kind': 'github_issue', 'label': 'voc-agent', 'trusted_authors': False, 'lookback_days': 7,
             'requires_triage': 'feature'},
            {'kind': 'new_reviews', 'min_new': 10, 'cooldown_hours': 24}]
        assert (bug['budget']['max_scheduled_runs_per_day'], bug['scope']) == (
            1, {'all': True, 'categories': [], 'subcategories': []})
        decoded = {name: workflow_schema.decode_definition(
            stored_workflow(env.agents, agent['workflow_id'])['definition']) for name, agent in agents.items()}
        flows = {name: flow for name, flow in decoded.items() if flow is not None}
        assert flows.keys() == decoded.keys()
        # Bug hunt and fix alone (Issue triage is its own agent since 7.50.00); Feature from an issue or a PRD; Issue
        # triage, which ends on the issue: each its template, named for its agent.
        # (7.608.00: the plan reviewed between the hunt and the board)
        assert [node['id'] for node in flows['Bug fixer']['nodes']] == [
            'start', 'hunt', 'check', 'board', 'gate', 'commit', 'pr_author', 'pr', 'human']
        assert [node['id'] for node in flows['Issue triage']['nodes']] == ['start', 'classify', 'locate', 'end']
        assert {name: flow['name'] for name, flow in flows.items()} == {
            'Bug fixer': 'Bug fixer workflow', 'Feature builder': 'Feature builder workflow',
            'Issue triage': 'Issue triage workflow'}
        assert {flow['schema'] for flow in flows.values()} == {'voc-workflow/2'}
        assert all(any(node['type'] == 'stop_at_pr' for node in flows[name]['nodes'])
                   for name in ('Bug fixer', 'Feature builder'))
        # The owner's starting budget (2026-11-16): $50 a month each, which Set up shows and an admin may change.
        assert {flow['budget']['monthly_usd'] for flow in flows.values()} == {50}
        assert all(workflow_schema.validate_definition(flow).definition is not None for flow in flows.values())
        assert [_marker_of(env, slug)['state'] for slug in ('issue-triage', 'bug-fixer', 'feature-builder')] == [
            'done', 'done', 'done']


def test_an_existing_deployment_gets_them_once_beside_autonomous_product_and_never_again_once_archived():
    with agents_env() as env:
        # A deployment from before 7.47.00: its default agent seeded long ago, its marker done.
        assert agent_seed.ensure_default_agent(env.agents, ADMIN, _categories, workspace=None) is not None
        agent_seed._settled.clear()
        assert len(agent_seed.ensure_engineering_agents(env.agents, ADMIN, _categories, workspace=None)) == 3
        assert sorted(_seeded(env)) == ['Autonomous Product', 'Bug fixer', 'Feature builder', 'Issue triage']
        bug = _seeded(env)['Bug fixer']
        store.update_agent(env.agents, bug['agent_id'], {'status': 'archived', 'enabled': False},
                           updated_by='admin-sub', now=store.utc_now(), allow_archived=True, workspace=None)
        agent_seed._settled.clear()
        assert agent_seed.ensure_engineering_agents(env.agents, ADMIN, _categories, workspace=None) == []
        assert [a['name'] for a in store.list_agents(env.agents, workspace=None)].count('Bug fixer') == 1


def test_an_engineering_agent_an_admin_already_made_is_not_doubled():
    with agents_env() as env:
        fields = store.normalize_agent({'name': 'Bug fixer', 'scope': {'all': True}}, CATEGORIES)
        fields['workflow_id'] = 'wf_default'
        store.create_agent(env.agents, fields, created_by='admin-sub', now=store.utc_now(), workspace=None)
        assert len(agent_seed.ensure_engineering_agents(env.agents, ADMIN, _categories, workspace=None)) == 2
        assert _marker_of(env, 'bug-fixer')['state'] == 'skipped'
        assert [a['name'] for a in store.list_agents(env.agents, workspace=None)].count('Bug fixer') == 1


def test_a_failed_engineering_seed_releases_its_own_marker_and_leaves_no_flow():
    with agents_env() as env, patch.object(store, 'create_agent', side_effect=RuntimeError('boom')):
        assert agent_seed.ensure_engineering_agents(env.agents, ADMIN, _categories, workspace=None) == []
        assert [_marker_of(env, slug)['state'] for slug in ('issue-triage', 'bug-fixer', 'feature-builder')] == [
            'failed', 'failed', 'failed']
        assert _marker(env) == {}
        assert [w for w in store.list_workflows(env.agents, workspace=None)[1:] if not store.is_archived_workflow(w)] == []


def test_the_seeds_are_the_bundles_automations_with_7_47s_markers_bodies_and_budget():
    seeds = {seed.key['pk']: seed for seed in (agent_seed.DEFAULT_SEED, *agent_seed.ENGINEERING_SEEDS)}
    assert list(seeds) == ['AGENTSEED', 'AGENTSEED#issue-triage', 'AGENTSEED#bug-fixer', 'AGENTSEED#feature-builder']
    assert agent_seed.DEFAULT_SEED.key == {'pk': 'AGENTSEED', 'sk': 'META'}
    assert seeds['AGENTSEED'].flow is None
    assert seeds['AGENTSEED'].body['name'] == 'Autonomous Product'
    for pk in ('AGENTSEED#issue-triage', 'AGENTSEED#bug-fixer', 'AGENTSEED#feature-builder'):
        flow = seeds[pk].flow
        assert flow is not None
        assert flow()['budget'] == {'monthly_usd': 50}
        store.normalize_agent(dict(seeds[pk].body), CATEGORIES)   # (a body the agents API takes)
    assert agent_seed.seeded_flow('bug-fixer')['name'] == 'Bug fixer workflow'
    assert agent_seed.seeded_flow('feature-builder')['nodes'][1]['id'] == 'understand'
    with pytest.raises(LookupError, match='no automation nope'):
        agent_seed.automation('nope')
    with pytest.raises(LookupError, match='no engineering flow template nope'):
        agent_seed._template('nope')


# --- (8.00.00, G3) A workspace's own engineering agents, where the engineering agents run there ----------------------

WS_A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
WS_B = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')
ENGINEERING_SLUGS = ('issue-triage', 'bug-fixer', 'feature-builder')


@pytest.fixture
def engineering_on(monkeypatch):
    monkeypatch.setenv('ENGINEERING_AGENTS', 'on')


def _workspace_markers(env, workspace: WorkspaceScope) -> list[str | None]:
    """Each engineering seed's marker state in ``workspace``'s registry (None: no marker)."""
    return [(env.agents.get_item(Key=agent_seed.marker_key(seed, workspace)).get('Item') or {}).get('state')
            for seed in agent_seed.ENGINEERING_SEEDS]


def _seed_in(env, workspace: WorkspaceScope, *, entered: WorkspaceScope | None = None) -> list[str]:
    """``ensure_engineering_agents`` in ``workspace``, the request inside ``entered``'s engineering scope (the agents
    API's middleware; ``workspace``'s by default)."""
    with use_scope(scope_of((entered or workspace).ws)):
        return agent_seed.ensure_engineering_agents(env.agents, ADMIN, _categories, workspace=workspace)


def test_the_workspace_markers_are_rows_of_its_registry_one_per_automation():
    keys = [agent_seed.marker_key(seed, WS_A) for seed in (agent_seed.DEFAULT_SEED, *agent_seed.ENGINEERING_SEEDS)]
    assert keys == [{'pk': f'{WS_A.prefix}AGENT_REGISTRY', 'sk': f'SEED#{slug}'}
                    for slug in ('autonomous-product', *ENGINEERING_SLUGS)]
    assert keys[0]['sk'] == agent_seed.WORKSPACE_SEED_SK


@pytest.mark.usefixtures('engineering_on')
def test_a_workspace_gets_its_own_engineering_agents_once_in_its_own_keys():
    """G3: Issue triage, Bug fixer and Feature builder are seeded in the workspace (before, only outside one), each
    disabled with its own engineering flow, their markers in its registry; nothing of the deployment's is written."""
    with agents_env() as env:
        assert len(_seed_in(env, WS_A)) == 3
        agents = {agent['name']: agent for agent in store.list_agents(env.agents, workspace=WS_A)}
        assert sorted(agents) == ['Bug fixer', 'Feature builder', 'Issue triage']
        assert {agent['enabled'] for agent in agents.values()} == {False}
        flows = [store.get_workflow(env.agents, agent['workflow_id'], workspace=WS_A) for agent in agents.values()]
        assert all(flow is not None and store.workflow_view(flow)['kind'] == 'engineering' for flow in flows)
        assert _workspace_markers(env, WS_A) == ['done', 'done', 'done']
        assert all(str(row['pk']).startswith(WS_A.prefix) for row in env.agents.scan(ConsistentRead=True)['Items'])
        agent_seed._settled.clear()   # another warm container: the markers hold
        assert _seed_in(env, WS_A) == []
        assert len(store.list_agents(env.agents, workspace=WS_A)) == 3


@pytest.mark.usefixtures('engineering_on')
def test_two_workspaces_each_get_their_own_and_one_seed_never_reaches_the_other():
    with agents_env() as env:
        a_ids = _seed_in(env, WS_A)
        b_ids = _seed_in(env, WS_B)
        assert len(a_ids) == len(b_ids) == 3
        assert not set(a_ids) & set(b_ids)
        assert {a['agent_id'] for a in store.list_agents(env.agents, workspace=WS_A)} == set(a_ids)
        assert {a['agent_id'] for a in store.list_agents(env.agents, workspace=WS_B)} == set(b_ids)
        assert store.list_agents(env.agents, workspace=None) == []
        assert [_marker_of(env, slug) for slug in ENGINEERING_SLUGS] == [{}, {}, {}]


@pytest.mark.usefixtures('engineering_on')
def test_a_seed_for_a_workspace_outside_the_requests_engineering_scope_writes_no_flow_or_agent():
    """A seed of B's run inside A's engineering scope: every flow refused before it is written
    (``engineering_flow_allowed``), each marker released (``failed``) for a later listing in B's own scope."""
    with agents_env() as env:
        assert _seed_in(env, WS_B, entered=WS_A) == []
        assert store.list_agents(env.agents, workspace=WS_B) == []
        assert store.list_workflows(env.agents, workspace=WS_B)[1:] == []
        assert _workspace_markers(env, WS_B) == ['failed', 'failed', 'failed']
        assert len(_seed_in(env, WS_B)) == 3


def test_with_the_engineering_agents_off_a_workspace_gets_no_engineering_flow(monkeypatch):
    monkeypatch.setenv('ENGINEERING_AGENTS', 'off')
    with agents_env() as env:
        assert _seed_in(env, WS_A) == []
        assert store.list_agents(env.agents, workspace=WS_A) == []
        assert _workspace_markers(env, WS_A) == ['failed', 'failed', 'failed']


# --- (8.00.00) Each seeded agent names its automation, so a renamed one is still found ---------------------------------

def test_each_seeded_agent_names_its_automation_and_keeps_it_through_a_rename():
    with agents_env() as env:
        agent_seed.ensure_default_agent(env.agents, ADMIN, _categories, workspace=None)
        agent_seed.ensure_engineering_agents(env.agents, ADMIN, _categories, workspace=None)
        assert {agent['name']: agent['seed'] for agent in store.list_agents(env.agents, workspace=None)} == {
            'Autonomous Product': 'autonomous-product', 'Issue triage': 'issue-triage', 'Bug fixer': 'bug-fixer',
            'Feature builder': 'feature-builder'}
        triage = _seeded(env)['Issue triage']
        store.update_agent(env.agents, triage['agent_id'], {'name': 'Sort the issues'}, updated_by='admin-sub',
                           now=store.utc_now(), workspace=None)
        renamed = _seeded(env)['Sort the issues']
        assert (renamed['seed'], store.agent_view(renamed)['seed']) == ('issue-triage', 'issue-triage')
        # The name is editable, the seed never is (the agents API refuses it as a field).
        with pytest.raises(ValidationError, match='unknown agent fields: seed'):
            store.normalize_agent({'name': 'x', 'seed': 'bug-fixer'}, CATEGORIES)


def test_an_agent_made_by_hand_names_no_seed():
    fields = store.normalize_agent({'name': 'Bug fixer', 'scope': {'all': True}}, CATEGORIES)
    assert 'seed' not in fields
    assert store.agent_view({'agent_id': 'ag_x', 'name': 'Bug fixer'})['seed'] is None


def test_an_agent_seeded_before_gets_its_seed_from_its_marker_once_and_only_there():
    with agents_env() as env:
        agent_seed.ensure_engineering_agents(env.agents, ADMIN, _categories, workspace=None)
        rows = _seeded(env)
        # An agent seeded before 8.00.00: no seed on it, its marker done and naming it.
        for name in ('Issue triage', 'Bug fixer'):
            env.agents.update_item(Key=store.agent_key(rows[name]['agent_id'], workspace=None),
                                   UpdateExpression='REMOVE seed')
        # One that already says another seed is never rewritten.
        env.agents.update_item(Key=store.agent_key(rows['Feature builder']['agent_id'], workspace=None),
                               UpdateExpression='SET seed = :s', ExpressionAttributeValues={':s': 'kept'})
        store.update_agent(env.agents, rows['Issue triage']['agent_id'], {'name': 'Renamed long ago'},
                           updated_by='admin-sub', now=store.utc_now(), workspace=None)
        agent_seed._settled.clear()
        assert agent_seed.ensure_engineering_agents(env.agents, ADMIN, _categories, workspace=None) == []
        assert {agent['name']: agent.get('seed') for agent in store.list_agents(env.agents, workspace=None)} == {
            'Renamed long ago': 'issue-triage', 'Bug fixer': 'bug-fixer', 'Feature builder': 'kept'}


def test_a_marker_naming_an_agent_that_is_gone_stamps_nothing_and_never_fails_the_listing():
    with agents_env() as env:
        env.agents.put_item(Item={'pk': 'AGENTSEED#issue-triage', 'sk': 'META', 'state': 'done',
                                  'agent_id': store.new_agent_id()})
        agent_seed.ensure_engineering_agents(env.agents, ADMIN, _categories, workspace=None)
        names = sorted(agent['name'] for agent in store.list_agents(env.agents, workspace=None))
        assert names == ['Bug fixer', 'Feature builder']   # the stamp made no row


def test_the_listing_order_finds_a_renamed_seeded_automation_by_its_seed():
    renamed = {'agent_id': 'ag_1', 'name': 'Zebra', 'seed': 'issue-triage', 'engineering': {'feedback_type': 'bug'}}
    other = {'agent_id': 'ag_2', 'name': 'Bug fixer', 'engineering': {'feedback_type': 'bug'}}
    by_hand = {'agent_id': 'ag_3', 'name': 'Alpha', 'engineering': {'feedback_type': 'bug'}}
    ordered = sorted([by_hand, other, renamed], key=agent_seed.list_order)
    assert [agent['name'] for agent in ordered] == ['Zebra', 'Bug fixer', 'Alpha']
