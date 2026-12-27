"""A workspace's Radar review, in the processor (docs/multi-workspace.md, Radar's brand claims, R1).

A workspace's message stamped with a Radar brand key (``radar_brand_key``: its scraper, connector, page or upload named
a brand) is stored in that workspace's own Radar when the key is one of its own effective brands (its brand list and
its own source profiles): the review, its dedupe marker and its daily counters under ``WS#{ws}#RADAR…``, each
partition first named in the workspace's owner list (``WS#{ws}#RADAR_OWNED``) so its hard delete finds it, and the
workspace's own Radar version bumped once per batch. Another workspace's brand key, the deployment's, or one that
exists nowhere are all the same unknown key (``UnknownRadarBrandError``: SQS retries, then the DLQ), nothing written
anywhere. An unstamped workspace message stays the workspace's own feedback (a profile's brand claims it in R3). The
deployment's Radar path is unchanged (processor/test/test_radar_routing.py).
"""
from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import ExitStack
from typing import Any, Final
from unittest.mock import MagicMock, patch

import pytest
from moto import mock_aws

from processor import handler
from shared.data_version import BatchBump, bump_radar_version, radar_version_key
from shared.radar_keys import radar_owned_pk, radar_settings_key
from shared.radar_routing import BrandLabels, RadarBrandListUnavailableError, UnknownRadarBrandError
from shared.radar_store import recent_items
from shared.source_profiles import SourceSettings
from shared.test.radar_fixtures import radar_pk_sk_table
from shared.ws_repo import WorkspaceScope

WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER_WS: Final = 'ws_7ZZZZZZZZZZZZZZZZZZZZZZZZZ'
A, B = WorkspaceScope(WS), WorkspaceScope(OTHER_WS)
#: Each scope's brand list: one brand each, its key its own.
BRANDS: Final[dict[str | None, str]] = {WS: 'Rival Co', OTHER_WS: 'Bramble Brand', None: 'Deploy Brand'}
KEYS: Final = {WS: 'rival-co', OTHER_WS: 'bramble-brand', None: 'deploy-brand'}
INSIGHTS: Final = {
    'category': 'billing', 'subcategory': 'refund', 'sentiment_label': 'negative', 'sentiment_score': -0.5,
    'urgency': 'low', 'problem_summary': 'Refund slow', 'direct_customer_quote': 'Refund took weeks',
}
PROFILES: Final = ({'id': 'webscraper', 'label': 'Reviews', 'pii': 'allow'},)


def _message(key: str | None, ws: str | None = WS, record_id: str = 'rev-1') -> dict:
    body: dict[str, Any] = {'id': record_id, 'source_platform': 'webscraper', 'source_channel': 'reviews',
                            'text': 'Refund took weeks', 'created_at': '2026-01-05T00:00:00Z'}
    if ws is not None:
        body['workspace_id'] = ws
    if key is not None:
        body['radar_brand_key'] = key
    return body


def _deliver(body: dict) -> dict:
    return handler.record_handler(MagicMock(body=json.dumps(body)))


class World:
    def __init__(self, table: Any, feedback: MagicMock) -> None:
        self.table, self.feedback = table, feedback

    def rows(self) -> list[dict]:
        return sorted(self.table.scan()['Items'], key=lambda row: (row['pk'], row['sk']))

    def radar_rows(self, prefix: str) -> list[dict]:
        """The review, marker and counter rows under ``prefix`` (settings and owner list aside)."""
        return [row for row in self.rows() if row['pk'].startswith(prefix)
                and ('RADAR#' in row['pk'] or 'RADARID#' in row['pk'])
                and not row['pk'].endswith(('SETTINGS#radar', 'RADAR_OWNED'))]


@pytest.fixture
def world() -> Iterator[World]:
    with mock_aws():
        table = radar_pk_sk_table('radar')
        for ws, label in BRANDS.items():
            scope = None if ws is None else WorkspaceScope(ws)
            table.put_item(Item={**radar_settings_key('brands', workspace=scope),
                                 'brands': [{'label': label, 'domains': []}]})
        for ws in (WS, OTHER_WS):
            handler._settings_cache[('dimensions', ws)] = (float('inf'), [])
            handler._settings_cache[('sources', ws)] = (float('inf'), SourceSettings(list(PROFILES), None))
        handler._settings_cache['sources'] = (float('inf'), SourceSettings(list(PROFILES), None))
        llm = {'insights': INSIGHTS, 'metadata': {}}
        # The workspace's Radar takes its reviews: the default since R2 (off: test_the_switch_off_refuses...).
        replaced: dict[str, Any] = {
            'radar_brand_labels': BrandLabels(), 'radar_changed': BatchBump(bump_radar_version),
            'radar_table': table, 'persistence_layer': None,
            'detect_language': MagicMock(return_value='en'),
            'translate_text': MagicMock(side_effect=lambda text, *_: text),
            'get_comprehend_sentiment': MagicMock(return_value={'label': 'neutral', 'score': 0.0}),
            'invoke_bedrock_llm': MagicMock(return_value=llm),
            'get_categories_config': MagicMock(return_value=[{'name': 'billing'}]),
        }
        with ExitStack() as stack:
            for name, value in replaced.items():
                stack.enter_context(patch.object(handler, name, value))
            feedback = stack.enter_context(patch.object(handler, 'feedback_table'))
            yield World(table, feedback)


