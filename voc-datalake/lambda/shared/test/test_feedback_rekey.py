"""The feedback key's builder and the re-key's helpers (8.00.00, G22/G23; shared/feedback_partitions.py,
shared/feedback_rekey.py): the key names the source alone; a scope is done by its own mark, the deployment's with
``all_scopes`` or a deployment born on 8.00.00; until then its readers read both partitions, one row per review, and a
copy's change is mirrored onto its original, never its index keys."""
from collections.abc import Iterator
from typing import Any

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared import review_date_index
from shared.dynamodb_errors import is_index_missing
from shared.feedback_keys import feedback_item_id, feedback_item_key
from shared.feedback_partitions import item_key, partition_source, source_partition
from shared.feedback_rekey import (
    REKEY_OF,
    REKEYED_TO,
    is_moved_original,
    mirror_update,
    read_partitions,
    rekey_done,
    scope_partitions,
    unmoved_query,
)
from shared.indexes import FEEDBACK_BY_ID_INDEX
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
SCOPE = WorkspaceScope(WS)


@pytest.fixture
def aggregates() -> Iterator[Any]:
    with mock_aws():
        yield create_pk_sk_table('rekey-aggregates')


class TestTheBuilder:
    def test_the_key_names_the_source_alone(self):
        assert item_key(None, 'webscraper', 'f1') == {'pk': 'SOURCE#webscraper', 'sk': 'FEEDBACK#f1'}
        assert item_key(SCOPE, 'webscraper', 'f1') == {'pk': f'WS#{WS}#SOURCE#webscraper', 'sk': 'FEEDBACK#f1'}

    def test_the_producer_id_key_is_the_builders(self):
        assert feedback_item_key('csv_upload', 'r1') == item_key(None, 'csv_upload', feedback_item_id('csv_upload', 'r1'))

    @pytest.mark.parametrize(('pk', 'source'), [
        ('SOURCE#web', 'web'), (f'WS#{WS}#SOURCE#web', 'web'), ('SOURCE#', None), ('AUDIT#tombstone#web', None),
        (f'WS#{WS}#DATE#2026-01-01', None), (None, None)])
    def test_a_partition_is_read_back_to_its_source(self, pk, source):
        assert partition_source(pk) == source
        if source is not None:
            assert source_partition(SCOPE if pk.startswith('WS#') else None, source) == pk


class TestDone:
    def test_nothing_marked_is_not_done(self, aggregates):
        assert not rekey_done(None, table=aggregates)
        assert not rekey_done(SCOPE, table=aggregates)

    def test_a_scopes_own_mark(self, aggregates):
        aggregates.put_item(Item={'pk': f'WS#{WS}#FEEDBACK_REKEY', 'sk': 'MARK'})
        assert rekey_done(SCOPE, table=aggregates)
        assert not rekey_done(None, table=aggregates)

    def test_the_deployments_mark_with_every_scope(self, aggregates):
        aggregates.put_item(Item={'pk': 'FEEDBACK_REKEY', 'sk': 'MARK', 'all_scopes': True})
        assert rekey_done(SCOPE, table=aggregates)

    def test_the_deployments_own_mark_alone_holds_for_no_workspace(self, aggregates):
        aggregates.put_item(Item={'pk': 'FEEDBACK_REKEY', 'sk': 'MARK', 'all_scopes': False})
        assert rekey_done(None, table=aggregates)
        assert not rekey_done(SCOPE, table=aggregates)

    def test_a_deployment_born_on_8_00_00(self, aggregates):
        aggregates.put_item(Item={'pk': 'REVIEW_INDEX', 'sk': 'MARK', 'born': True, 'all_scopes': True})
        assert rekey_done(None, table=aggregates)
        assert rekey_done(SCOPE, table=aggregates)

    def test_a_backfilled_review_index_is_no_rekey(self, aggregates):
        aggregates.put_item(Item={'pk': 'REVIEW_INDEX', 'sk': 'MARK', 'all_scopes': True})
        assert not rekey_done(None, table=aggregates)

    def test_not_done_is_read_again_later_and_done_is_kept(self, aggregates):
        now = [0.0]
        assert not rekey_done(None, table=aggregates, clock=lambda: now[0])
        aggregates.put_item(Item={'pk': 'FEEDBACK_REKEY', 'sk': 'MARK'})
        assert not rekey_done(None, table=aggregates, clock=lambda: now[0])  # within the 5 minutes
        now[0] = review_date_index.NOT_READY_TTL_SECONDS + 1
        assert rekey_done(None, table=aggregates, clock=lambda: now[0])
        aggregates.delete_item(Key={'pk': 'FEEDBACK_REKEY', 'sk': 'MARK'})
        assert rekey_done(None, table=aggregates, clock=lambda: now[0])


