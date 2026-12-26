"""The brief worker and the citation index (8.00.00, W7b; shared/briefing_citations.py): every row it writes is indexed
by the reviews it cites (the deployment's and a workspace's), keeps each card's code title beside the model's words
(never shown to the reader), and is written again from what is left after an erasure cleared it; an org layer from
before 8.00.00 that it reuses is indexed then."""
from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest

from briefing import build
from briefing.test.conftest import NOW
from briefing.test.test_workspace_brief import A, _request, org_cards, tables  # noqa: F401  (fixtures)
from shared import briefing_citations as citations
from shared import briefing_store as store
from shared.brief_cards import BriefCard, card_id
from shared.ws_repo import WorkspaceScope

DAY = NOW.strftime('%Y-%m-%d')


@pytest.fixture
def cited(monkeypatch) -> list[BriefCard]:
    """The org providers' one card, an urgent alert citing f1 and f2 (the reader's to-dos: none)."""
    cards = [BriefCard(id=card_id('alert_urgent', DAY), kind='alert_urgent', layer='org', severity='alert',
                       title='4 urgent reviews this week', feedback_ids=('f1', 'f2'))]
    monkeypatch.setattr(build, 'run_providers', lambda providers, _ctx: list(cards) if providers is build.PROVIDERS
                        else [])
    return cards


def _briefs(built: Any, feedback_id: str, workspace: WorkspaceScope | None) -> list[str]:
    return sorted(str(row['brief_sk']) for row in citations.citations(built.aggregates, feedback_id,
                                                                       workspace=workspace))


def _latest(built: Any) -> dict[str, Any]:
    """The reader's newest brief row (the build wrote one)."""
    row = store.latest_brief(built.aggregates, 'sub-ana', workspace=None)
    assert row is not None
    return row


def _org_key(built: Any) -> dict[str, str]:
    """The deployment's one org layer the build wrote."""
    [row] = [row for row in built.aggregates.scan()['Items'] if str(row['pk']).startswith(store.ORG_PK_PREFIX)]
    return {'pk': row['pk'], 'sk': row['sk']}


@pytest.mark.usefixtures('org_cards', 'cited')
class TestWhatABuildIndexes:
    @pytest.mark.parametrize('workspace', [None, A], ids=['deployment', 'workspace'])
    def test_each_cited_review_names_the_reader_row_and_the_org_layer(self, tables, workspace):  # noqa: F811
        assert build.build_for_user(tables, _request(workspace), NOW)['outcome'] == 'built'
        reader = store.brief_key('sub-ana', DAY, workspace=workspace)
        assert _briefs(tables, 'f1', workspace) == _briefs(tables, 'f2', workspace)
        assert reader['sk'] in _briefs(tables, 'f1', workspace)
        assert len(_briefs(tables, 'f1', workspace)) == 2

    def test_the_rows_say_they_are_indexed_and_keep_the_code_title_out_of_the_api(self, tables):  # noqa: F811
        build.build_for_user(tables, _request(None), NOW)
        row = store.latest_brief(tables.aggregates, 'sub-ana', workspace=None)
        assert row is not None
        assert (row[citations.INDEXED_FIELD], row['cards'][0]['code_title']) == (True, '4 urgent reviews this week')
        assert 'code_title' not in store.brief_view(row, NOW)['cards'][0]


@pytest.mark.usefixtures('org_cards', 'cited')
class TestAfterAnErasure:
    def test_a_cleared_org_layer_is_built_again_and_a_refresh_is_not_up_to_date(self, tables):  # noqa: F811
        build.build_for_user(tables, _request(None), NOW)
        key = _org_key(tables)
        tables.aggregates.update_item(Key=key, UpdateExpression='SET erased_evidence = :m',
                                      ExpressionAttributeValues={':m': {'count': 1}})
        reader = _latest(tables)
        tables.aggregates.update_item(Key={'pk': reader['pk'], 'sk': reader['sk']},
                                      UpdateExpression='SET erased_evidence = :m',
                                      ExpressionAttributeValues={':m': {'count': 1}})
        assert store.is_up_to_date(_latest(tables), str(reader['feedback_marker']), NOW + timedelta(minutes=1)) is False
        build.build_for_user(tables, _request(None), NOW + timedelta(minutes=1))
        assert 'erased_evidence' not in tables.aggregates.get_item(Key=key)['Item']
        assert 'erased_evidence' not in _latest(tables)

    def test_a_build_finishing_after_the_erasures_lookup_takes_the_review_out(self, tables):  # noqa: F811
        citations.put_erased(tables.aggregates, 'f1', {'job_id': 'er_1', 'mode': 'erase'}, NOW, workspace=None)
        build.build_for_user(tables, _request(None), NOW)
        row = store.latest_brief(tables.aggregates, 'sub-ana', workspace=None)
        assert row is not None
        assert (row['cards'][0]['feedback_ids'], _briefs(tables, 'f1', None)) == (['f2'], [])


@pytest.mark.usefixtures('org_cards', 'cited')
def test_an_org_layer_from_before_800_that_is_reused_is_indexed(tables):  # noqa: F811
    build.build_for_user(tables, _request(None), NOW)
    key = _org_key(tables)
    tables.aggregates.update_item(Key=key, UpdateExpression='REMOVE citations_indexed')
    for feedback_id in ('f1', 'f2'):
        tables.aggregates.delete_item(Key=citations.citation_key(feedback_id, key, None))
    build.build_for_user(tables, _request(None), NOW + timedelta(minutes=1))
    assert tables.aggregates.get_item(Key=key)['Item'][citations.INDEXED_FIELD] is True
    assert key['sk'] in [str(row['brief_sk']) for row in citations.citations(tables.aggregates, 'f1', workspace=None)]
