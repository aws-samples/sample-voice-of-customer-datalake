"""scripts/projects/scan_projects_ttl.py: voc-projects' rows that carry a ``ttl``, counted by kind before the deploy
that turns the table's TTL on, read only, its report naming no key, id or value. Against a moto voc-projects."""
from __future__ import annotations

from argparse import Namespace
from collections.abc import Iterator
from decimal import Decimal
from typing import Any

import pytest
from moto import mock_aws

from shared.test.moto_tables import create_projects_table_with_type_index
from shared.test.repo_paths import load_module_from_path, repo_root

scan = load_module_from_path('scan_projects_ttl', repo_root() / 'scripts' / 'projects' / 'scan_projects_ttl.py')

NOW = 1_800_000_000
PAST, AHEAD = NOW - 1, NOW + 86_400
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
SHARE = 'shr_' + 'a' * 32
#: One row of each kind with a ``ttl``, and rows kept on purpose that carry none.
ROWS = [
    {'pk': f'DOCSHARE#{SHARE}', 'sk': 'META', 'project_id': 'proj_1', 'ttl': PAST, 'audience': 'secret-ish'},
    {'pk': f'DOCSHARE#shr_{"b" * 32}', 'sk': 'META', 'workspace_id': WS, 'ttl': AHEAD},
    {'pk': f'DCRATE#{SHARE}#digest', 'sk': '2026-12-10', 'n': 3, 'ttl': PAST},
    {'pk': 'PROJECT#proj_vf_0123', 'sk': 'META', 'ttl': AHEAD},
    {'pk': f'WS#{WS}#DOCSHARE#{SHARE}', 'sk': 'META', 'ttl': AHEAD},
    {'pk': f'WS#{WS}#DCRATE#{SHARE}#digest', 'sk': '2026-12-10', 'ttl': 'soon'},
    {'pk': 'PROJECT#proj_9', 'sk': 'PRD#doc_1', 'ttl': True},
    {'pk': f'DCRATE#shr_{"c" * 32}#digest', 'sk': '2026-12-11', 'ttl': NOW},  # its ttl exactly now: passed
    {'pk': 'DOCSHARE_IDS', 'sk': SHARE, 'project_id': 'proj_1'},
    {'pk': 'PROJECT#proj_1', 'sk': 'META', 'name': 'Atlas'},
]


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        projects = create_projects_table_with_type_index('voc-projects')
        for row in ROWS:
            projects.put_item(Item=row)
        yield projects


def _counts(table: Any) -> dict[str, dict[str, int]]:
    rows, _capped = scan.read_rows(table, 100)
    return scan.tally(rows, NOW)


def test_each_kind_with_a_ttl_is_counted_and_rows_kept_on_purpose_are_not_read(table):
    assert _counts(table) == {
        'other:PROJECT#|PRD#': {'rows': 1, 'passed': 0, 'never_swept': 1},
        'review_link': {'rows': 1, 'passed': 1, 'never_swept': 0},
        'review_link_route': {'rows': 1, 'passed': 0, 'never_swept': 0},
        'reviewer_rate': {'rows': 2, 'passed': 2, 'never_swept': 0},
        'verification_fixture': {'rows': 1, 'passed': 0, 'never_swept': 0},
        'workspace_review_link': {'rows': 1, 'passed': 0, 'never_swept': 0},
        'workspace_reviewer_rate': {'rows': 1, 'passed': 0, 'never_swept': 1},
    }


def test_the_scan_reads_only_the_keys_the_workspace_and_the_ttl_and_writes_nothing(table):
    """Its projection holds no content (a link's audience, a project's name), and the table is unchanged."""
    requests: list[dict[str, Any]] = []

    class Spy:
        def scan(self, **request: Any) -> Any:
            requests.append(request)
            return table.scan(**request)

    read, _capped = scan.read_rows(Spy(), 100)
    assert requests[0]['ProjectionExpression'] == 'pk, sk, workspace_id, #ttl'
    assert all(set(item) <= {'pk', 'sk', 'workspace_id', 'ttl'} for item in read)
    assert len(table.scan()['Items']) == len(ROWS)


def test_the_report_names_no_key_id_or_value(table):
    out = scan.scan(table, Namespace(max_pages=100), now=NOW)
    for secret in (SHARE, WS, 'proj_1', 'proj_vf_0123', str(PAST), str(AHEAD), 'secret-ish', 'digest'):
        assert secret not in out
    assert out.splitlines()[-1] == 'total: 8 rows with a ttl'


