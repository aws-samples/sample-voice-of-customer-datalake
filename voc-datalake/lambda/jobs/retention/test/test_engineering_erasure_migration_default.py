"""voc-retention's engineering phases between M2's engineering copy and M3's step 7 (3g3-c Option A's rest, slice 2b;
TENETS.md D5): with -c migrationDefault=<id> (``MIGRATION_DEFAULT_WORKSPACE``) the engineering scope is still the
literal ``default``, but M2 has copied its rows under default's id, so an erasure by email reaches those copies too:
the lineage pass's runs and issue claims, the agents' memory and the runs' actors. Default's own jobs gain no
engineering reach from it (``scope_workspace`` is the engineering scope's alone). The review's fix: the engineering
marks are every run's last phase, so a job failing closed there has made the workspaces' marks, and a malformed
setting is read as none, never failing the import."""
from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, Final
from unittest.mock import patch

import pytest

from engineering.agent_memory import erasure as memory_erasure
from jobs.retention import engineering_actors, engineering_lineage, handler
from jobs.retention.runs import WORKSPACE_LINEAGE_PASSED, carried_state, new_run
from jobs.retention.test import test_engineering_erasure as base
from jobs.retention.test.conftest import PROJECTS_TABLE, days_ago, put_feedback
from jobs.retention.test.test_engineering_erasure import ADDRESS, RUN_ERASED, _account, _erase, _meta, _rows, _run_row
from jobs.retention.test.test_engineering_erasure_scopes import (
    RUN_COPY,
    SCOPE_ID,
    _copied_claim,
    _copied_run,
    _remember,
    _reviews,
)
from jobs.retention.test.test_handler import _profiles, _seed
from jobs.retention.test.test_project_erasure import LIVE, _list_workspace, _persona, _project
from jobs.retention.test.test_project_erasure import A as IN_WS
from jobs.retention.test.test_workspace_erasure import WS, put_workspace_feedback
from shared.platform_workspaces import create_default

#: voc-engineering, voc-agents and a user pool, the handler pointed at them (test_engineering_erasure.py's fixture).
engineering = base.engineering
#: Since when a carried actors walk began (G71's late pass; engineering_late.py ``SINCE``).
WALK_SINCE: Final = '2026-11-01T00:00:00Z'
ERASED: Final = 'erased'


@pytest.fixture
def migration_default() -> Iterator[None]:
    """The deployment with ``-c migrationDefault=<SCOPE_ID>``: the engineering scope still ``default``."""
    with patch.object(engineering_lineage, 'ERASURE_SCOPES', ('default',)), \
            patch.object(engineering_lineage, 'MIGRATION_DEFAULT', SCOPE_ID):
        yield


@pytest.mark.usefixtures('migration_default')
class TestBeforeTheCutOversStep7:
    def test_an_erased_id_leaves_both_the_run_meta_m2_copied_and_its_original(self, aws, engineering, worker_context):
        """The copy under default's id and the original M2 left under ``default``, in one erasure."""
        _reviews(aws)
        copied = _copied_run(engineering, ['fb_erased', 'fb_kept'])
        _run_row(engineering, RUN_ERASED, int(datetime(2026, 11, 20, 9, tzinfo=UTC).timestamp()),
                 ['fb_erased', 'fb_kept'])

        status = _erase(aws, worker_context)['status']

        left = (engineering['engineering'].get_item(Key=copied)['Item']['feedback']['ids'],
                _meta(engineering, RUN_ERASED)['feedback']['ids'])
        assert (status, left) == ('completed', (['fb_kept'], ['fb_kept']))

    def test_an_erased_id_leaves_the_issue_claim_m2_copied(self, aws, engineering, worker_context):
        put_feedback(aws, 'fb_issue', metadata={'email': ADDRESS})
        key = _copied_claim(engineering, 'fb_issue')

        _erase(aws, worker_context)

        assert 'feedback_id' not in engineering['agents'].get_item(Key=key)['Item']

    def test_the_persons_memory_m2_copied_is_erased(self, aws, engineering, worker_context):
        dana = _account(engineering, ADDRESS)
        _remember(engineering, SCOPE_ID, dana)
        _remember(engineering, 'default', dana)

        _erase(aws, worker_context)

        assert _rows(engineering, memory_erasure.person_partition(SCOPE_ID, dana)) == []
        assert _rows(engineering, memory_erasure.person_partition('default', dana)) == []

    def test_the_actors_of_a_run_m2_copied_are_erased(self, aws, engineering, worker_context):
        dana = _account(engineering, ADDRESS, username='dana')
        pk = f'WS#{SCOPE_ID}#RUN#{RUN_COPY}'
        table = engineering['engineering']
        table.put_item(Item={'pk': pk, 'sk': 'META', 'run_id': RUN_COPY, 'status': 'done', 'started_by': dana})
        table.put_item(Item={'pk': f'WS#{SCOPE_ID}#RUNLIST#2026-11', 'sk': f'RUN#2026-11-21T09:00:00Z#{RUN_COPY}',
                             'run_id': RUN_COPY})

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert table.get_item(Key={'pk': pk, 'sk': 'META'})['Item']['started_by'] != dana

    def test_defaults_own_jobs_gain_no_engineering_reach(self):
        assert engineering_lineage.scope_workspace() is None
        assert not engineering_lineage.engineering_job({'workspace_id': SCOPE_ID})
        assert engineering_lineage.engineering_job({})

    def test_the_walks_take_default_then_the_id_and_the_memory_the_same(self):
        assert engineering_lineage.walked_scopes() == ('default', SCOPE_ID)
        # (the memory's erasure walks the deployment's job's fixed scopes, the same)
        assert engineering_lineage.fixed_scopes({}) == engineering_lineage.walked_scopes()