# ── A workspace's own brand: its own Radar ───────────────────────────────────────────────────────────────────────

def test_a_workspace_review_of_its_own_brand_is_stored_in_its_own_radar(world):
    result = _deliver(_message(KEYS[WS]))
    assert (result['status'], result['radar']) == ('success', True)
    items = [row for row in world.radar_rows(f'WS#{WS}#') if '#ITEMS#' in row['pk']]
    assert [(row['pk'], row['radar_brand'], row['radar_brand_label']) for row in items] == [
        (f'WS#{WS}#RADAR#rival-co#ITEMS#2026-01', 'rival-co', 'Rival Co')]
    assert world.table.get_item(Key={'pk': f'WS#{WS}#RADARID#rival-co', 'sk': result['feedback_id']}).get('Item')
    assert world.table.get_item(Key={'pk': f'WS#{WS}#RADAR#rival-co#daily_total', 'sk': '2026-01-05'}).get('Item')
    assert [row for row in world.rows() if row['pk'].startswith(('RADAR#', 'RADARID#'))] == []
    assert world.radar_rows(f'WS#{OTHER_WS}#') == []
    assert world.feedback.method_calls == []


def test_a_workspace_review_is_enriched_under_the_workspaces_own_source_profile(world):
    """The workspace's profile redacts, the deployment's allows: the stored review takes the workspace's PII policy
    (its categories, dimensions and tags likewise), never the deployment's."""
    handler._settings_cache[('sources', WS)] = (float('inf'), SourceSettings(
        [{'id': 'webscraper', 'label': 'Reviews', 'pii': 'redact'}], None))
    _deliver(_message(KEYS[WS]))
    [item] = [row for row in world.radar_rows(f'WS#{WS}#') if '#ITEMS#' in row['pk']]
    assert item['pii_policy'] == 'redact'


def test_every_partition_a_workspace_review_writes_is_named_in_its_owner_list_first(world):
    """Its hard delete reads the owner list (jobs/workspace_delete/sweeps.py): every review, marker and counter
    partition the review wrote is named there."""
    _deliver(_message(KEYS[WS]))
    written = {row['pk'] for row in world.radar_rows(f'WS#{WS}#')}
    owned = {row['sk'] for row in world.rows() if row['pk'] == radar_owned_pk(A)}
    assert written
    assert written <= owned


def test_the_owner_list_names_the_partitions_before_the_review_is_written(world):
    """A transaction that fails for good leaves the partitions named and no review row: never an unnamed row."""
    from botocore.exceptions import ClientError

    from shared.ws_repo import WorkspaceTable
    refused = ClientError({'Error': {'Code': 'ValidationException', 'Message': 'no'}}, 'TransactWriteItems')
    with patch.object(WorkspaceTable, 'transact_write_items', side_effect=refused), pytest.raises(ClientError):
        _deliver(_message(KEYS[WS]))
    owned = [row for row in world.rows() if row['pk'] == radar_owned_pk(A)]
    # the month, the marker, (8.00.00, G227) the content marker, the daily total and three daily counters
    assert len(owned) == 7
    assert world.radar_rows(f'WS#{WS}#') == []


def test_a_deployment_profiles_brand_is_not_a_workspaces_own(world):
    """The deployment's source profile names a brand (``radar_brand``): a workspace's stamp of its key is unknown, as
    the workspace's effective brands are its own list and its own profiles only."""
    deployment = SourceSettings([{'id': 'webscraper', 'pii': 'allow', 'radar_brand': 'Deploy Profile Brand'}], None)
    handler._settings_cache['sources'] = (float('inf'), deployment)
    before = world.rows()
    with pytest.raises(UnknownRadarBrandError):
        _deliver(_message('deploy-profile-brand'))
    assert world.rows() == before


def test_the_workspaces_unreadable_source_profiles_store_nothing(world):
    from shared.source_profiles import SourceProfilesUnavailable
    before = world.rows()
    with patch.object(handler, '_failed_settings', {('sources', WS)}), pytest.raises(SourceProfilesUnavailable):
        _deliver(_message(KEYS[WS]))
    assert world.rows() == before
    assert world.feedback.method_calls == []


