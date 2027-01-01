"""An item's other date folders (8.00.00, G94; shared/raw_archive_links.py and shared/retention.py).

Only the item's own per-item archive of another day counts (its scope's raw root, its stem, outside the whole-file
folders); the record is a set capped at ``MAX_ARCHIVE_FOLDERS``, past which the item is marked ``archived_more``; and
the erasure rebuilds each folder (and a deployment item's legacy ``{stem}.json``) from the item alone.
"""
from __future__ import annotations

from typing import Any, Final

import boto3
from moto import mock_aws

from shared import retention
from shared.archive_keys import archive_key_stem
from shared.ingest_tables import table_view
from shared.raw_archive_links import (
    ALSO_ARCHIVED_AS,
    ALSO_ARCHIVED_ON,
    ARCHIVED_MORE,
    MAX_ARCHIVE_FOLDERS,
    alias_archive_entry,
    archive_folder,
    link_alias_archive,
    link_archive,
)
from shared.test.moto_tables import create_pk_sk_table

BUCKET: Final = 'test-raw'
WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
DIGEST: Final = '0123456789abcdef'
KEY: Final = {'pk': 'SOURCE#webscraper', 'sk': 'FEEDBACK#f1'}
WS_KEY: Final = {'pk': f'WS#{WS}#SOURCE#webscraper', 'sk': 'FEEDBACK#f1'}


def _uri(day: str, stem: str = 'rev-1', root: str = 'raw/') -> str:
    return f's3://{BUCKET}/{root}webscraper/{day}/{stem}/{DIGEST}.json'


class TestWhichFolderCounts:
    def test_the_items_own_archive_of_another_day(self) -> None:
        assert archive_folder(KEY, _uri('2026/12/02'), BUCKET, 'rev-1') == 'webscraper/2026/12/02'

    def test_a_workspace_items_under_its_own_root(self) -> None:
        assert archive_folder(WS_KEY, _uri('2026/12/02', root=f'ws/{WS}/raw/'), BUCKET, 'rev-1') == \
            'webscraper/2026/12/02'

    def test_another_stem_another_scope_an_upload_file_or_another_bucket_is_not(self) -> None:
        assert archive_folder(KEY, _uri('2026/12/02', stem='rev-2'), BUCKET, 'rev-1') is None
        assert archive_folder(WS_KEY, _uri('2026/12/02'), BUCKET, 'rev-1') is None
        assert archive_folder(KEY, f's3://{BUCKET}/raw/csv_upload/2026/12/02/up.csv', BUCKET, 'rev-1') is None
        assert archive_folder(KEY, _uri('2026/12/02').replace(BUCKET, 'other'), BUCKET, 'rev-1') is None
        assert archive_folder(KEY, _uri('2026/12/02'), BUCKET, None) is None


class TestTheRecord:
    def _table(self) -> Any:
        return create_pk_sk_table('test-feedback-archives', boto3.resource('dynamodb', region_name='us-east-1'))

    @mock_aws
    def test_a_folder_is_added_once_and_never_creates_an_item(self) -> None:
        table = self._table()
        view = table_view(None, table)
        assert link_archive(view, _uri('2026/12/02'), KEY, BUCKET, 'rev-1') == 'gone'
        table.put_item(Item={**KEY, 'source_id': 'rev-1'})
        assert link_archive(view, _uri('2026/12/02'), KEY, BUCKET, 'rev-1') == 'linked'
        assert link_archive(view, _uri('2026/12/02'), KEY, BUCKET, 'rev-1') == 'already'
        assert table.get_item(Key=KEY)['Item'][ALSO_ARCHIVED_ON] == {'webscraper/2026/12/02'}

    @mock_aws
    def test_past_the_cap_the_item_is_marked_once(self) -> None:
        table = self._table()
        full = {f'webscraper/2026/01/{n:03d}' for n in range(MAX_ARCHIVE_FOLDERS)}
        table.put_item(Item={**KEY, 'source_id': 'rev-1', ALSO_ARCHIVED_ON: full})
        view = table_view(None, table)
        assert link_archive(view, _uri('2026/12/02'), KEY, BUCKET, 'rev-1') == 'past_the_cap'
        assert link_archive(view, _uri('2026/12/03'), KEY, BUCKET, 'rev-1') == 'already'
        stored = table.get_item(Key=KEY)['Item']
        assert stored[ARCHIVED_MORE] is True
        assert stored[ALSO_ARCHIVED_ON] == full


