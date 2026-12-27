"""(8.00.00) Which flows review a pull request (``engineering_agent_runs.reviews_pull_request``) and which maps the PR
review flow's compatibility rule reads (``review_flows.pr_pages_review_maps``), on the fixture the web app's port
(``frontend/src/pages/Agents/startRunRules.ts`` ``reviewsPullRequest``) is tested against too:
``frontend/src/test/reviewFlows.json``."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from shared.engineering_agent_runs import PULL_REQUEST_INPUT, reviews_pull_request
from shared.review_flows import PR_PAGES, REVIEW_ROLE, pr_pages_review_maps

FIXTURE = Path(__file__).resolve().parents[3] / 'frontend' / 'src' / 'test' / 'reviewFlows.json'
CASES: list[dict[str, Any]] = json.loads(FIXTURE.read_text(encoding='utf-8'))


@pytest.mark.parametrize('case', CASES, ids=[case['name'] for case in CASES])
def test_each_flow_reviews_a_pull_request_as_the_fixture_says(case: dict[str, Any]) -> None:
    assert reviews_pull_request(case['definition']) is case['reviews']
    assert pr_pages_review_maps(case['definition']) == frozenset(case['pr_pages_review_maps'])


def test_the_fixture_holds_each_way_a_flow_is_or_is_not_a_review():
    # (a declared input, the rule's map with and without one, and a pr_pages map that keeps its meaning)
    assert {case['reviews'] for case in CASES} == {True, False}
    assert any(case['pr_pages_review_maps'] and 'inputs' not in case['definition'] for case in CASES)
    assert any(not case['reviews'] and PR_PAGES in json.dumps(case['definition']) for case in CASES)
    assert (PULL_REQUEST_INPUT, REVIEW_ROLE) == ('pull_request_ref', 'pr-reviewer')


def test_a_definition_off_its_shape_is_no_review():
    for definition in ({}, {'nodes': 'x', 'edges': None}, {'nodes': [None, {'id': 3}], 'edges': [None, {'source': 1}]},
                       {'nodes': [{'id': 'map', 'type': 'map', 'data': {'params': {'shard_by': PR_PAGES}}}],
                        'edges': []}):
        assert (reviews_pull_request(definition), pr_pages_review_maps(definition)) == (False, frozenset())