class TestReaders:
    def test_until_done_the_old_partitions_are_read_beside_the_new_each_once(self, aggregates):
        partitions = scope_partitions(None, 'feedback_form', 'Acme', '', 'feedback_form', aggregates=aggregates)
        assert partitions == ['SOURCE#feedback_form', 'SOURCE#Acme']

    def test_once_done_the_new_one_alone(self, aggregates):
        aggregates.put_item(Item={'pk': 'FEEDBACK_REKEY', 'sk': 'MARK'})
        assert scope_partitions(None, 'feedback_form', 'Acme', aggregates=aggregates) == ['SOURCE#feedback_form']

    def test_two_partitions_read_no_moved_original_and_each_review_once(self):
        rows = {'SOURCE#new': [{'feedback_id': 'a'}], 'SOURCE#old': [{'feedback_id': 'a'}, {'feedback_id': 'b'}, {}]}
        asked: list[dict] = []

        def read(partition: str, kwargs: dict) -> list[dict]:
            asked.append(kwargs)
            return rows[partition]

        found = list(read_partitions(['SOURCE#new', 'SOURCE#old'], read, {'FilterExpression': 'x = :x'}))
        assert found == [{'feedback_id': 'a'}, {'feedback_id': 'b'}, {}]
        assert asked[0] == unmoved_query({'FilterExpression': 'x = :x'})
        assert asked[0]['FilterExpression'] == '(x = :x) AND attribute_not_exists(#rekey_moved)'

    def test_one_partition_is_read_as_asked(self):
        found = list(read_partitions(['SOURCE#new'], lambda _p, kwargs: [kwargs], {'Limit': 1}))
        assert found == [{'Limit': 1}]

    def test_a_moved_original_is_known_by_its_link(self):
        assert is_moved_original({'feedback_id': 'a', REKEYED_TO: {'pk': 'SOURCE#web', 'sk': 'FEEDBACK#a'}})
        assert not is_moved_original({'feedback_id': 'a', REKEY_OF: {'pk': 'SOURCE#Acme', 'sk': 'FEEDBACK#a'}})


class TestAMissingIndex:
    """8.00.00 review (metrics-feedback-05): every ValidationException read as a missing gsi4, so a bad query let a
    review stored under its old key answer 404 with nothing logged."""

    @staticmethod
    def _error(code: str, message: str) -> ClientError:
        return ClientError({'Error': {'Code': code, 'Message': message}}, 'Query')

    def test_dynamodbs_and_motos_missing_index_answers_are_missing(self):
        assert is_index_missing(self._error(
            'ValidationException', f'The table does not have the specified index: {FEEDBACK_BY_ID_INDEX}'),
            FEEDBACK_BY_ID_INDEX)
        assert is_index_missing(self._error('ResourceNotFoundException', f'Index {FEEDBACK_BY_ID_INDEX} not found'),
                                FEEDBACK_BY_ID_INDEX)

    @pytest.mark.parametrize(('code', 'message'), [
        ('ValidationException', 'Invalid KeyConditionExpression: Syntax error'),
        ('ValidationException', 'One or more parameter values were invalid: Aggregated size of all range keys'),
        ('ResourceNotFoundException', 'Requested resource not found'),
    ])
    def test_any_other_fault_is_not(self, code, message):
        assert not is_index_missing(self._error(code, message), FEEDBACK_BY_ID_INDEX)


class TestTheMirror:
    def test_it_sets_the_copys_attributes_and_removes_what_the_copy_lost_never_an_index_key(self):
        original_key = {'pk': 'SOURCE#Acme', 'sk': 'FEEDBACK#a'}
        copy = {'pk': 'SOURCE#web', 'sk': 'FEEDBACK#a', 'category': 'billing', 'gsi2pk': 'CATEGORY#billing',
                REKEY_OF: original_key, 'rekeyed_at': 't'}
        original = {**original_key, 'category': 'delivery', 'subcategory': 'late', REKEYED_TO: {'pk': 'SOURCE#web'}}
        update = mirror_update(original_key, copy, original)
        names, values = update['ExpressionAttributeNames'], update['ExpressionAttributeValues']
        assert update['Key'] == original_key
        assert update['UpdateExpression'] == 'SET #m0 = :m0 REMOVE #r0'
        assert (names['#m0'], values[':m0'], names['#r0']) == ('category', 'billing', 'subcategory')
        assert update['ConditionExpression'] == 'attribute_exists(pk) AND #to.#tpk = :tpk'
        assert values[':tpk'] == 'SOURCE#web'
        # never an index key, nor the copy's own marks, onto the original
        assert not {'gsi2pk', REKEY_OF, 'rekeyed_at', 'sk'} & set(names.values())