class TestTheMigrationDefault:
    def test_it_is_read_from_the_functions_variable(self):
        assert engineering_lineage.migration_default({}) is None
        assert engineering_lineage.migration_default({'MIGRATION_DEFAULT_WORKSPACE': ''}) is None
        assert engineering_lineage.migration_default({'MIGRATION_DEFAULT_WORKSPACE': SCOPE_ID}) == SCOPE_ID

    @pytest.mark.parametrize('value', ['default', 'ws_short', SCOPE_ID.lower()])
    def test_a_value_that_is_no_workspace_id_is_read_as_none_never_raising(self, value):
        """The import reads it so (``MIGRATION_DEFAULT``): every invocation still starts, and while a default
        migrates its own check fails the job, named (below)."""
        with patch.object(engineering_lineage.logger, 'warning') as warned:
            assert engineering_lineage.migration_default({'MIGRATION_DEFAULT_WORKSPACE': value}) is None
        assert 'names no workspace id' in warned.call_args.args[0]
        assert value not in warned.call_args.args[0]   # the variable's name, never its value

    def test_without_it_the_walk_is_the_engineering_scopes(self):
        with patch.object(engineering_lineage, 'MIGRATION_DEFAULT', None):
            assert engineering_lineage.walked_scopes() == engineering_lineage.ERASURE_SCOPES

    def test_at_step_7_the_same_id_is_walked_once(self):
        """The step 7 deploy sets -c engineeringWorkspace to the same id (and drops -c migrationDefault): either way,
        each scope once."""
        with patch.object(engineering_lineage, 'ERASURE_SCOPES', ('default', SCOPE_ID)), \
                patch.object(engineering_lineage, 'MIGRATION_DEFAULT', SCOPE_ID):
            assert engineering_lineage.walked_scopes() == ('default', SCOPE_ID)


def _migrating_default(aws) -> str:
    """M2's create-default: the migration's default, migrating (its guard and META, as create_default writes them)."""
    return create_default(aws['workspaces'], '2025-03-01T10:00:00+00:00')


def _failed_before_deleting_anything(aws: Any, result: Mapping[str, Any]) -> None:
    """The job failed, named (its audit row's error the unreached copies'), and both reviews are still there."""
    assert (result['status'], result['deleted_items'], aws['feedback'].scan()['Count']) == ('failed', 0, 2)
    assert _audit_errors(aws) == {UNREACHED}


def _audit_errors(aws) -> set[str]:
    return {row['error'] for row in aws['aggregates'].scan()['Items'] if row.get('error')}


#: The failed job's error, as the handler writes it (the class's fixed next step, never the message).
UNREACHED: Final = ('Run failed (EngineeringCopiesUnreached): '
                    + engineering_lineage.EngineeringCopiesUnreached.what_to_do)


