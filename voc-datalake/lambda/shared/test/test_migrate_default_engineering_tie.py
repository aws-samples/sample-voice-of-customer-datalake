"""Precondition 2's ``family_forms`` left ``DECLARED`` (scripts/workspaces/migrate_default.py) in 3g3-c slice 2b, tied
to what makes the engineering agents' rows safe to copy into default (voc-mp-d's 12-10 tie; TENETS.md D5, tenet 6):
each line here fails if its part is taken away while the entry stays out.

1. The engineering board API's and the broker's function URLs refuse a write under the freeze (engineering/freeze.py
   ``write_refusal``; their behaviour: lambda/engineering/test/test_freeze.py).
2. M1's quiescence counts a live engineering run busy (``engineering_runs`` in migration_quiet.py ``WORK``).
3. The D5 window is closed: before M3's step 7 an erasure by email walks default's id beside ``default`` once
   -c migrationDefault names it (engineering_lineage.py ``walked_scopes``), and M2's two engineering steps refuse
   until voc-retention carries it (migrate_copy.py ``ERASURE_NOT_READY``; test_migrate_copy_engineering.py).
"""
from __future__ import annotations

import re
from unittest.mock import patch

import pytest

from engineering.board import api as board
from engineering.connectors import handler as broker
from jobs.retention import engineering_lineage
from shared.test.migrate_scripts import migrate_copy_script
from shared.test.repo_paths import load_module_from_path, repo_root

DEFAULTS_ID = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
#: The call each function URL's dispatch makes before a write (a comment or a docstring naming it does not count); the
#: broker's names its run's own scope (8.00.00 review: ``write_refusal(scope)``), the board's the process scope.
REFUSAL = re.compile(r'^\s+if .*\(refused := write_refusal\((?:scope)?\)\) is not None:', re.MULTILINE)


@pytest.fixture(scope='module')
def m1():
    return load_module_from_path('migrate_default_tie', repo_root() / 'scripts' / 'workspaces' / 'migrate_default.py')


@pytest.fixture(scope='module')
def m2():
    yield from migrate_copy_script()


def test_family_forms_is_no_longer_declared(m1):
    assert 'family_forms' not in {name for _number, name, _why in m1.DECLARED}


@pytest.mark.parametrize('module', [board, broker], ids=['board', 'broker'])
def test_each_engineering_function_url_refuses_a_write_under_the_freeze(module):
    source = (repo_root() / 'lambda' / module.__name__.replace('.', '/')).with_suffix('.py').read_text('utf-8')
    assert REFUSAL.search(source), module.__name__


def test_only_named_reads_go_on_under_the_freeze():
    assert {'tasks', 'inbox', 'knowledge', 'knowledge_packages', 'skill', 'memory', 'direction'} == board.READ_OPS
    assert {'post_comment', 'label_issue', 'push_bundle', 'open_or_update_draft_pr', 'open_upstream_pr',
            'push_approved_docs'} == broker.WRITING_OPERATIONS


def test_m1_counts_a_live_engineering_run_busy(m1):
    assert 'engineering_runs' in m1.quiet.WORK


def test_an_erasure_reaches_defaults_id_before_the_cut_overs_step_7():
    with patch.object(engineering_lineage, 'ERASURE_SCOPES', ('default',)), \
            patch.object(engineering_lineage, 'MIGRATION_DEFAULT', DEFAULTS_ID):
        assert engineering_lineage.walked_scopes() == ('default', DEFAULTS_ID)
        assert engineering_lineage.fixed_scopes({}) == ('default', DEFAULTS_ID)


def test_m2s_engineering_steps_wait_for_the_flag(m2):
    assert {'engineering', 'engineering-agents'} == m2.ERASURE_GATED_STEPS
    assert m2.MIGRATION_DEFAULT_ENV == engineering_lineage.MIGRATION_DEFAULT_ENV
    flag = (repo_root() / 'lib' / 'utils' / 'migration-default.ts').read_text('utf-8')
    assert f"MIGRATION_DEFAULT_ENV = '{m2.MIGRATION_DEFAULT_ENV}'" in flag


def test_the_bucket_copy_waits_for_the_erasures_reach_as_the_rows_do(m2):
    """7.589.00: the engineering bucket's erasure built (7.582.00, 7.589.00), E2's hold is lifted and its objects step
    waits for voc-retention to walk default's id as the rows' steps do (test_migrate_copy_engineering_objects.py)."""
    assert not hasattr(m2, 'ENGINEERING_OBJECTS_HELD')
    assert m2.ERASURE_NOT_READY == 'erasure_not_ready'


def test_engineering_flows_stay_out_of_a_workspaces_library_until_slice_3():
    """What family_forms also named: the Agents API still refuses an engineering flow in a workspace's library
    (lambda/api/agents_handler.py); 3g3-c slice 3 opens the engineering routes in default after the move."""
    agents = (repo_root() / 'lambda' / 'api' / 'agents_handler.py').read_text('utf-8')
    assert '_refuse_engineering_flow_in_workspace(definition, context)' in agents
