"""voc-retention's lineage passes take an erased review's representative quote out of a persona (8.00.00, Q7;
jobs/retention/lineage_personas.py; TENETS.md D1, D5), on moto: a quote whose ``source_feedback_id`` is erased is that
person's words and goes, counted in the mark's ``quotes_removed``; a kept review's quote and a quote naming no review
stay; a persona job's result loses it too."""
from __future__ import annotations

from typing import Any, Final

import pytest

from jobs.retention import lineage, runs
from jobs.retention.test.test_lineage_fields import (
    JOB_KEY,
    JOBS_TABLE,
    PROJECT,
    A,
    _deployment_step,
    _register,
    _to_the_end,
    _tombstone,
    _workspace_step,
)
from jobs.retention.test.test_lineage_revisions import _sent_updates
from jobs.retention.test.test_project_erasure import _run
from jobs.retention.test.test_workspace_erasure import WS
from shared.project_keys import project_pk
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope

ERASED: Final = {'text': 'It crashes every time I pay', 'source_feedback_id': 'f1', 'context': 'checkout'}
KEPT: Final = {'text': 'Support answered within minutes', 'source_feedback_id': 'f2', 'context': None}
HAND_MADE: Final = {'text': 'A quote the researcher typed', 'source_feedback_id': None}


@pytest.fixture
def jobs(aws) -> Any:
    del aws
    return create_pk_sk_table(JOBS_TABLE)


def _persona(aws, scope: WorkspaceScope | None, **fields: Any) -> dict[str, str]:
    _register(aws, scope)
    key = {'pk': project_pk(PROJECT, workspace=scope), 'sk': 'PERSONA#p1'}
    aws['projects'].put_item(Item={**key, 'persona_id': 'p1', 'name': 'Ana',
                                   'quotes': [ERASED, KEPT, HAND_MADE], **fields})
    return key


def _erase_from_deployment(aws, jobs_table: Any = None) -> dict[str, Any]:
    _tombstone(aws, 'web', 'f1')
    return _to_the_end(aws, _deployment_step, {**_run(), 'erased_sources': ['web']}, jobs_table)


class TestAPersonasQuotes:
    def test_the_erased_reviews_quote_goes_and_the_others_stay(self, aws):
        key = _persona(aws, None, input_feedback_ids=['f1', 'f2'])
        sent = _sent_updates(aws)

        run = _erase_from_deployment(aws)

        row = aws['projects'].get_item(Key=key)['Item']
        assert row['quotes'] == [KEPT, HAND_MADE]
        assert row['input_feedback_ids'] == ['f2']
        # The id is counted once (its list's), the quote in quotes_removed.
        assert (row['erased_evidence']['count'], row['erased_evidence']['quotes_removed']) == (1, 1)
        assert run['artifacts_marked'] == 1
        assert sent == [(key['pk'], {'pk', 'sk', 'input_feedback_ids', 'quotes', 'erased_evidence'})]
        assert {'quotes', 'erased_evidence'} <= set(lineage.LINEAGE_UPDATE_ATTRIBUTES)

    def test_a_quote_naming_a_review_no_list_names_is_found_and_counted_once(self, aws):
        key = _persona(aws, None)

        _erase_from_deployment(aws)

        row = aws['projects'].get_item(Key=key)['Item']
        assert row['quotes'] == [KEPT, HAND_MADE]
        assert (row['erased_evidence']['count'], row['erased_evidence']['quotes_removed']) == (1, 1)

    def test_a_persona_quoting_only_kept_reviews_is_left_alone(self, aws):
        key = _persona(aws, None, input_feedback_ids=['f2'], quotes=[KEPT, HAND_MADE])

        _erase_from_deployment(aws)

        row = aws['projects'].get_item(Key=key)['Item']
        assert (row['quotes'], 'erased_evidence' in row) == ([KEPT, HAND_MADE], False)

    def test_a_later_run_adds_to_the_quotes_removed(self, aws):
        key = _persona(aws, None, erased_evidence={'count': 2, 'quotes_removed': 3, 'job_id': 'er_old'})

        _erase_from_deployment(aws)

        assert aws['projects'].get_item(Key=key)['Item']['erased_evidence']['quotes_removed'] == 4


class TestAWorkspacesPersona:
    def test_its_quotes_go_by_its_own_tombstones_and_the_deployments_persona_keeps_its_own(self, aws):
        key = _persona(aws, A)
        deployment = _persona(aws, None)
        _tombstone(aws, 'web', 'f1', A)
        run = {**_run(), 'erased_sources': ['web'], runs.LINEAGE_WORKSPACES: [WS]}

        _to_the_end(aws, _workspace_step, run, None)

        assert aws['projects'].get_item(Key=key)['Item']['quotes'] == [KEPT, HAND_MADE]
        assert aws['projects'].get_item(Key=deployment)['Item']['quotes'] == [ERASED, KEPT, HAND_MADE]


class TestAPersonaJobsResult:
    def test_the_results_persona_loses_the_erased_reviews_quote(self, aws, jobs):
        _register(aws, None)
        jobs.put_item(Item={**JOB_KEY, 'status': 'completed', 'result': {'personas': [
            {'persona_id': 'p1', 'name': 'Ana', 'quotes': [ERASED, KEPT]}]}})

        run = _erase_from_deployment(aws, jobs)

        persona = jobs.get_item(Key=JOB_KEY)['Item']['result']['personas'][0]
        assert (persona['name'], persona['quotes']) == ('Ana', [KEPT])
        assert run['job_results_filtered'] == 1
