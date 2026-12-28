"""voc-retention: an erasure by email takes the person off the flag rows they edited (8.00.00, G69; TENETS.md D5;
jobs/retention/flag_editors.py, the ``flags`` part of person_walks.py's walk).

An admin who sets another person's flags or way of working is stamped on that row as ``updated_by``, and since 8.00.00
the same write puts the admin's editor row ``USERFLAGS#{admin}`` / ``EDITED#{person}#{flag sk}`` (shared/user_flags.py
``editor_row``). End to end in moto:

- each flag row the erased admin edited loses ``updated_by``, every flag kept (the person's way of working stays,
  tenet 3), counted in ``flag_editors_cleared``; the admin's editor rows are deleted;
- a row saved since by someone else keeps its new editor (the conditional update), its old editor row still deleted;
- another admin's edits and their editor rows are left; a rerun finds nothing;
- a workspace's own erasure never walks the deployment's flag rows;
- the deletes are of ``EDITED#`` rows only, in the ``USERFLAGS#`` partitions IAM pins (lib/stacks/retention-worker.ts).
"""
from __future__ import annotations

from typing import Any, Final

from jobs.retention.test import test_board_ballots as ballots
from jobs.retention.test.people_records_support import partition_of, recorded
from jobs.retention.test.test_board_ballots import ADDRESS, OTHER_ADDRESS, SECOND_JOB, _account, _erase
from jobs.retention.test.test_radar_people_fields import _job, erase_in_ws
from shared import ai_mode, user_flags
from shared.retention import FLAG_EDITORS_COUNTER

pool = ballots.pool

#: The people whose flags the admins edit (subs; their accounts are not needed).
ADA: Final = '00000000-0000-4000-8000-00000000ada0'
BOB: Final = '00000000-0000-4000-8000-00000000b0b0'


def _flags(aws: Any, sub: str, sk: str = user_flags.CONFIG_SK) -> dict[str, Any]:
    return aws['aggregates'].get_item(Key={'pk': f'{user_flags.USERFLAGS_PREFIX}{sub}', 'sk': sk},
                                      ConsistentRead=True)['Item']


def _editor_rows(aws: Any, editor: str) -> list[str]:
    """The sort keys of ``editor``'s editor rows."""
    page = aws['aggregates'].query(
        KeyConditionExpression='pk = :pk AND begins_with(sk, :sk)', ConsistentRead=True,
        ExpressionAttributeValues={':pk': f'{user_flags.USERFLAGS_PREFIX}{editor}',
                                   ':sk': user_flags.EDITED_SK_PREFIX})
    return sorted(str(item['sk']) for item in page['Items'])


def _edit(aws: Any, admin: str, sub: str) -> None:
    """``admin`` sets ``sub``'s memory reviewer flag and way of working, as ``PUT /users/{username}/flags`` does."""
    user_flags.set_flags(aws['aggregates'], sub=sub, username=f'user-{sub}', changes={'memory_reviewer': True},
                         actor_sub=admin)
    ai_mode.set_ai_mode(aws['aggregates'], sub=sub, changes={'ai_mode': ai_mode.MODE_HUMAN_DRIVEN}, actor_sub=admin)


def _avery_edited_ada(aws: Any, pool: Any) -> tuple[str, str]:
    """Two admins' accounts, Avery (the erased address) and Blake (another), once Avery edited Ada's flags: their
    subs."""
    avery = _account(pool, ADDRESS, username='avery')
    blake = _account(pool, OTHER_ADDRESS, username='blake')
    _edit(aws, avery, ADA)
    return avery, blake


class TestTheWritesListTheEditor:
    def test_each_write_puts_the_editor_row_and_edited_key_reads_it_back(self, aws):
        _edit(aws, 'sub-admin', ADA)

        rows = _editor_rows(aws, 'sub-admin')
        assert rows == [f'EDITED#{ADA}#ai_mode', f'EDITED#{ADA}#config']
        assert [user_flags.edited_key(sk) for sk in rows] == [
            {'pk': f'USERFLAGS#{ADA}', 'sk': 'ai_mode'}, {'pk': f'USERFLAGS#{ADA}', 'sk': 'config'}]

    def test_edited_key_refuses_any_other_sort_key(self):
        assert [user_flags.edited_key(sk) for sk in ('config', 'EDITED#', f'EDITED#{ADA}', 'EDITED##config', 7)] == [
            None, None, None, None, None]


class TestTheErasure:
    def test_the_rows_the_person_edited_lose_their_editor_and_keep_every_flag(self, aws, pool, worker_context):
        avery = _account(pool, ADDRESS, username='avery')
        _edit(aws, avery, ADA)
        _edit(aws, avery, BOB)

        assert _erase(aws, worker_context)['status'] == 'completed'

        for sub in (ADA, BOB):
            config, mode = _flags(aws, sub), _flags(aws, sub, ai_mode.AI_MODE_SK)
            assert ('updated_by' in config, 'updated_by' in mode) == (False, False)
            assert (config['memory_reviewer'], mode['mode']) == (True, ai_mode.MODE_HUMAN_DRIVEN)
        assert _editor_rows(aws, avery) == []
        assert _job(aws).get(FLAG_EDITORS_COUNTER) == 4

    def test_a_row_saved_since_by_another_admin_keeps_them(self, aws, pool, worker_context):
        avery, blake = _avery_edited_ada(aws, pool)
        user_flags.set_flags(aws['aggregates'], sub=ADA, username='user-ada', changes={'memory_reviewer': False},
                             actor_sub=blake)

        _erase(aws, worker_context)

        assert _flags(aws, ADA)['updated_by'] == blake
        assert 'updated_by' not in _flags(aws, ADA, ai_mode.AI_MODE_SK)
        assert (_editor_rows(aws, avery), _editor_rows(aws, blake)) == ([], [f'EDITED#{ADA}#config'])
        assert _job(aws).get(FLAG_EDITORS_COUNTER) == 1

    def test_another_admin_s_edits_are_left_and_a_rerun_finds_nothing(self, aws, pool, worker_context):
        _, blake = _avery_edited_ada(aws, pool)
        _edit(aws, blake, BOB)
        _erase(aws, worker_context)

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'

        assert (_flags(aws, BOB)['updated_by'], _flags(aws, BOB, ai_mode.AI_MODE_SK)['updated_by']) == (blake, blake)
        assert len(_editor_rows(aws, blake)) == 2
        assert FLAG_EDITORS_COUNTER not in _job(aws, SECOND_JOB)

    def test_a_workspace_s_own_erasure_leaves_the_deployment_s_flag_rows(self, aws, pool, worker_context):
        avery = _account(pool, ADDRESS, username='avery')
        _edit(aws, avery, ADA)

        erase_in_ws(aws, worker_context)

        assert _flags(aws, ADA)['updated_by'] == avery
        assert len(_editor_rows(aws, avery)) == 2

    def test_the_deletes_are_of_editor_rows_only(self, aws, pool, worker_context):
        avery = _account(pool, ADDRESS, username='avery')
        _edit(aws, avery, ADA)

        with recorded(aws['aggregates'].meta.client, aws['aggregates'].name) as sent:
            _erase(aws, worker_context)

        flags = [(op, request) for op, request in sent
                 if partition_of(request).startswith(user_flags.USERFLAGS_PREFIX)]
        deletes = [request['Key']['sk']['S'] for op, request in flags if op == 'DeleteItem']
        assert sorted(deletes) == [
            f'EDITED#{ADA}#ai_mode', f'EDITED#{ADA}#config']
        assert sorted({op for op, _ in flags}) == ['DeleteItem', 'Query', 'UpdateItem']
