"""A persona write on a persona the project does not hold answers the persona read's 404 ("Persona not found",
projects.py ``_stored_persona``), never the 500 of a failed write.

``update_persona`` and ``add_persona_note`` write under ``attribute_exists(pk) AND attribute_exists(sk)``: a missing
row fails that condition, which they used to report as "Failed to update persona" / "Failed to add note" (500).
``delete_persona`` reads the persona (strongly) before its transaction: one it finds nowhere is the 404, before
any write (it used to run the transaction, which failed: a 500), and one it cannot read goes on to the transaction
as before. Found by the switch-on suite's one-id check (test_cross_workspace_switch_on.py): A's project with another
place's persona id answered a 500. Any other failure is still the write's 500 (test_projects_mutation_2672_3893.py, test_projects_persona_count_floor.py).
"""
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

import projects
from shared.exceptions import ApiError, NotFoundError, ServiceError

_CONDITION = ClientError({'Error': {'Code': 'ConditionalCheckFailedException', 'Message': 'no row'}}, 'UpdateItem')


@pytest.fixture
def table():
    table = MagicMock()
    with patch.object(projects, 'projects_table', table):
        yield table



#: Each persona write that runs under the row's existence condition (an edit reads the persona first, 8.00.00:
#: below).
EACH_PERSONA_WRITE = pytest.mark.parametrize('write', [
    lambda: projects.add_persona_note('p1', 'per_1', {'text': 'A note'}, workspace=None),
], ids=['note'])


def test_an_edit_of_a_persona_the_project_does_not_hold_is_its_404_and_writes_nothing(table):
    """An edit reads the persona it keeps as a revision first (shared/persona_history.py): none is the 404."""
    table.get_item.return_value = {}
    with pytest.raises(NotFoundError, match=r'^Persona not found$'):
        projects.update_persona('p1', 'per_1', {'tagline': 't'}, workspace=None)
    table.meta.client.transact_write_items.assert_not_called()


def test_an_edit_whose_transaction_fails_otherwise_is_its_500(table):
    table.get_item.return_value = {'Item': {'pk': 'PROJECT#p1', 'sk': 'PERSONA#per_1', 'tagline': 'old'}}
    table.meta.client.transact_write_items.side_effect = ClientError(
        {'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'TransactWriteItems')
    with patch.object(projects.persona_history, 'projects_table_name', return_value='projects-table'), \
            pytest.raises(ServiceError, match=r'^Failed to update persona$'):
        projects.update_persona('p1', 'per_1', {'tagline': 't'}, workspace=None)


def _deleted(table: MagicMock) -> None:
    """``delete_persona`` runs its transaction (which succeeds), its avatar sweep and follow-up stubbed, and answers
    success."""
    table.meta.client.transact_write_items.return_value = {}
    with patch.object(projects, 'projects_table_name', return_value='projects-table'), \
            patch.object(projects, '_sweep_removed_persona_avatars'), patch.object(projects, '_after_personas_deleted'), \
            patch.object(projects, '_delete_persona_revisions'):
        assert projects.delete_persona('p1', 'per_1', workspace=None) == {'success': True}


@EACH_PERSONA_WRITE
def test_a_write_on_a_persona_the_project_does_not_hold_is_its_404(table, write):
    table.update_item.side_effect = _CONDITION
    with pytest.raises(ApiError) as refused:
        write()
    assert isinstance(refused.value, NotFoundError), f'the 500, not the 404: {refused.value!r}'
    assert str(refused.value) == 'Persona not found', refused.value


@EACH_PERSONA_WRITE
def test_any_other_failed_write_is_still_its_500(table, write):
    table.update_item.side_effect = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}},
                                                'UpdateItem')
    with pytest.raises(ServiceError):
        write()


def test_a_delete_of_a_persona_the_project_does_not_hold_is_its_404_and_deletes_nothing(table):
    table.get_item.return_value = {}
    with pytest.raises(NotFoundError, match=r'^Persona not found$'):
        projects.delete_persona('p1', 'per_1', workspace=None)
    table.meta.client.transact_write_items.assert_not_called()


def test_a_delete_whose_read_fails_goes_on_to_its_transaction_as_before(table):
    table.get_item.side_effect = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
    _deleted(table)
    table.meta.client.transact_write_items.assert_called_once()


def test_a_delete_reads_the_persona_strongly_with_its_sort_key_so_a_nameless_one_is_there(table):
    """The read before the delete is consistent (a persona written a moment ago is never refused as missing) and
    projects the sort key beside the name (a persona without a name still reads as there, and is deleted)."""
    table.get_item.return_value = {'Item': {'sk': 'PERSONA#per_1'}}
    _deleted(table)
    read = table.get_item.call_args.kwargs
    assert read['ConsistentRead'] is True
    assert [part.strip() for part in read['ProjectionExpression'].split(',')] == ['#name', 'sk']
    table.meta.client.transact_write_items.assert_called_once()
