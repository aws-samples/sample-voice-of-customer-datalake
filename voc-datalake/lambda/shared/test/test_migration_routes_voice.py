"""``scripts/workspaces/migration_routes.py``, M3-4's route ``voice-sessions`` (docs/multi-workspace.md, "The voice
sessions": "M3, after the mark, stamps ``workspace_id`` with default's id on each ``VOICE#`` row naming no workspace
whose pointer default holds"), against moto DynamoDB.

A session's row (``VOICE#{s}`` / ``SESSION`` in voc-projects) stays where it is; its pointer
(``WS#{d}#PROJECT#{id}`` / ``VOICE#{s}``) moved with M2's projects step, and default's projects are its registry
(``WS#{d}#PROJECT_IDS`` / ``{id}``). Without the stamp default's hard delete never releases a deployment row
(shared/voice_sessions.py ``release_workspace_session`` deletes only one naming the workspace). The module is loaded
by path."""
from __future__ import annotations

from typing import Any

import pytest

from shared.test.migrate_scripts import rows_by_key
from shared.test.routes_fixtures import DEFAULT_WS as WS
from shared.test.routes_fixtures import MIGRATION_KEY as KEY
from shared.test.routes_fixtures import (  # noqa: F401  (fixtures, taken by name)
    OTHER_WS,
    PROJECTS,
    lost_lock_run,
    routes,
    routes_store,
    serving_records,
    store,
    tables,
)

ROUTE = 'voice-sessions'


def _session(session: str, project: str, **extra: Any) -> dict[str, Any]:
    return {'pk': f'VOICE#{session}', 'sk': 'SESSION', 'session_id': session, 'project_id': project,
            'transcript': 'a talk', **extra}


ROWS = [
    {'pk': f'WS#{WS}#PROJECT_IDS', 'sk': 'p1', 'created_at': '2026-11-01T09:00:00+00:00'},
    {'pk': f'WS#{WS}#PROJECT_IDS', 'sk': 'p2', 'created_at': '2026-11-02T09:00:00+00:00'},
    {'pk': f'WS#{WS}#PROJECT#p1', 'sk': 'META', 'name': 'a project'},
    {'pk': f'WS#{WS}#PROJECT#p1', 'sk': 'VOICE#s1'},
    {'pk': f'WS#{WS}#PROJECT#p1', 'sk': 'VOICE#s2'},
    {'pk': f'WS#{WS}#PROJECT#p2', 'sk': 'VOICE#s3'},
    {'pk': f'WS#{WS}#PROJECT#p2', 'sk': 'VOICE#s4'},  # its session row is gone (saved as a document when it ended)
    _session('s1', 'p1'),
    _session('s2', 'p1', workspace_id=OTHER_WS),
    _session('s3', 'p2', workspace_id=WS),
    _session('s9', 'p9'),  # a deployment session no pointer of default's names: never stamped
]


def test_a_dry_run_counts_what_it_would_stamp_and_writes_nothing(routes, tables, store):
    projects, workspaces = tables
    before = rows_by_key(projects)
    report = routes.route_voice_sessions(store, WS, KEY, apply=False)
    assert (report.get('status'), report.get('outcome')) == ('ready', 'would_route'), report
    assert (report.get('read'), report.get('routed'), report.get('already'), report.get('elsewhere'),
            report.get('missing')) \
        == (4, 1, 1, 1, 1)
    assert rows_by_key(projects) == before
    assert rows_by_key(workspaces) == {}


def test_a_session_default_points_to_is_stamped_with_its_id_and_default_releases_it(routes, tables, store):
    """The stamp is what default's hard delete reads: ``release_workspace_session`` deletes the row once it names
    default and its project, and never before."""
    from shared.voice_sessions import release_workspace_session
    from shared.ws_repo import WorkspaceScope

    projects, _workspaces = tables
    key = {'pk': 'VOICE#s1', 'sk': 'SESSION'}
    assert release_workspace_session(projects, key, 'p1', workspace=WorkspaceScope(WS)) is False
    report = routes.route_voice_sessions(store, WS, KEY, apply=True)
    assert (report.get('status'), report.get('outcome'), report.get('routed')) == ('ready', 'routed', 1), report
    row = rows_by_key(projects)['VOICE#s1', 'SESSION']
    assert (row.get('workspace_id'), row.get('transcript')) == (WS, 'a talk')
    assert release_workspace_session(projects, key, 'p1', workspace=WorkspaceScope(WS)) is True


def test_another_workspaces_session_and_one_no_pointer_names_are_left(routes, tables, store):
    projects, _workspaces = tables
    routes.route_voice_sessions(store, WS, KEY, apply=True)
    rows = rows_by_key(projects)
    assert rows['VOICE#s2', 'SESSION'].get('workspace_id') == OTHER_WS
    assert 'workspace_id' not in rows['VOICE#s9', 'SESSION']
    assert ('VOICE#s4', 'SESSION') not in rows  # a pointer whose row is gone stamps nothing


def test_a_rerun_stamps_nothing_twice(routes, store):
    routes.route_voice_sessions(store, WS, KEY, apply=True)
    again = routes.route_voice_sessions(store, WS, KEY, apply=True)
    assert (again.get('routed'), again.get('already'), again.get('elsewhere'), again.get('missing')) == (0, 2, 1, 1)


