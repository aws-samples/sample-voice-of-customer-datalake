"""shared/raw_file_links.py (follow-up d): which files join an item's ``also_in_files``, the cap, and the keys an erasure
lists. Pure: the writes themselves are the processor's, csv_updates' and the erasure's moto tests'."""
from shared import raw_file_links as links
from shared.source_updates import MAX_SET_MEMBERS, ItemUpdate

BUCKET = 'raw-bucket'
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER_WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
DAY = '2026/01/01'
FIRST = f's3://{BUCKET}/raw/csv_upload/{DAY}/up-1.csv'
SECOND = f's3://{BUCKET}/raw/csv_upload/{DAY}/up-2.csv'


def _item(**extra):
    return {'pk': 'SOURCE#tickets', 'sk': 'FEEDBACK#c1', 'source_id': 'c1', 's3_raw_uri': FIRST, **extra}


def _ws_item(**extra):
    return {'pk': f'WS#{WS}#SOURCE#tickets', 'sk': 'FEEDBACK#c1', 'source_id': 'c1',
            's3_raw_uri': f's3://{BUCKET}/ws/{WS}/raw/csv_upload/{DAY}/up-1.csv', **extra}


def _added(update: ItemUpdate) -> list[set[str]]:
    return [value for value in update.kwargs()['ExpressionAttributeValues'].values() if isinstance(value, set)]


def test_an_upload_file_of_the_items_own_scope_is_linkable() -> None:
    assert links.linkable(_item(), SECOND, BUCKET) is True
    assert links.linkable(_ws_item(), f's3://{BUCKET}/ws/{WS}/raw/json_upload/{DAY}/up-2.json', BUCKET) is True


def test_another_scopes_file_or_bucket_a_per_item_archive_or_a_dot_dot_key_is_not() -> None:
    assert [links.linkable(_ws_item(), f's3://{BUCKET}/ws/{OTHER_WS}/raw/csv_upload/{DAY}/up-2.csv', BUCKET),
            links.linkable(_ws_item(), SECOND, BUCKET),
            links.linkable(_item(), f's3://elsewhere/raw/csv_upload/{DAY}/up-2.csv', BUCKET),
            links.linkable(_item(), f's3://{BUCKET}/raw/tickets/{DAY}/c9.json', BUCKET),
            links.linkable(_item(), f's3://{BUCKET}/raw/csv_upload/../tickets/x.csv', BUCKET),
            links.linkable(_item(), None, BUCKET)] == [False] * 6


def test_the_link_is_one_conditional_add_under_the_cap() -> None:
    kwargs = links.link_kwargs(SECOND)
    assert kwargs['UpdateExpression'] == 'ADD #files :uris'
    assert kwargs['ExpressionAttributeValues'] == {':uris': {SECOND}, ':uri': SECOND, ':cap': MAX_SET_MEMBERS}
    assert all(part in kwargs['ConditionExpression']
               for part in ('attribute_exists(pk)', 's3_raw_uri <> :uri', 'NOT contains(#files, :uri)',
                            'size(#files) < :cap'))


def test_a_correction_keeps_the_earlier_file() -> None:
    update = ItemUpdate(_item())
    links.keep_earlier_file(update, _item(), SECOND, BUCKET)
    assert _added(update) == [{FIRST}]


def test_a_correction_in_the_same_file_or_of_a_per_item_archive_keeps_nothing() -> None:
    same, archive = ItemUpdate(_item()), ItemUpdate(_item())
    links.keep_earlier_file(same, _item(), FIRST, BUCKET)
    own = _item(s3_raw_uri=f's3://{BUCKET}/raw/tickets/{DAY}/c1.json')
    links.keep_earlier_file(archive, own, SECOND, BUCKET)
    assert (_added(same), _added(archive)) == ([], [])


def test_a_full_or_already_holding_set_never_blocks_the_correction() -> None:
    full = {f's3://{BUCKET}/raw/csv_upload/{DAY}/old-{n}.csv' for n in range(MAX_SET_MEMBERS)}
    at_cap, holding = ItemUpdate(_item()), ItemUpdate(_item())
    links.keep_earlier_file(at_cap, _item(also_in_files=full), SECOND, BUCKET)
    links.keep_earlier_file(holding, _item(also_in_files={FIRST}), SECOND, BUCKET)
    assert (_added(at_cap), _added(holding)) == ([], [])


def test_an_erasure_lists_each_linked_key_once_and_sorted() -> None:
    item = _item(also_in_files={SECOND, f's3://elsewhere/raw/csv_upload/{DAY}/up-3.csv', FIRST})
    assert links.linked_keys(item, BUCKET) == [f'raw/csv_upload/{DAY}/up-1.csv', f'raw/csv_upload/{DAY}/up-2.csv']
    assert links.linked_keys(_item(), BUCKET) == []
