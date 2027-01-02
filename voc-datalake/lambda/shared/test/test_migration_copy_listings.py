"""``scripts/workspaces/migration_copy.py`` ``LISTINGS`` and ``list_page``: 3h-M2's listing-row hook (#5 objectives and
#6 participants; #4 conversations adds its own entry), and migration_families.py's split of a person's ``USERCTX#``
partition: only ``config`` moves. No AWS: the puts are recorded."""
from __future__ import annotations

from typing import Any

import pytest

from shared.migration_writes import MIGRATED_AT
from shared.test.migrate_scripts import loaded_script
from shared.test.repo_paths import repo_root

_COPY = repo_root() / 'scripts' / 'workspaces' / 'migration_copy.py'
_FAMILIES = repo_root() / 'scripts' / 'workspaces' / 'migration_families.py'
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
AT = '2026-12-05T08:30:00+00:00'
TABLES = {'participants': 'voc-participants'}


@pytest.fixture(scope='module')
def copy():
    yield from loaded_script('migration_copy', _COPY, ('migration_copy',))


@pytest.fixture(scope='module')
def families():
    yield from loaded_script('migration_families', _FAMILIES, ('migration_families',))


def _listed(copy, family: str, items: list[dict[str, Any]], taken: frozenset = frozenset()):
    put: list[dict[str, Any]] = []

    def put_new(row: dict[str, Any]) -> bool:
        put.append(row)
        return (row['pk'], row['sk']) not in taken

    counts = copy.Counts(lists=True)
    copy.list_page(items, TABLES.get(family, 'voc-aggregates'), family, WS, AT, counts, put_new=put_new)
    return put, counts


def test_a_person_with_objectives_is_listed_by_sub_as_the_store_lists_them(copy):
    put, counts = _listed(copy, 'user_contexts', [{'pk': 'USERCTX#sub-ada', 'sk': 'config'}])
    assert put == [{'pk': f'WS#{WS}#USERCTX_SUBS', 'sk': 'sub-ada', 'migrated_from': {'pk': 'USERCTX#sub-ada'},
                    MIGRATED_AT: AT}]
    assert (counts.listed, counts.listed_already) == (1, 0)


def test_each_participant_partition_is_listed_once_and_the_listing_indexes_nowhere(copy):
    items = [{'pk': 'LIST#l1', 'sk': 'META'}, {'pk': 'LIST#l1', 'sk': 'MEMBER#p1'}, {'pk': 'PERSON#p1', 'sk': 'META'},
             {'pk': 'EMAIL#' + 'a' * 64, 'sk': 'PERSON'}, {'pk': 'LISTS', 'sk': 'x'}, {'pk': 'PERSON#', 'sk': 'META'}]
    put, counts = _listed(copy, 'participants', items)
    assert [row['sk'] for row in put] == ['LIST#l1', 'PERSON#p1', 'EMAIL#' + 'a' * 64]
    assert {row['pk'] for row in put} == {f'WS#{WS}#PARTICIPANTS'}
    assert (counts.listed, counts.listed_already) == (3, 0)


def test_a_listing_row_already_there_is_counted_listed_already(copy):
    taken = frozenset({(f'WS#{WS}#PARTICIPANTS', 'PERSON#p1')})
    put, counts = _listed(copy, 'participants', [{'pk': 'PERSON#p1', 'sk': 'META'}, {'pk': 'LIST#l1', 'sk': 'META'}],
                          taken)
    assert len(put) == 2  # one conditional put each; the taken one is refused by its condition, not read or compared
    assert (counts.listed, counts.listed_already) == (1, 1)


def test_a_family_with_no_listing_puts_nothing_and_shows_no_listing_counts(copy):
    put, _counts = _listed(copy, 'source_runs', [{'pk': 'SOURCE_RUN#s1', 'sk': 'RUN#1'}])
    assert put == []
    assert set(copy.Counts().as_row()) == {'read', 'copied', 'already', 'changed'}
    assert set(copy.Counts(lists=True).as_row()) == {'read', 'copied', 'already', 'changed', 'listed', 'listed_already'}


def test_the_listing_counts_resume_from_the_checkpoint_for_a_listing_family_only(copy):
    row = {'families': {'user_contexts': {'read': 3, 'listed': 2, 'listed_already': 1}, 'source_runs': {'read': 1}}}
    resumed = copy.resumed(row, ['user_contexts', 'source_runs'])
    assert resumed.families['user_contexts'].as_row()['listed'] == 2
    assert resumed.families['user_contexts'].as_row()['listed_already'] == 1
    assert 'listed' not in resumed.families['source_runs'].as_row()


@pytest.mark.parametrize(('sk', 'family', 'kind'), [
    ('config', 'user_contexts', 'moves'),
    ('onboarding', 'person_preferences', 'kept'),
    ('briefing', 'brief_preferences', 'moves'),   # (8.00.00) with the brief, into default's WS#{d}#BRIEF
])
def test_only_a_persons_objectives_and_brief_preferences_move_their_onboarding_stays(families, sk, family, kind):
    form = families.classify('voc-aggregates', 'USERCTX#sub-ada', sk)
    assert (form.family, form.kind) == (family, kind)


def test_a_projects_links_move_with_the_projects_not_the_participants(families):
    form = families.classify('voc-participants', 'PROJECT#proj_1', 'LIST#lst_1')
    assert (form.family, form.kind) == ('projects', 'moves')


def test_a_listing_is_its_own_tables_and_familys_only(copy):
    """``projects`` has forms in voc-projects and voc-participants: a listing is keyed by table and family, so one
    never runs on the other table's walk."""
    put: list[Any] = []
    counts = copy.Counts(lists=True)
    copy.list_page([{'pk': 'USERCTX#sub-ada', 'sk': 'config'}], 'voc-participants', 'user_contexts', WS, AT, counts,
                   put_new=lambda row: put.append(row) or True)
    assert put == []