class TestWhatTheErasureDeletes:
    def test_each_folder_and_the_deployments_legacy_key(self) -> None:
        item = {**KEY, 'source_id': 'rev-1', ALSO_ARCHIVED_ON: {'webscraper/2026/12/02'}}
        [other] = retention.other_archive_folders(item)
        assert other.folder == 'raw/webscraper/2026/12/02/rev-1/'
        assert other.key == 'raw/webscraper/2026/12/02/rev-1.json'

    def test_a_workspace_items_folder_has_no_legacy_key(self) -> None:
        item = {**WS_KEY, 'source_id': 'rev-1', ALSO_ARCHIVED_ON: {'webscraper/2026/12/02'}}
        [other] = retention.other_archive_folders(item)
        assert (other.folder, other.key) == (f'ws/{WS}/raw/webscraper/2026/12/02/rev-1/', '')

    def test_a_malformed_or_whole_file_place_is_never_followed(self) -> None:
        item = {**KEY, 'source_id': 'rev-1',
                ALSO_ARCHIVED_ON: {'../x/y/z', 'webscraper/2026/12', 'csv_upload/2026/12/02', 'a//b/c'}}
        assert retention.other_archive_folders(item) == []

    def test_a_marked_item_lists_its_sources_folder(self) -> None:
        item = {**KEY, 'source_id': 'rev-1', ARCHIVED_MORE: True, ALSO_ARCHIVED_ON: {'webscraper/2026/12/02'}}
        assert retention.unrecorded_archives_folder(item, BUCKET) == 'raw/webscraper/'
        assert retention.unrecorded_archives_folder({**item, ARCHIVED_MORE: False}, BUCKET) is None


class TestAnAliasCopysFolder:
    """(ingestion-plugins-05) A copy archived under its own stem, skipped because its item is stored under one of its
    ``alias_ids``: ``{place}/{stem}`` on the stored item (``also_archived_as``), the same checks and cap."""

    def test_the_copys_own_archive_under_the_items_scope_root(self) -> None:
        assert alias_archive_entry(KEY, _uri('2026/12/02', stem='alias-1'), BUCKET, 'alias-1') == \
            'webscraper/2026/12/02/alias-1'
        assert alias_archive_entry(WS_KEY, _uri('2026/12/02', stem='alias-1', root=f'ws/{WS}/raw/'), BUCKET,
                                   'alias-1') == 'webscraper/2026/12/02/alias-1'

    def test_a_hashed_stem_is_the_copys_own(self) -> None:
        long_id = 'x' * 80
        stem = archive_key_stem(long_id)
        assert alias_archive_entry(KEY, _uri('2026/12/02', stem=stem), BUCKET, long_id) == \
            f'webscraper/2026/12/02/{stem}'

    def test_another_stem_another_scope_an_upload_file_or_another_bucket_is_refused(self) -> None:
        uri = _uri('2026/12/02', stem='alias-1')
        assert alias_archive_entry(KEY, _uri('2026/12/02', stem='rev-9'), BUCKET, 'alias-1') is None
        assert alias_archive_entry(WS_KEY, uri, BUCKET, 'alias-1') is None
        assert alias_archive_entry(KEY, _uri('2026/12/02', stem='alias-1', root=f'ws/{WS}/raw/'), BUCKET,
                                   'alias-1') is None
        assert alias_archive_entry(KEY, f's3://{BUCKET}/raw/csv_upload/2026/12/02/alias-1/{DIGEST}.json', BUCKET,
                                   'alias-1') is None
        assert alias_archive_entry(KEY, f's3://{BUCKET}/raw/json_upload/2026/12/02/up.json', BUCKET, 'alias-1') is None
        assert alias_archive_entry(KEY, uri.replace(BUCKET, 'other'), BUCKET, 'alias-1') is None
        assert alias_archive_entry(KEY, f's3://{BUCKET}/raw/webscraper/2026/alias-1/{DIGEST}.json', BUCKET,
                                   'alias-1') is None
        assert alias_archive_entry(KEY, uri, BUCKET, None) is None

    @mock_aws
    def test_linked_once_never_creating_the_item_and_a_foreign_copy_refused(self) -> None:
        table: Any = create_pk_sk_table('test-feedback-alias', boto3.resource('dynamodb', region_name='us-east-1'))
        view = table_view(None, table)
        uri = _uri('2026/12/02', stem='alias-1')
        assert link_alias_archive(view, uri, KEY, BUCKET, 'alias-1') == 'gone'
        assert 'Item' not in table.get_item(Key=KEY)
        table.put_item(Item={**KEY, 'source_id': 'rev-1'})
        assert link_alias_archive(view, uri, KEY, BUCKET, 'alias-1') == 'linked'
        assert link_alias_archive(view, uri, KEY, BUCKET, 'alias-1') == 'already'
        assert link_alias_archive(view, f's3://{BUCKET}/raw/csv_upload/2026/12/02/f.csv', KEY, BUCKET,
                                  'alias-1') == 'not_linkable'
        stored = table.get_item(Key=KEY)['Item']
        assert stored[ALSO_ARCHIVED_AS] == {'webscraper/2026/12/02/alias-1'}
        assert ALSO_ARCHIVED_ON not in stored

    @mock_aws
    def test_past_the_cap_the_item_is_marked_once(self) -> None:
        table: Any = create_pk_sk_table('test-feedback-alias-cap', boto3.resource('dynamodb', region_name='us-east-1'))
        full = {f'webscraper/2026/01/{n:03d}/alias-1' for n in range(MAX_ARCHIVE_FOLDERS)}
        table.put_item(Item={**KEY, 'source_id': 'rev-1', ALSO_ARCHIVED_AS: full})
        view = table_view(None, table)
        assert link_alias_archive(view, _uri('2026/12/02', stem='alias-1'), KEY, BUCKET, 'alias-1') == 'past_the_cap'
        assert link_alias_archive(view, _uri('2026/12/03', stem='alias-1'), KEY, BUCKET, 'alias-1') == 'already'
        stored = table.get_item(Key=KEY)['Item']
        assert (stored[ARCHIVED_MORE], stored[ALSO_ARCHIVED_AS]) == (True, full)