def test_a_scan_stopped_by_its_page_cap_says_its_count_is_partial_and_each_page_starts_where_the_last_ended():
    starts: list[Any] = []

    class Paged:
        def scan(self, **request: Any) -> Any:
            starts.append(request.get('ExclusiveStartKey'))
            n = len(starts)
            return {'Items': [{'pk': 'DCRATE#x', 'sk': str(n), 'ttl': Decimal(PAST)}], 'LastEvaluatedKey': {'n': n}}

    out = scan.scan(Paged(), Namespace(max_pages=3), now=NOW)

    assert starts == [None, {'n': 1}, {'n': 2}]
    assert out.splitlines() == ['reviewer_rate: 3 rows, 3 passed, 0 never swept',
                                'total: 3 rows with a ttl (partial: --max-pages reached)']


def test_a_ttl_the_sweep_never_takes_is_counted_never_swept():
    """Zero or below, a fraction, or more than five years past: DynamoDB's TTL never deletes it."""
    old = NOW - scan.SWEEP_WINDOW_SECONDS - 1
    assert scan.tally([{'pk': 'DCRATE#x', 'sk': 'd', 'ttl': 0}, {'pk': 'DCRATE#y', 'sk': 'd', 'ttl': old},
                       {'pk': 'DCRATE#w', 'sk': 'd', 'ttl': Decimal('1.5')},
                       {'pk': 'DCRATE#z', 'sk': 'd', 'ttl': old + 2}], NOW) == {
        'reviewer_rate': {'rows': 4, 'passed': 1, 'never_swept': 3}}


def test_a_whole_number_ttl_is_judged_as_a_decimal_one():
    assert scan.tally([{'pk': 'DCRATE#x', 'sk': 'd', 'ttl': NOW}, {'pk': 'DCRATE#y', 'sk': 'd', 'ttl': NOW + 1}],
                      NOW) == {'reviewer_rate': {'rows': 2, 'passed': 1, 'never_swept': 0}}


def test_the_command_line_reads_the_table_and_prints_the_report(table, capsys):
    assert scan.main(['--projects-table', 'voc-projects'], table=table) == 0
    assert capsys.readouterr().out.splitlines()[-1] == 'total: 8 rows with a ttl'


def test_a_page_cap_under_one_is_refused():
    with pytest.raises(SystemExit):
        scan.main(['--max-pages', '0'], table=object())


@pytest.mark.parametrize(('item', 'kind'), [
    ({'pk': 'DOCSHARE#x', 'sk': 'OTHER'}, 'other:DOCSHARE#|OTHER'),
    ({'pk': f'WS#{WS}#PROJECT#p', 'sk': 'META'}, 'other:WS#PROJECT#|META'),
    ({}, 'other:?|?'),
    ({'pk': 'someone@example.com', 'sk': 'proj_1'}, 'other:?|?'),
    ({'pk': 'DOCSHARE_IDS', 'sk': SHARE}, 'other:DOCSHARE_IDS|?'),
], ids=['a-link-partition-row-not-its-meta', 'a-workspace-row-of-another-kind', 'no-keys', 'a-bare-key-never-shown',
        'an-id-sort-key-never-shown'])
def test_a_row_of_another_kind_is_counted_by_its_keys_shape_alone(item, kind):
    assert scan.kind_of(item) == kind


@pytest.mark.parametrize(('item', 'kind'), [
    ({'pk': 'DCOMMENTS#p1#ser_x', 'sk': 'SHARE', 'ttl': NOW}, 'review_link_pointer'),
    ({'pk': f'WS#{WS}#DCOMMENTS#p1#ser_x', 'sk': 'SHARE', 'ttl': NOW}, 'workspace_review_link_pointer'),
    ({'pk': 'DCOMMENTS#p1#ser_x', 'sk': 'C#dc_1'}, 'other:DCOMMENTS#|C#'),
], ids=['a-series-pointer', 'a-workspaces-series-pointer', 'a-thread-is-no-pointer'])
def test_a_series_pointer_expiring_with_its_link_is_its_own_kind(item, kind):
    """(8.00.00, G78) The series' ``SHARE`` pointer holds an active link's id and expires with the link."""
    assert scan.kind_of(item) == kind
