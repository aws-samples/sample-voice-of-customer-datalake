"""An erasure job's report, computed by the API (shared/erasure_outcome.py, 8.00.00, tenet 4): the same rules as the
web app's (erasureOutcome.ts ``jobReport``), both held to one fixture (fixtures/erasure_reports.json, which
erasureOutcome.lockstep.test.ts reads too), and the proof only the API has: the deployment's owed lineage row."""
import json
from pathlib import Path

import pytest

from shared.erasure_outcome import job_report, owed_lineage_view, owed_row_runs

FIXTURE = json.loads((Path(__file__).parent / 'fixtures' / 'erasure_reports.json').read_text(encoding='utf-8'))
CASES = [(case['name'], case['jobs'], job_id, expected)
         for case in FIXTURE['cases'] for job_id, expected in case['reports'].items()]


@pytest.mark.parametrize(('name', 'jobs', 'job_id', 'expected'), CASES, ids=[f'{c[0]}: {c[2]}' for c in CASES])
def test_each_report_is_the_fixtures(name, jobs, job_id, expected):
    job = next(one for one in jobs if one['job_id'] == job_id)
    assert job_report(job, jobs) == expected, name


OWED = {'job_id': 'er_000000000031', 'status': 'completed', 'field': 'author', 'value_hash': 'h',
        'created_at': '2026-12-01T10:00:00Z', 'finished_at': '2026-12-01T10:05:00Z', 'lineage_owed': True,
        'lineage_owed_reason': 'not_backfilled', 'review_registries': 'not_backfilled'}


class TestTheOwedRowProvesOwedMarksMade:
    """A daily retention window's replay is no erasure job: only the row tells it emptied the owed lineage."""

    def test_a_deployment_job_the_row_no_longer_lists_is_resolved(self):
        assert job_report(OWED, [OWED], owed_row_runs(None))['resolved'] == ['lineage']
        cleared = {'sources': [], 'runs': [], 'runs_more': False}
        assert job_report(OWED, [OWED], owed_row_runs(cleared))['outcome'] == 'completed'

    def test_one_the_row_still_lists_still_owes(self):
        row = {'sources': ['web'], 'runs': [OWED['job_id']], 'runs_more': False}
        assert job_report(OWED, [OWED], owed_row_runs(row))['outcome'] == 'operator'

    def test_a_row_that_dropped_older_runs_proves_nothing(self):
        row = {'sources': ['web'], 'runs': ['er_000000000099'], 'runs_more': True}
        assert owed_row_runs(row) is None
        assert job_report(OWED, [OWED], owed_row_runs(row))['resolved'] == []

    def test_neither_a_workspace_s_job_nor_an_unrecorded_owe_is_resolved_by_it(self):
        assert job_report({**OWED, 'workspace_id': 'ws_a'}, [], frozenset())['resolved'] == []
        unrecorded = {**OWED, 'lineage_owed_reason': 'owe_failed'}
        assert job_report(unrecorded, [], frozenset())['resolved'] == []

    def test_without_the_row_the_web_app_s_rules_alone_decide(self):
        assert job_report(OWED, [OWED], None)['resolved'] == []


def test_the_owed_lineage_view_counts_what_the_row_holds():
    row = {'sources': ['a', 'b'], 'runs': ['er_1'], 'runs_more': False, 'updated_at': '2026-12-02T00:00:00Z'}
    assert owed_lineage_view(row) == {'owing': True, 'sources': 2, 'runs': 1, 'runs_more': False,
                                      'updated_at': '2026-12-02T00:00:00Z'}
    assert owed_lineage_view(None) == {'owing': False, 'sources': 0, 'runs': 0, 'runs_more': False,
                                       'updated_at': None}
