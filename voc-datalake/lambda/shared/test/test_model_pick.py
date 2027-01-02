"""The model check's pick rules (shared/model_pick.py, S2a), and the ranks they walk.

The cases are model_pick_cases.json, which the stream Lambda's suite will run too (S2b; the 12-20 condition),
so a rule of the walk, or a status, changed in one language and not the other is red. The fixture carries its own rank
table, held here to shared/model_config.py's RANKED. The ranks: every model a picker can offer has a line and a rank,
a line's ranks run 1, 2, ... with no tie, oldest first, and the newest of each line has its highest rank
(rulings 4 and 4b)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from shared import model_pick
from shared.model_config import AGENT_ONLY_MODELS, ALLOWED_MODELS, RANKED, WEB_SEARCH_MODELS

FIXTURE: dict[str, Any] = json.loads(Path(__file__).with_name('model_pick_cases.json').read_text())
CASES: list[dict[str, Any]] = FIXTURE['cases']
FIXTURE_RANKED = {model_id: (line, rank) for model_id, (line, rank) in FIXTURE['ranked'].items()}
ROWS = [*ALLOWED_MODELS, *AGENT_ONLY_MODELS, *WEB_SEARCH_MODELS]


@pytest.mark.parametrize('case', CASES, ids=[case['name'] for case in CASES])
def test_each_shared_case_walks_as_it_says(case):
    walk = model_pick.walk(case['primary'], case['fallbacks'], model_pick.verdicts_of(case['row']), FIXTURE_RANKED,
                           case['allowed'], home=case['home'])
    assert list(walk) == case['expect']


def test_the_fixtures_ranks_are_the_allowlists():
    assert FIXTURE_RANKED == RANKED


def test_every_model_a_picker_can_offer_has_a_line_and_a_rank():
    assert [row['id'] for row in ROWS if not isinstance(row.get('line'), str) or not isinstance(row.get('rank'), int)] \
        == []
    assert set(RANKED) == {row['id'] for row in ROWS}


def test_a_lines_ranks_run_from_one_with_no_tie():
    by_line: dict[str, list[int]] = {}
    for line, rank in RANKED.values():
        by_line.setdefault(line, []).append(rank)
    assert {line: sorted(ranks) for line, ranks in by_line.items()} == {
        line: list(range(1, len(ranks) + 1)) for line, ranks in by_line.items()}


def test_the_newest_of_each_line_has_its_highest_rank():
    # (each line is listed newest first, as its descriptions say: its ranks fall from the line's size to 1)
    by_line: dict[str, list[int]] = {}
    for row in ROWS:
        by_line.setdefault(row['line'], []).append(row['rank'])
    assert by_line == {
        line: list(range(len(ranks), 0, -1)) for line, ranks in by_line.items()}


@pytest.mark.parametrize('status', sorted(model_pick.TRANSIENT))
def test_a_transient_read_is_usable_and_a_lasting_failure_is_not(status):
    verdicts = model_pick.verdicts_of({'models': {'m': {'status': status}, 'n': {'status': 'no_access'}}})
    assert (model_pick.usable(verdicts, 'm'), model_pick.usable(verdicts, 'n')) == (True, False)


def test_no_check_yet_is_every_model_usable_and_a_row_rules_once_there():
    assert model_pick.usable(None, 'any') is True
    assert model_pick.usable(model_pick.verdicts_of({'models': {'m': {'status': 'no_quota'}}}), 'm') is False


def test_a_row_that_is_not_a_check_is_no_check_and_one_with_no_models_holds_none():
    assert (model_pick.verdicts_of(None), model_pick.verdicts_of({'pk': 'x'})) == (None, {})


def test_the_shared_status_table_is_this_languages_status_rule():
    table = FIXTURE['statuses']
    assert {status for status in table['usable'] if status not in (model_pick.PASSES, model_pick.NOT_LISTED)} == set(
        model_pick.TRANSIENT)
    assert model_pick.NOT_LISTED in table['usable']  # (ruling S16-2: lasting, but a call may run it)
    assert [model_pick.status_usable(status) for status in table['usable']] == [True] * len(table['usable'])
    assert [model_pick.status_usable(status) for status in table['not_usable']] == [False] * len(table['not_usable'])


@pytest.mark.parametrize('case', FIXTURE['release']['rows'], ids=lambda case: case['name'])
def test_a_row_is_this_releases_by_its_own_stamp_alone(case):
    # (ruling S16-3: another release's row, or one with no stamp, is no check yet until this release's lands)
    assert model_pick.of_this_release(case['row'], FIXTURE['release']['now']) is case['this_release']


def test_a_status_that_is_not_a_string_is_not_usable_and_never_raises():
    # (a damaged row: a list or a map where a status belongs; the call path reads it on every model call)
    try:
        read = model_pick.verdicts_of({'models': {'m': {'status': ['available']}, 'n': {'status': {'S': 'available'}}}})
    except TypeError:
        read = 'raised'
    assert read == {'m': False, 'n': False}
