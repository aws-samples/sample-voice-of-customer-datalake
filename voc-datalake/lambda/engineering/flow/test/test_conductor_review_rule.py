"""(8.00.00) The PR review flow's compatibility rule in the conductor (``shared/review_flows.py`` ``PR_PAGES_REVIEW``,
``conductor.map_source``).

A flow saved from the PR review template before 8.00.00 keeps its map by ``pr_pages`` ("the pages of one pull
request"). In a run started on a pull request (META's ``review``) the conductor reads that map as ``pr_files`` of
that pull request, names the rule in the coordinator's view, and the run goes on to its comment, its stored flow
unchanged; the same flow in a run started on no pull request, and a ``pr_pages`` map for mappers in every run, keep
Y11's meaning (the pages of the repository's pull requests)."""
from __future__ import annotations

import copy
import itertools
from typing import Any

from engineering.flow.conductor import (
    DONE,
    FINISHED,
    READY,
    STOPPED,
    BoardState,
    Flow,
    Plan,
    conduct,
    map_source,
)
from engineering.flow.test.fixtures import STORED_7_47
from engineering.flow.test.test_conductor import Run, _definition
from engineering.runtime.outputs import PAGE_READERS
from shared.engineering_agent_runs import reviews_pull_request
from shared.review_flows import (
    PR_PAGES_REVIEW,
    PR_PAGES_REVIEW_REASON,
    PR_PAGES_REVIEW_SOURCE,
    REVIEW_ROLE,
    pr_pages_review_maps,
)

START, END = ('start', 'start', {}), ('end', 'end', {'status': 'completed'})
#: The PR review flow as a person saved it from the template's version 2 (7.52.00 to 7.x: its input declared, its
#: memory recall on the start step), its map by pr_pages.
SAVED_V2 = _definition(
    [('start', 'start', {'memory': {'recall': True, 'scopes': ['repo'], 'limit': 10}}),
     ('map', 'map', {'shard_by': 'pr_pages', 'shard_cap': 50}),
     ('review', 'agent', {'role': 'pr-reviewer', 'assert': [{'check': 'findings.cite_evidence', 'on_fail': 'block'}]}),
     ('reduce', 'reduce', {}),
     ('comment', 'agent', {'role': 'pr-reviewer', 'assert': [{'check': 'review.commented', 'on_fail': 'block'}]}),
     END],
    [('start', 'map'), ('map', 'review'), ('review', 'reduce'), ('reduce', 'comment'), ('comment', 'end')],
    inputs={'pull_request': {'type': 'pull_request_ref', 'required': True}})


def _mapped(*roles: str) -> dict[str, Any]:
    """A flow whose map by pr_pages is followed, before its reduce, by an agent step of each of ``roles``."""
    steps = [(f's{n}', 'agent', {'role': role}) for n, role in enumerate(roles)]
    ids = ['map', *(step for step, _kind, _params in steps), 'r']
    return _definition([START, ('map', 'map', {'shard_by': 'pr_pages', 'shard_cap': 3}), *steps, ('r', 'reduce', {}),
                        END], [('start', 'map'), *itertools.pairwise(ids), ('r', 'end')])


def _plan(definition: dict[str, Any], **board: Any) -> Plan:
    return conduct(Flow.from_definition(definition), BoardState(**board))


def _view(plan: Plan, step: str) -> dict[str, Any]:
    [item] = [item for item in plan.view()['steps'] if item['step'] == step]
    return item


def test_the_rules_role_is_the_one_reader_of_a_reviewed_pull_requests_files():
    assert PAGE_READERS[PR_PAGES_REVIEW_SOURCE] == frozenset({REVIEW_ROLE})
    assert PR_PAGES_REVIEW in PR_PAGES_REVIEW_REASON


def test_the_rule_reads_the_pr_review_flows_saved_before_8_00_and_no_other_map():
    stored = STORED_7_47['stored-pr-review']   # (7.47.00: no input declared, a memory step before its map)
    assert 'inputs' not in stored
    assert (pr_pages_review_maps(stored), pr_pages_review_maps(SAVED_V2)) == (frozenset({'map'}), frozenset({'map'}))
    assert Flow.from_definition(stored).pr_pages_reviews == frozenset({'map'})
    for other in (_mapped('mapper'), _mapped('pr-reviewer', 'mapper'), _mapped(), STORED_7_47['understand-repository']):
        assert pr_pages_review_maps(other) == frozenset()
    # (both are review flows: a start names the pull request, the one before 7.52.00 too)
    assert reviews_pull_request(stored)
    assert reviews_pull_request(SAVED_V2)
    assert not reviews_pull_request(_mapped('mapper'))


