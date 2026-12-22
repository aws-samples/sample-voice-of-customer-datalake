"""A persona whose avatar could not be made says so (7.627.00, the owner's item 1): its generation stores
``avatar_failed``, never when avatars are switched off (a setting), and a regenerate that succeeds removes it."""
from unittest.mock import patch

import pytest

import projects


@pytest.fixture(autouse=True)
def quiet():
    with patch.object(projects, 'metrics'), patch.object(projects, 'logger'):
        yield


@pytest.mark.parametrize('failure', [{'reason': 'error'}, {'reason': 'throttled'}, None],
                         ids=['error', 'throttled', 'no reason'])
def test_a_persona_left_without_its_avatar_is_marked(failure):
    item = {'persona_id': 'p1'}
    result = {'avatar_url': None, 'avatar_prompt': 'p', **({'failure': failure} if failure else {})}
    projects._record_avatar(item, result)
    assert item.get('avatar_failed') is True


def test_avatars_switched_off_is_no_failure():
    item = {'persona_id': 'p1'}
    projects._record_avatar(item, {'avatar_url': None, 'avatar_prompt': None, 'failure': {'reason': 'disabled'}})
    assert 'avatar_failed' not in item


def test_a_made_avatar_is_not_marked():
    item = {'persona_id': 'p1'}
    projects._record_avatar(item, {'avatar_url': 's3://b/avatars/p1.png', 'avatar_prompt': 'p'})
    assert 'avatar_failed' not in item
