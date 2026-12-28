"""voc-retention erases a review under both keys the feedback re-key left (8.00.00, G22/G23; TENETS.md D5;
shared/feedback_rekey.py): the copy (``SOURCE#<source_platform>``, its index keys on it) and its moved original
(``SOURCE#<brand>``, no index key), deployment-wide (a Scan meets both) and in a named workspace (its walk by index
meets the copy alone, whose ``rekey_of`` names the original). The review is counted once in ``deleted_items``, its
original once apart, in ``deleted_rekeyed_originals``; its tombstone is one."""
from typing import Any

from jobs.retention import handler
from jobs.retention.test.conftest import erasure_job, put_feedback
from jobs.retention.test.test_named_workspace_erasure import _job
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID, WS, _items, _tombstones, put_workspace_feedback
from shared.feedback_keys import feedback_item_id
from shared.feedback_rekey import REKEY_OF, REKEYED_TO
from shared.retention import REKEYED_ORIGINALS_COUNTER

JANE = 'Jane Doe'


def _moved(aws: dict[str, Any], copy_key: dict[str, str], original_pk: str) -> None:
    """The copy at ``copy_key`` as the copy script leaves it: naming its original, which is put beside it without
    index keys, naming it back."""
    copy = aws['feedback'].get_item(Key=copy_key)['Item']
    original = {name: value for name, value in copy.items() if not name.startswith('gsi')}
    aws['feedback'].put_item(Item={**original, 'pk': original_pk, REKEYED_TO: dict(copy_key)})
    aws['feedback'].update_item(Key=copy_key, UpdateExpression='SET #of = :of',
                                ExpressionAttributeNames={'#of': REKEY_OF},
                                ExpressionAttributeValues={':of': {'pk': original_pk, 'sk': copy_key['sk']}})


def test_a_deployment_erasure_deletes_the_copy_and_its_original(aws, worker_context):
    put_feedback(aws, 'f1', 'web', author=JANE)
    put_feedback(aws, 'f2', 'web', author='John Roe')
    _moved(aws, {'pk': 'SOURCE#web', 'sk': 'FEEDBACK#f1'}, 'SOURCE#Example Air')

    result = handler.handle_event(erasure_job(aws, JOB_ID, 'author', JANE, legal_basis=BASIS), worker_context)

    assert result['status'] == 'completed'
    assert _items(aws) == {('SOURCE#web', 'FEEDBACK#f2')}
    # the original met twice (by the Scan and by its copy), removed and counted once
    assert (result['deleted_items'], result[REKEYED_ORIGINALS_COUNTER]) == (1, 1)
    assert set(_tombstones(aws)) == {'f1'}


def test_a_named_workspace_erasure_reaches_the_original_through_its_copy(aws, worker_context):
    put_workspace_feedback(aws, WS, '12345', 'tickets')
    copy_key = {'pk': f'WS#{WS}#SOURCE#tickets', 'sk': 'FEEDBACK#12345'}
    # gsi4, as the processor writes it: the workspace's walk finds the copy by it (item_walk.py); the original has none
    aws['feedback'].update_item(Key=copy_key, UpdateExpression='SET gsi4pk = :id', ExpressionAttributeValues={
        ':id': f'WS#{WS}#FEEDBACK#{feedback_item_id("tickets", "12345")}'})
    _moved(aws, copy_key, f'WS#{WS}#SOURCE#Example Air')

    result = handler.handle_event(_job(aws, 'source_id', '12345', source='tickets'), worker_context)

    assert result['status'] == 'completed'
    assert _items(aws) == set()
    assert (result['deleted_items'], result['deleted_workspace_items']) == (1, 1)
    assert result[REKEYED_ORIGINALS_COUNTER] == 1
    assert set(_tombstones(aws, 'tickets')) == {f'{WS}#12345'}