class TestWhatTheErasureDeletesOfAnAliasCopy:
    def test_each_entry_with_its_own_stem_and_the_deployments_legacy_key(self) -> None:
        item = {**KEY, 'source_id': 'rev-1', ALSO_ARCHIVED_ON: {'webscraper/2026/12/02'},
                ALSO_ARCHIVED_AS: {'webscraper/2026/12/03/alias-1'}}
        folders = [(other.folder, other.key) for other in retention.other_archive_folders(item)]
        assert folders == [('raw/webscraper/2026/12/02/rev-1/', 'raw/webscraper/2026/12/02/rev-1.json'),
                           ('raw/webscraper/2026/12/03/alias-1/', 'raw/webscraper/2026/12/03/alias-1.json')]

    def test_a_workspace_items_entry_is_under_its_own_root_only(self) -> None:
        item = {**WS_KEY, 'source_id': 'rev-1', ALSO_ARCHIVED_AS: {'webscraper/2026/12/03/alias-1'}}
        [other] = retention.other_archive_folders(item)
        assert (other.folder, other.key) == (f'ws/{WS}/raw/webscraper/2026/12/03/alias-1/', '')

    def test_an_item_with_no_source_id_still_takes_its_alias_copies(self) -> None:
        item = {**KEY, ALSO_ARCHIVED_AS: {'webscraper/2026/12/03/alias-1'}}
        assert [other.folder for other in retention.other_archive_folders(item)] == \
            ['raw/webscraper/2026/12/03/alias-1/']

    def test_a_malformed_foreign_or_whole_file_entry_is_never_followed(self) -> None:
        item = {**KEY, 'source_id': 'rev-1', ALSO_ARCHIVED_AS: {
            'webscraper/2026/12/03/..', 'webscraper/2026/12/03', '../x/y/z/alias-1', 'webscraper/2026/12//alias-1',
            'csv_upload/2026/12/03/alias-1', 'json_upload/2026/12/03/alias-1', 'feedback_form/import/f1/r/alias-1',
            'webscraper/2026/12/03/a b', 'webscraper/2026/12/03/h.nothex', f'webscraper/2026/12/03/{"x" * 65}'}}
        assert retention.other_archive_folders(item) == []
        # an entry naming another scope's root only ever names a folder below the item's own
        item = {**KEY, 'source_id': 'rev-1', ALSO_ARCHIVED_AS: {'ws/other/raw/webscraper/alias-1'}}
        assert [other.folder for other in retention.other_archive_folders(item)] == \
            ['raw/ws/other/raw/webscraper/alias-1/']
        assert retention.other_archive_folders({**KEY, ALSO_ARCHIVED_AS: 'webscraper/2026/12/03/alias-1'}) == []
