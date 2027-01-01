"""voc-workspace-export's engineering agents' own rows and its secret scan (8.00.00, W7d): a workspace's export carries
its voc-agents engineering rows (connections, their audit and CI attestations, Apps, issue claims, triage), never
another workspace's or the deployment's, never the App setup's one-time states or the Kiro listings; and every
engineering row and session transcript is scanned for a credential before it is written (secret_scan.py)."""
from __future__ import annotations

import json
from typing import Any, Final
from unittest.mock import MagicMock, patch

import pytest

from jobs.test.engineering_scope_fixtures import RUN
from jobs.workspace_export import engineering_agents
from jobs.workspace_export.test import test_engineering as base
from jobs.workspace_export.test.conftest import OTHER, WS, World
from jobs.workspace_export.test.test_handler import _jsonl
from shared.engineering_agents_partitions import connections_audit_pk
from shared.ws_repo import OutOfScopeError, WorkspaceScope

engineering = base.engineering
#: A credential-shaped value, built at run time (no literal token in the repository).
TOKEN: Final = 'gh' + 'p_' + 'Q7w2' * 9
SCOPES: Final = ('default', WS, OTHER)


def _rows_of(ws: str) -> list[dict[str, Any]]:
    """A row of each of ``ws``'s engineering families in voc-agents, as the engineering module keys them."""
    connections = f'CONNECTIONS#{ws}'
    return [
        {'pk': connections, 'sk': 'CONNECTION#harbor', 'connection_id': 'harbor', 'repository': f'{ws}/harbor',
         'credential_set': True, 'gsi1pk': 'X', 'ttl': 1},
        {'pk': connections, 'sk': 'LOG#2026-12-01T09:00:00Z#a1b2c3d4', 'action': 'created', 'by': f'admin of {ws}',
         'reason': f'pasted {TOKEN} by mistake'},
        {'pk': connections, 'sk': 'GITHUB_APP#123456', 'slug': 'harbor-agent', 'webhook': True},
        {'pk': f'{connections}#CI#harbor', 'sk': 'V#000001', 'state': 'attested'},
        {'pk': f'ISSUE_RUN#{ws}', 'sk': f'{ws}/harbor#12', 'engineering_run_id': RUN},
        {'pk': f'ISSUE_TRIAGE#{ws}', 'sk': f'{ws}/harbor#12', 'verdict': 'act'},
        # (8.00.00, stream A2) an audit row written since then, in the connections' audit partition of its own
        {'pk': _audit_partition(ws), 'sk': 'LOG#2027-01-02T09:00:00Z#e5f6a7b8', 'action': 'removed',
         'by': f'admin of {ws}'},
    ]


def _audit_partition(ws: str) -> str:
    """The connections' audit partition of ``ws`` (engineering/connectors/connections.py ``audit_partition``)."""
    return 'AUDIT#engineering#connections' if ws == 'default' else connections_audit_pk(ws)


#: What the export leaves out of a workspace's voc-agents engineering rows, whatever the scope.
LEFT_OUT: Final = ('#SETUP', 'KIRO_LISTING#')


@pytest.fixture
def agents_rows(world: World, engineering: Any) -> None:
    del engineering
    for scope in SCOPES:
        for row in _rows_of(scope):
            world.agents.put_item(Item=row)
        world.agents.put_item(Item={'pk': f'CONNECTIONS#{scope}#SETUP', 'sk': 'STATE#' + 'a' * 64, 'purpose': 'x'})
        world.agents.put_item(Item={'pk': f'KIRO_LISTING#{scope}', 'sk': RUN, 'models': ['claude-opus-5.5']})