@pytest.mark.usefixtures('engineering')
class TestWhileADefaultMigratesWithoutTheFlag:
    """The flag missing, or dropped by a later deploy (3g3-c slice 2b's review): from create-default on M2 may copy the
    engineering rows under default's id (a run record may be lost), so a deployment job that would reach the
    engineering data fails, named, rather than ending completed past the copies (TENETS.md D5)."""

    def test_an_erasure_fails_before_it_deletes_anything(self, aws, worker_context):
        _reviews(aws)
        _migrating_default(aws)

        result = _erase(aws, worker_context)

        _failed_before_deleting_anything(aws, result)

    @pytest.mark.parametrize('named', ['default', 'another'])
    def test_with_the_flag_naming_default_it_completes_and_another_id_fails(self, aws, worker_context, named):
        _reviews(aws)
        default = _migrating_default(aws)

        with patch.object(engineering_lineage, 'ERASURE_SCOPES', ('default',)), \
                patch.object(engineering_lineage, 'MIGRATION_DEFAULT', default if named == 'default' else SCOPE_ID):
            status = _erase(aws, worker_context)['status']

        assert status == ('completed' if named == 'default' else 'failed')

    def test_without_a_migrating_default_nothing_fails(self, aws, worker_context):
        _reviews(aws)

        assert _erase(aws, worker_context)['status'] == 'completed'
        engineering_lineage.require_copies_reached(None)

    def test_a_window_that_reaches_the_engineering_runs_deletes_then_fails_named(self, aws, worker_context):
        """A retention window is checked only as it reaches the engineering data: its deletions stand (a legal
        limit), then it fails named."""
        _profiles(aws, {'id': 'web', 'retention_days': 30})
        _seed(aws, 'fb_old', 'web', days_ago(31))
        _migrating_default(aws)

        result = handler.handle_event({'mode': 'retention'}, worker_context)

        assert (result['status'], result['deleted_items'], aws['feedback'].scan()['Count']) == ('failed', 1, 0)
        assert _audit_errors(aws) == {UNREACHED}

    def test_a_window_failing_at_the_engineering_marks_has_marked_the_workspaces_artifacts(self, aws, worker_context,
                                                                                            monkeypatch):
        """The review's MUST-FIX (D5): the engineering marks are the last phase, so a window that fails closed there
        has walked the workspaces' lineage first: a workspace's persona citing an item it deleted is marked, every day
        between create-default and the flag's deploy."""
        monkeypatch.setenv('PROJECTS_TABLE', PROJECTS_TABLE)
        _profiles(aws, {'id': 'web', 'retention_days': 30})
        _seed(aws, 'fb_old', 'web', days_ago(31))   # the deployment's: the engineering marks are due
        _list_workspace(aws, WS, 'Alpha')
        _project(aws, LIVE, IN_WS)   # its persona cites f1 and f2
        put_workspace_feedback(aws, WS, 'f1', date=days_ago(400))
        _migrating_default(aws)

        result = handler.handle_event({'mode': 'retention'}, worker_context)

        assert (result['status'], result['deleted_items'], result['deleted_workspace_items']) == ('failed', 2, 1)
        assert _persona(aws, LIVE, IN_WS)['input_feedback_ids'] == ['f2']
        assert _audit_errors(aws) == {UNREACHED}

    def test_a_malformed_setting_fails_an_erasure_named_while_a_default_migrates(self, aws, worker_context,
                                                                                 monkeypatch):
        """The review's SHOULD-FIX: the import reads it as none, so the job runs and fails by name with its audit
        row (its error the missing flag's), before it deletes anything."""
        _reviews(aws)
        _migrating_default(aws)
        monkeypatch.setenv(engineering_lineage.MIGRATION_DEFAULT_ENV, 'ws_short')

        with patch.object(engineering_lineage, 'MIGRATION_DEFAULT', engineering_lineage.migration_default()):
            result = _erase(aws, worker_context)

        _failed_before_deleting_anything(aws, result)

    def test_a_window_that_deletes_nothing_never_reaches_them_and_completes(self, aws, worker_context):
        _profiles(aws, {'id': 'web', 'retention_days': 30})
        _migrating_default(aws)

        assert handler.handle_event({'mode': 'retention'}, worker_context)['status'] == 'completed'