def test_in_a_run_started_on_a_pull_request_a_saved_pr_review_map_reads_its_files_and_says_so():
    plan = _plan(SAVED_V2, review=True)
    state = plan.steps['map']
    assert (state.status, state.source, state.rule, state.reason) == (
        READY, 'pr_files', PR_PAGES_REVIEW, PR_PAGES_REVIEW_REASON)
    item = _view(plan, 'map')
    # (the coordinator's view: the source as read, the rule, and what the saved flow holds)
    assert (item['source'], item['rule'], item['stored'], item['settings']['shard_by']) == (
        'pr_files', PR_PAGES_REVIEW, {'shard_by': 'pr_pages'}, 'pr_files')
    assert item['reason'] == PR_PAGES_REVIEW_REASON
    assert 'read_pull_request_files' in item['next']
    assert plan.fan_out_refusal('map', ['pr_files/1', 'pr_files/2']) is None
    assert 'takes the pages pr_files/1 to pr_files/50' in str(plan.fan_out_refusal('map', ['pr_pages/1']))
    # (the saved flow is unchanged: its copy still maps by pr_pages)
    assert SAVED_V2['nodes'][1]['data']['params']['shard_by'] == 'pr_pages'


def test_an_old_saved_pr_review_flow_runs_to_its_comment():
    saved = copy.deepcopy(SAVED_V2)
    run = Run(saved, shards=('pr_files/1', 'pr_files/2'), review=True)
    assert run.drive() == [('fan_out', 'map'), ('task', 'review', 'pr-reviewer', 'pr_files/1'),
                           ('task', 'review', 'pr-reviewer', 'pr_files/2'), ('task', 'comment', 'pr-reviewer'),
                           ('finished', 'end')]
    after = run.plan()
    assert (after.outcome, after.steps['map'].status, after.steps['map'].rule) == (FINISHED, DONE, PR_PAGES_REVIEW)
    assert saved == SAVED_V2


def test_the_same_flow_in_a_run_started_on_no_pull_request_keeps_y11s_meaning_and_stops_at_its_map():
    # (a run started before 8.00.00 on a commit: no META review; its PR reviewer reads no page of the pull requests)
    plan = _plan(SAVED_V2)
    state = plan.steps['map']
    assert (state.status, state.rule, plan.at) == (STOPPED, '', 'map')
    assert 'a map by pr_pages gives each shard a page' in plan.reason


def test_another_flows_pr_pages_map_keeps_its_meaning_in_a_run_started_on_a_pull_request():
    plan = _plan(_mapped('mapper'), review=True)
    state = plan.steps['map']
    assert (state.status, state.source, state.rule, state.reason) == (READY, 'pr_pages', '', '')
    item = _view(plan, 'map')
    assert 'rule' not in item
    assert item['settings']['shard_by'] == 'pr_pages'
    assert 'read_pull_requests' in item['next']
    assert plan.fan_out_refusal('map', ['pr_pages/1']) is None
    assert 'takes the pages pr_pages/1' in str(plan.fan_out_refusal('map', ['pr_files/1']))
    # (a map by pr_pages with a mapper among its steps is no review's: the rule leaves it, and it stops as before)
    mixed = _plan(_mapped('pr-reviewer', 'mapper'), review=True)
    assert (mixed.steps['map'].status, mixed.steps['map'].rule) == (STOPPED, '')


def test_map_source_reads_shard_by_for_every_map_the_rule_does_not_name():
    flow = Flow.from_definition(_mapped('mapper'))
    assert map_source(flow, BoardState(review=True), flow.steps['map']) == ('pr_pages', '')
    saved = Flow.from_definition(SAVED_V2)
    assert map_source(saved, BoardState(), saved.steps['map']) == ('pr_pages', '')
    assert map_source(saved, BoardState(review=True), saved.steps['map']) == ('pr_files', PR_PAGES_REVIEW)