@pytest.mark.usefixtures('agents_rows')
class TestTheEngineeringAgentsRows:
    def test_carries_each_of_its_own_rows_once_and_nothing_else(self, world):
        files, _payloads = base._export(world)

        rows = _jsonl(files, 'engineering_agents')
        assert sorted((row['pk'], row['sk']) for row in rows) == sorted((row['pk'], row['sk']) for row in _rows_of(WS))

    def test_carries_none_of_another_workspaces_the_deployments_the_setup_states_or_the_listings(self, world):
        files, _payloads = base._export(world)

        text = json.dumps(_jsonl(files, 'engineering_agents'))
        assert [word for word in (OTHER, 'default', *LEFT_OUT) if word in text] == []

    def test_each_row_loses_its_index_keys_expiry_and_secret_named_keys_and_its_secrets(self, world):
        files, _payloads = base._export(world)

        rows = {row['sk']: row for row in _jsonl(files, 'engineering_agents')}
        assert rows['CONNECTION#harbor'] == {'pk': f'CONNECTIONS#{WS}', 'sk': 'CONNECTION#harbor',
                                             'connection_id': 'harbor', 'repository': f'{WS}/harbor'}
        assert rows['LOG#2026-12-01T09:00:00Z#a1b2c3d4']['reason'] == 'pasted <redacted> by mistake'

    def test_carries_its_connections_audit_rows_old_and_new(self, world):
        """(8.00.00, stream A2) The audit rows written before the release, in the connections' partition, and those
        written since, in the audit partition of their own: both, once each."""
        files, _payloads = base._export(world)

        audit = sorted((row['pk'], row['action']) for row in _jsonl(files, 'engineering_agents')
                       if str(row['sk']).startswith('LOG#'))
        assert audit == sorted([(f'CONNECTIONS#{WS}', 'created'), (connections_audit_pk(WS), 'removed')])

    def test_a_hand_over_inside_them_exports_each_once(self, world):
        with patch.object(engineering_agents, 'PAGE_LIMIT', 1):
            files, payloads = base._export(world, checks=3)

        assert any(payload['run']['phase'] == 'engineering_agents' for payload in payloads)
        assert sorted(row['sk'] for row in _jsonl(files, 'engineering_agents')) == sorted(
            row['sk'] for row in _rows_of(WS))

    def test_the_manifest_counts_what_the_scan_changed(self, world):
        files, _payloads = base._export(world)

        scan = json.loads(files['manifest.json'])['engineering']['secret_scan']
        assert (scan['secrets_redacted'], scan['secret_named_fields_refused']) == (1, 1)


@pytest.mark.parametrize('todo', [[f'CONNECTIONS#{OTHER}'], ['CONNECTIONS#default#CI#harbor'],
                                  [f'CONNECTIONS#{WS}#SETUP'], [f'CONNECTIONS#{WS}#CI#Bad_Id']])
def test_a_cursor_naming_a_partition_not_its_own_is_refused_before_any_call(todo: list[str]) -> None:
    table = MagicMock()
    with pytest.raises(OutOfScopeError):
        engineering_agents.agents_rows_page(table, WorkspaceScope(WS), {'todo': todo, 'start': None})
    assert table.query.call_count == 0


@pytest.mark.usefixtures('engineering')
class TestTheSecretScan:
    def test_a_transcript_is_written_redacted_and_another_object_as_it_is(self, world, engineering):
        transcript = f'ws/{WS}/runs/{RUN}/fixer-0/commits/abc/_transcripts/attempt-1/0001.jsonl'
        engineering['bucket'].seed(transcript, json.dumps({'text': f'Authorization: token {TOKEN}'}).encode())
        engineering['bucket'].seed(f'ws/{WS}/runs/{RUN}/patch.diff', f'+key = {TOKEN}\n'.encode())

        files, _payloads = base._export(world)

        written = files[f'engineering_objects/{transcript.removeprefix(f"ws/{WS}/")}'].decode()
        assert (TOKEN in written, '<redacted>' in written) == (False, True)
        assert files[f'engineering_objects/runs/{RUN}/patch.diff'] == f'+key = {TOKEN}\n'.encode()

    def test_a_transcript_that_cannot_be_scanned_is_listed_and_left_out(self, world, engineering):
        transcript = f'ws/{WS}/runs/{RUN}/fixer-0/commits/abc/_transcripts/attempt-1/0002.jsonl'
        engineering['bucket'].seed(transcript, b'\xff\xfe not utf-8')

        files, _payloads = base._export(world)

        skipped = json.loads(files['manifest.json'])['engineering']['objects']['not_included']
        assert [(one['key'], one['reason']) for one in skipped] == [(transcript.removeprefix(f'ws/{WS}/'), 'not_scanned')]
        assert not [name for name in files if name.endswith('0002.jsonl')]

    def test_an_engineering_rows_text_is_redacted(self, world, engineering):
        engineering['table'].put_item(Item={'pk': f'WS#{WS}#RUN#{RUN}', 'sk': 'NOTE', 'text': f'export TOKEN={TOKEN}'})

        files, _payloads = base._export(world)

        [note] = [row for row in _jsonl(files, 'engineering') if row['sk'] == 'NOTE']
        assert TOKEN not in json.dumps(note)