class TestWhichJobsAreChecked:
    """handler.py's two conditions (each one clause by clause; the end-to-end cases above)."""

    @pytest.mark.parametrize(('mode', 'remaining', 'checked'), [
        ('erase', ['items', 'agent_memory', 'lineage'], True),
        ('erase', ['board_ballots'], True),
        ('erase', ['workspace_lineage', 'engineering_lineage'], True),
        ('erase', ['exports', 'lineage', 'workspace_lineage'], False),  # no engineering phase in the run
        ('retention', ['items', 'engineering_lineage'], False),  # a window: checked as it reaches them
    ])
    def test_an_erasure_is_checked_up_front_while_an_engineering_phase_is_ahead(self, mode, remaining, checked):
        assert handler._erasure_reaches_engineering({'mode': mode}, remaining) is checked

    @pytest.mark.parametrize(('tables', 'run', 'checked'), [
        ({'engineering', 'agents', 'workspaces'}, {}, True),
        ({'engineering', 'agents', 'workspaces'}, {'workspace_id': SCOPE_ID}, False),  # a workspace's own job
        ({'engineering', 'agents'}, {}, False),  # no voc-workspaces: no migration
        ({'workspaces'}, {}, False),  # no engineering agents
    ])
    def test_only_a_deployment_job_with_the_engineering_tables_and_workspaces_is_checked(self, tables, run, checked):
        stores = {'engineering': engineering_lineage.STORE_ENGINEERING, 'agents': engineering_lineage.STORE_AGENTS,
                  'workspaces': handler.members.STORE_MEMBERS}
        walk: Any = SimpleNamespace(tables={stores[name]: object() for name in tables}, run=run)  # the two fields read
        with patch.object(handler, 'migrating_default', return_value=SCOPE_ID) as read, \
                patch.object(engineering_lineage, 'MIGRATION_DEFAULT', None):
            raised = False
            try:
                handler._require_engineering_copies_reached(walk)
            except engineering_lineage.EngineeringCopiesUnreached:
                raised = True
        assert (raised, read.called) == (checked, checked)


LAST_THREE: Final = [handler.PHASE_ITEMS, handler.PHASE_WORKSPACE_LINEAGE, handler.PHASE_ENGINEERING_LINEAGE]


def _walked(event: dict[str, Any], run: dict[str, Any], *, workspace_due: bool = True,
            engineering: Callable[[dict[str, Any]], dict | None] = lambda _run: None,
            phases: list[str] = LAST_THREE, walked: list[tuple[str, dict | None]] | None = None,
            ) -> list[tuple[str, dict | None]]:
    """``_walk_phases`` over ``phases`` (the deployment's last three; ``_phases`` and every runner stubbed): each
    phase walked, with the cursor it was given, into ``walked`` (kept when the walk raises); ``engineering`` gives the
    engineering phase's result from the run's state."""
    walked = [] if walked is None else walked

    def runner(phase: str) -> Callable[[Any, dict | None], dict | None]:
        def run_phase(walk: Any, cursor: dict | None) -> dict | None:
            walked.append((phase, cursor))
            return engineering(walk.run) if phase == handler.PHASE_ENGINEERING_LINEAGE else None
        return run_phase

    walk: Any = SimpleNamespace(tables={}, run=run, event=event)   # the fields read with no engineering tables
    with patch.object(handler, '_phases', return_value=phases), \
            patch.dict(handler._PHASE_RUNNERS, {phase: runner(phase) for phase in phases}), \
            patch.object(handler.lineage, 'has_work', return_value=workspace_due), \
            patch.object(engineering_lineage, 'has_work', return_value=True):
        handler._walk_phases(walk)
    return walked