def test_every_session_that_serves_default_is_recorded_and_the_record_closed(routes, tables, store):
    projects, workspaces = tables
    routes.route_voice_sessions(store, WS, KEY, apply=True)
    records = serving_records(workspaces, 'voice-sessions')
    assert set(records) == {f'MIGRATION#serving#{ROUTE}#000000', f'MIGRATION#serving#{ROUTE}#end'}
    assert records[f'MIGRATION#serving#{ROUTE}#end'].get('done') is True
    rows = rows_by_key(projects)
    serving = [rows['VOICE#s1', 'SESSION'], rows['VOICE#s3', 'SESSION']]
    expected = sorted(routes.serving_digest(KEY, row, routes.SESSION_ROUTING_FIELDS) for row in serving)
    assert routes.unpacked_digests(records[f'MIGRATION#serving#{ROUTE}#000000']) == expected


def test_one_project_a_page_records_each_page_and_closes_by_their_count(routes, tables):
    _projects, workspaces = tables
    report = routes.route_voice_sessions(routes_store(routes, tables, page_rows=1), WS, KEY, apply=True)
    assert (report.get('status'), report.get('routed'), report.get('already')) == ('ready', 1, 1), report
    records = serving_records(workspaces, 'voice-sessions')
    assert int(records[f'MIGRATION#serving#{ROUTE}#end'].get('pages', -1)) == 2
    assert [int(records[f'MIGRATION#serving#{ROUTE}#{page:06d}'].get('count', -1)) for page in range(2)] == [1, 1]


def test_a_session_naming_another_project_stops_the_route_by_name(routes, tables, store):
    """A pointer's session must be its project's (``release_workspace_session`` keys on both): one naming another
    project is never stamped default's; the route stops for the operator to look at it."""
    projects, _workspaces = tables
    projects.put_item(Item=_session('s1', 'p7'))
    report = routes.route_voice_sessions(store, WS, KEY, apply=True)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'session_project_differs'), report
    assert 'workspace_id' not in rows_by_key(projects)['VOICE#s1', 'SESSION']


@pytest.mark.parametrize(('change', 'values', 'field', 'kept'), [
    ('SET workspace_id = :v', {':v': OTHER_WS}, 'workspace_id', OTHER_WS),
    ('SET project_id = :v', {':v': 'p7'}, 'project_id', 'p7'),  # the stamp's condition on its project, alone
], ids=['another-workspace', 'another-project'])
def test_a_session_changed_between_the_read_and_the_stamp_is_never_stamped(routes, tables, store, change, values,
                                                                           field, kept):
    """The stamp is conditional on the row still naming no workspace and still naming the pointer's project: a row
    changed in either between the read and the write is never stamped default's, and the route stops by name."""
    from dataclasses import replace

    projects, _workspaces = tables
    real = store.set_if_absent

    def racing(table: str, key: dict[str, str], attribute: str, value: str, **expect: Any) -> bool:
        projects.update_item(Key=key, UpdateExpression=change, ExpressionAttributeValues=values)
        return real(table, key, attribute, value, **expect)

    report = routes.route_voice_sessions(replace(store, set_if_absent=racing), WS, KEY, apply=True)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'session_changed'), report
    row = rows_by_key(projects)['VOICE#s1', 'SESSION']
    assert row[field] == kept
    assert row.get('workspace_id') != WS


def test_more_pointers_in_a_project_than_the_cap_stop_the_route_by_their_own_reason(routes, tables):
    """A project's pointers are read page by page under the same cap; past it the route stops, named apart from the
    registry's cap so the operator knows which to raise."""
    report = routes.route_voice_sessions(routes_store(routes, tables, page_rows=1), WS, KEY, apply=True,
                                         max_pages=1)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'pointer_page_cap_reached'), report


def test_a_lost_lock_stops_the_route_before_any_write(routes, tables, store):
    report, unchanged = lost_lock_run(routes, routes.route_voice_sessions, store, tables)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'lock_lost'), report
    assert unchanged


def test_the_session_read_never_returns_the_talk(routes, store):
    """The route reads a session row by its routing fields only: the transcript never leaves the table."""
    row = store.read_row(PROJECTS, {'pk': 'VOICE#s1', 'sk': 'SESSION'}, routes.SESSION_ROUTING_FIELDS)
    assert row is not None
    assert set(row) <= set(routes.SESSION_ROUTING_FIELDS)
    assert 'transcript' not in routes.SESSION_ROUTING_FIELDS


def test_a_lost_lock_mid_page_stops_before_the_next_project(routes, tables, store):
    """The guard runs before each project, not only each registry page: a lock lost after the first project stops
    the route before the second's sessions are read or stamped."""
    projects, _workspaces = tables
    calls: list[int] = []

    def guard() -> None:
        calls.append(1)
        if len(calls) > 2:  # the page's, then the first project's; lost before the second project
            raise routes.RouteStopped('lock_lost')

    report = routes.route_voice_sessions(store, WS, KEY, apply=True, guard=guard)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'lock_lost'), report
    assert rows_by_key(projects)['VOICE#s1', 'SESSION'].get('workspace_id') == WS  # the first project's, stamped
    assert report.get('read') == 2  # the second project's pointers never read
