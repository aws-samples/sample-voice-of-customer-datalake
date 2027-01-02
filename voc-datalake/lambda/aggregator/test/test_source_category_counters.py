"""The category and sentiment pair per source (8.00.00, G226; lambda/shared/metric_keys.py
``SOURCE_CATEGORY_SENTIMENT_PREFIX``): one row per item in both directions, so an edit or a removal takes it back, and a
workspace's row is its own (its delete lists it through the aggregator's own ``counter_dimensions``)."""
from aggregator.handler import counter_dimensions
from shared.metric_keys import metric_partition
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
ITEM = {'source_platform': 'webscraper', 'category': 'billing', 'sentiment_label': 'negative'}
PAIR = 'METRIC#daily_source_category_sentiment#webscraper#billing#negative'


def _pks(item: dict) -> set[str]:
    return {pk for pk, _ in counter_dimensions(item)}


def test_an_item_counts_under_its_source_category_and_sentiment():
    assert (PAIR, 'count') in counter_dimensions(dict(ITEM))


def test_an_item_with_no_fields_counts_under_the_defaults():
    assert 'METRIC#daily_source_category_sentiment#unknown#other#neutral' in _pks({})


def test_a_source_change_moves_the_pair_and_nothing_else_of_it():
    """A MODIFY applies the symmetric difference of the two images' counters: the old source's pair goes down, the
    new one's up."""
    moved = {**ITEM, 'source_platform': 'feedback_form'}
    assert _pks(ITEM) - _pks(moved) >= {PAIR}
    assert 'METRIC#daily_source_category_sentiment#feedback_form#billing#negative' in _pks(moved) - _pks(ITEM)


def test_the_vocs_own_micro_feedback_counts_no_pair():
    assert not [pk for pk in _pks({**ITEM, 'tags': ['voc_app']}) if 'source_category_sentiment' in pk]


def test_a_workspaces_pair_is_its_own_partition():
    assert metric_partition(WorkspaceScope(WS), PAIR) == (
        f'WS#{WS}#METRIC#daily_source_category_sentiment#webscraper#billing#negative')
