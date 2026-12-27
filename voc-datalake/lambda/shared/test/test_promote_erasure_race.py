"""A board promote running while an erasure re-keys a supporter's +1 never makes them a participant again (8.01.00,
G84; shared/feature_requests_promote.py; TENETS.md D5).

The erasure by email re-keys the person's +1s without their address (its ``boards`` phase), then erases them in
voc-participants. The promote reads each supporter's +1s again by key right before the person is written (a re-keyed
+1 is not promoted), and once more after the add: a person it created whose +1 was re-keyed between the two reads is
erased again at once, recorded first.
"""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

from shared import feature_requests_promote as promote_module
from shared.exceptions import NotFoundError

ADDRESS = 'rhea@example.com'
REQUEST = {'request_id': 'fr_1'}
NAMED = {'support_id': 'sup_aaaaaaaaaaaaaaaa', 'request_id': 'fr_1', 'email': ADDRESS, 'name': 'Rhea'}
#: The same +1 read again once an erasure took its address off it (its key read, no address left).
WITHOUT_ADDRESS = {'support_id': NAMED['support_id'], 'request_id': 'fr_1'}


def _promote(reads: list[Any], upserted: tuple[str, bool] = ('per_1', True)) -> tuple[dict[str, Any], MagicMock,
                                                                                         MagicMock]:
    """A promote of one supporter whose +1 reads as ``reads`` (each a row, or NotFoundError) at each re-read."""
    upsert, erase = MagicMock(return_value=upserted), MagicMock()
    with patch.object(promote_module, '_requests_list', return_value={'list_id': 'lst_0123456789abcdef'}), \
            patch.object(promote_module, 'supports_of', return_value=[NAMED]), \
            patch.object(promote_module, 'get_support', side_effect=reads), \
            patch.object(promote_module, 'upsert_person', upsert), \
            patch.object(promote_module, 'add_member', return_value=True), \
            patch.object(promote_module, 'erase_person', erase), \
            patch.object(promote_module, 'link_while_project_stands', return_value=True), \
            patch.object(promote_module, 'update_request', return_value={'request_id': 'fr_1'}), \
            patch.object(promote_module, 'get_list', return_value=None):
        answer = promote_module.promote(MagicMock(), MagicMock(), REQUEST, {}, 'proj_1', {}, 'sub-ada',
                                        workspace=None)
    return answer, upsert, erase


def test_a_supporter_whose_plus_one_still_names_them_is_promoted():
    answer, upsert, erase = _promote([NAMED, NAMED])

    assert (answer['added'], answer['skipped']) == (1, [])
    upsert.assert_called_once()
    erase.assert_not_called()


def test_a_plus_one_rekeyed_before_the_write_is_not_promoted_and_not_in_the_answer():
    for gone in (WITHOUT_ADDRESS, NotFoundError('Support not found')):
        answer, upsert, erase = _promote([gone])

        assert (answer['added'], answer['skipped']) == (0, [])
        upsert.assert_not_called()
        erase.assert_not_called()
        assert ADDRESS not in str(answer)


def test_a_person_created_while_the_erasure_rekeyed_the_plus_one_is_erased_again():
    answer, _upsert, erase = _promote([NAMED, NotFoundError('Support not found')])

    assert answer['added'] == 0
    erase.assert_called_once()
    args, kwargs = erase.call_args
    assert args[1] == 'per_1'
    assert kwargs['legal_basis'] == promote_module.PROMOTE_ERASURE_BASIS
    assert kwargs['actor'] == {'sub': 'sub-ada', 'kind': 'system'}
    assert kwargs['workspace'] is None


def test_a_person_who_already_existed_is_left_to_the_erasure():
    """They were there when the erasure looked (it re-keys first, then erases): the erasure's own to erase."""
    answer, _upsert, erase = _promote([NAMED, NotFoundError('Support not found')], upserted=('per_1', False))

    assert answer['added'] == 1
    erase.assert_not_called()