def test_the_switch_is_on_since_retention_reaches_a_workspaces_radar_reviews():
    """R2: voc-retention reaches a workspace's Radar reviews (jobs/retention/test/test_radar_workspace_erasure.py), so
    the processor takes them."""
    assert handler.WORKSPACE_RADAR_REVIEWS is True


def test_the_switch_off_refuses_a_stamped_workspace_message_and_stores_nothing(world, monkeypatch):
    """``WORKSPACE_RADAR_REVIEWS`` off (an operator's hotfix; it was off until R2): even a workspace's own brand is
    refused, before any read."""
    monkeypatch.setattr(handler, 'WORKSPACE_RADAR_REVIEWS', False)
    before = world.rows()
    with patch.object(handler.radar_brand_labels, 'label', side_effect=AssertionError('brand read')), \
            pytest.raises(handler.WorkspaceRadarRefusedError):
        _deliver(_message(KEYS[WS]))
    assert world.rows() == before
    assert world.feedback.method_calls == []


def test_the_stored_review_is_read_back_in_its_workspace_only(world):
    from datetime import date
    _deliver(_message(KEYS[WS]))
    window = (date(2026, 1, 1), date(2026, 1, 31))
    assert [item['radar_brand'] for item in recent_items(world.table, 'rival-co', *window, 10, workspace=A)] == [
        'rival-co']
    assert recent_items(world.table, 'rival-co', *window, 10, workspace=None) == []


def test_a_redelivered_workspace_review_counts_once(world):
    first = _deliver(_message(KEYS[WS]))
    again = _deliver(_message(KEYS[WS]))
    assert (first['status'], again['status']) == ('success', 'skipped')
    [total] = [row for row in world.rows() if row['pk'] == f'WS#{WS}#RADAR#rival-co#daily_total']
    assert int(total['count']) == 1


def test_a_review_the_deployment_holds_does_not_stop_the_workspaces_own(world):
    """Dedupe is per scope: the deployment's marker of the same review id, under a brand of the same key, is not
    the workspace's."""
    message = _message(KEYS[WS])
    world.table.put_item(Item={'pk': 'RADARID#rival-co', 'sk': handler.feedback_id_of(message)})
    assert _deliver(message)['status'] == 'success'


def test_a_batch_bumps_the_workspaces_own_radar_version_only(world):
    _deliver(_message(KEYS[WS]))
    handler.radar_changed.flush(world.table)
    assert world.table.get_item(Key=radar_version_key(A)).get('Item')
    assert world.table.get_item(Key=radar_version_key(None)).get('Item') is None
    assert world.table.get_item(Key=radar_version_key(B)).get('Item') is None


# ── Another workspace's brand, the deployment's, or none: the same unknown key ──────────────────────────────────

@pytest.mark.parametrize('key', [KEYS[OTHER_WS], KEYS[None], 'nowhere-brand'])
def test_a_brand_key_the_workspace_does_not_hold_is_an_unknown_key_and_nothing_is_written(world, key):
    before = world.rows()
    with pytest.raises(UnknownRadarBrandError) as refused:
        _deliver(_message(key))
    assert str(refused.value) == f'No Radar brand has the key {key!r}'
    assert world.rows() == before
    assert world.feedback.method_calls == []


def test_an_unreadable_brand_list_of_the_workspace_stores_nothing(world):
    world.table.put_item(Item={**radar_settings_key('brands', workspace=A), 'brands': 'not a list'})
    before = world.rows()
    with pytest.raises(RadarBrandListUnavailableError):
        _deliver(_message(KEYS[WS]))
    assert world.rows() == before
    assert world.feedback.method_calls == []


@pytest.mark.usefixtures('world')
def test_the_workspaces_brand_is_resolved_against_its_own_list():
    with patch.object(handler.radar_brand_labels, 'label', wraps=handler.radar_brand_labels.label) as label:
        _deliver(_message(KEYS[WS]))
    assert [call.kwargs['workspace'] for call in label.call_args_list] == [A]


# ── The deployment, unchanged ───────────────────────────────────────────────────────────────────────────────────

def test_the_deployments_review_is_stored_in_the_deployments_radar_as_before(world):
    result = _deliver(_message(KEYS[None], ws=None))
    assert result['status'] == 'success'
    assert world.table.get_item(Key={'pk': 'RADARID#deploy-brand', 'sk': result['feedback_id']}).get('Item')
    assert [row for row in world.rows() if row['pk'].startswith('WS#') and 'RADAR' in row['pk']
            and not row['pk'].endswith('SETTINGS#radar')] == []


@pytest.mark.usefixtures('world')
def test_the_deployment_cannot_name_a_workspaces_brand():
    with pytest.raises(UnknownRadarBrandError):
        _deliver(_message(KEYS[WS], ws=None))
