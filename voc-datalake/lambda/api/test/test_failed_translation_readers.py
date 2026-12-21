"""Every reader of ``normalized_text`` falls back to ``original_text`` or skips an absent one (7.626.00: a failed
translation stores no copy). One pin per kind on such an item: a view (the Similar panel's ranking), the search, the
export (the workspace export writes the item whole, the key absent)."""
from unittest.mock import MagicMock

from api.metrics_handler import _matches_query
from jobs.workspace_export.entities import Source
from shared.feedback_similarity import item_tokens, tokens
from shared.ws_repo import WorkspaceScope

#: A review in German whose translation failed: no normalized_text.
ITEM = {'pk': 'FEEDBACK#1', 'sk': 'x', 'original_text': 'Lieferung kam zu spät', 'original_language': 'de',
        'title': 'Paket', 'problem_summary': 'late parcel', 'gsi1pk': 'x', 'gsi1sk': 'x'}


def test_a_view_ranks_it_on_its_original_text():
    assert item_tokens(ITEM) == tokens('Paket', 'late parcel', 'Lieferung kam zu spät')


def test_the_search_finds_it_by_its_original_text():
    assert (_matches_query(ITEM, 'spät'), _matches_query(ITEM, 'nichts')) == (True, False)


def test_the_export_writes_it_whole_without_the_key():
    feedback = MagicMock()
    feedback.query.return_value = {'Items': [ITEM]}
    scope = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
    source = Source(scope, feedback, MagicMock(), None, MagicMock(), MagicMock())
    [row] = source.page('feedback', {'day': '2026-12-21', 'last': '2026-12-21'}).rows
    assert (row.item, 'normalized_text' in row.item) == (ITEM, False)