class TestTheEngineeringMarksLast:
    """The review's MUST-FIX, by phase (the window's end to end above)."""

    @pytest.mark.parametrize('named', [None, SCOPE_ID])
    def test_every_run_walks_the_workspaces_lineage_before_the_engineering_marks(self, named):
        tables = {name: object() for name in ('projects', engineering_lineage.STORE_ENGINEERING,
                                              engineering_lineage.STORE_AGENTS)}
        walk: Any = SimpleNamespace(tables=tables, run={'mode': 'erase', 'field': 'email', 'workspace_id': named},
                                    owed_only=False)
        with patch.object(engineering_lineage, 'ERASURE_SCOPES', ('default', SCOPE_ID)):
            phases = handler._phases(walk)
        assert phases[-2:] == [handler.PHASE_WORKSPACE_LINEAGE, handler.PHASE_ENGINEERING_LINEAGE]

    def test_a_hand_over_at_the_engineering_marks_carries_that_the_workspaces_lineage_was_passed(self):
        carried: list[dict[str, Any]] = []

        def hand_over(run: dict[str, Any]) -> dict:
            carried.append(carried_state(run))
            return {'status': 'continued'}

        walked = _walked({'mode': 'retention'}, new_run({}, 'retention'), engineering=hand_over)

        assert [phase for phase, _ in walked] == ['items', 'workspace_lineage', 'engineering_lineage']
        assert new_run({'run': carried[0]}, 'retention').get(WORKSPACE_LINEAGE_PASSED) is True

    def test_a_workspaces_lineage_not_due_is_passed_too(self):
        run: dict[str, Any] = {'mode': 'retention'}
        _walked({'mode': 'retention'}, run, workspace_due=False)
        assert run.get(WORKSPACE_LINEAGE_PASSED) is True

    def test_this_builds_hand_over_at_the_engineering_marks_resumes_there(self):
        cursor = {'part': 'runs', 'month': '2026-11', 'start': None}
        walked = _walked({'phase': 'engineering_lineage', 'cursor': cursor},
                         {'mode': 'retention', WORKSPACE_LINEAGE_PASSED: True})
        assert walked == [('engineering_lineage', cursor)]

    def test_the_build_befores_hand_over_there_walks_the_workspaces_lineage_first_from_its_start(self):
        """A run handed over at the engineering marks by the build that walked them first never passed the
        workspaces' lineage: it walks it now, the carried cursor kept for the engineering marks."""
        cursor = {'part': 'claims', 'start': None}
        walked = _walked({'phase': 'engineering_lineage', 'cursor': cursor}, {'mode': 'retention'})
        assert walked == [('workspace_lineage', None), ('engineering_lineage', cursor)]

    def test_a_resumed_phase_this_build_does_not_list_walks_each_phase_once(self):
        """The engineering marks no longer in the list (the tables or the scope gone): the list from its start,
        nothing put ahead of it."""
        listed = [handler.PHASE_ITEMS, handler.PHASE_WORKSPACE_LINEAGE]
        walked = _walked({'phase': 'engineering_lineage'}, {'mode': 'retention'}, phases=listed)
        assert walked == [('items', None), ('workspace_lineage', None)]

    @pytest.mark.parametrize(('event', 'made'), [
        ({'phase': 'engineering_lineage', 'cursor': {'part': 'claims', 'start': None}}, [('workspace_lineage', None)]),
        ({'phase': 'workspace_lineage', 'cursor': {'start': 'x'}}, [('workspace_lineage', {'start': 'x'})]),
        ({}, []),   # from the start: checked before it changes anything
    ])
    def test_an_erasure_with_the_workspaces_lineage_ahead_is_checked_after_it(self, event, made):
        """Security's round 1: an erasure resumed with the workspaces' lineage ahead of the engineering marks (a
        hand-over in that phase, or the build before's at the engineering marks) makes those marks, then fails named
        before the engineering marks; from the start it still fails before anything."""
        walked: list[tuple[str, dict | None]] = []
        unreached = engineering_lineage.EngineeringCopiesUnreached('a default migrates')
        with patch.object(handler, '_require_engineering_copies_reached', side_effect=unreached), \
                pytest.raises(engineering_lineage.EngineeringCopiesUnreached):
            _walked(event, {'mode': 'erase'}, walked=walked)
        assert walked == made


class TestTheActorsCursor:
    @pytest.mark.usefixtures('migration_default')
    def test_a_carried_second_scope_is_the_migration_defaults(self):
        part = {**engineering_actors._scope_start(1, WALK_SINCE), 'month': '2026-11'}
        assert engineering_actors._checked(part, engineering_lineage.walked_scopes())['scope'] == 1

    def test_without_the_flag_a_second_scope_is_refused(self):
        with patch.object(engineering_lineage, 'MIGRATION_DEFAULT', None), \
                pytest.raises(ValueError, match='engineering actors walk'):
            engineering_actors._checked({**engineering_actors._scope_start(1, WALK_SINCE), 'month': '2026-11'},
                                        engineering_lineage.walked_scopes())
