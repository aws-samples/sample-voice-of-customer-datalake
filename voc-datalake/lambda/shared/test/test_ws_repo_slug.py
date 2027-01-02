"""shared/ws_repo.py ``workspace_slug`` (8.00.00, G246): a workspace's slug, its address in the web app, read from its
``META`` with the keys and the slug alone, the projection the engineering broker's grant holds it to."""
import re
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from shared.ws_repo import SLUG_READ_ATTRIBUTES, WorkspaceScope, workspace_slug

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'


def _meta(item: dict[str, object] | None) -> MagicMock:
    table = MagicMock()
    table.get_item.return_value = {} if item is None else {'Item': item}
    return table


def test_reads_meta_strongly_consistent_and_only_its_slug():
    table = _meta({'pk': f'WS#{WS}', 'sk': 'META', 'slug': 'acme'})
    assert workspace_slug(table, WorkspaceScope(WS)) == 'acme'
    table.get_item.assert_called_once_with(
        Key={'pk': f'WS#{WS}', 'sk': 'META'}, ConsistentRead=True, ProjectionExpression='#a0, #a1, #a2',
        ExpressionAttributeNames={'#a0': 'pk', '#a1': 'sk', '#a2': 'slug'})


@pytest.mark.parametrize('item', [None, {'pk': f'WS#{WS}', 'sk': 'META'}, {'slug': ''}, {'slug': 7}],
                         ids=['no-meta', 'no-slug', 'empty', 'not-text'])
def test_no_slug_is_none(item: dict[str, object] | None):
    assert workspace_slug(_meta(item), WorkspaceScope(WS)) is None


def test_the_brokers_grant_allows_exactly_the_projected_attributes():
    """lib/utils/workspace-resolution-grants.ts WORKSPACE_SLUG_ATTRIBUTES is the read's projection."""
    source = (Path(__file__).resolve().parents[3] / 'lib/utils/workspace-resolution-grants.ts').read_text('utf-8')
    match = re.search(r"WORKSPACE_SLUG_ATTRIBUTES = \[([^\]]*)\]", source)
    assert match is not None
    assert tuple(re.findall(r"'([a-z_]+)'", match.group(1))) == SLUG_READ_ATTRIBUTES
