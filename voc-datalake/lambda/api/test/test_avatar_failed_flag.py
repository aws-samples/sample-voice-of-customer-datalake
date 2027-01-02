"""A persona whose avatar could not be made says so (7.627.00, the owner's item 1): its generation stores
``avatar_failed``, never when avatars are switched off (a setting), also when its worker cannot start or raises
(7.627.00 (2)), and a regenerate that succeeds removes it from the stored persona."""
from collections.abc import Iterator
from typing import Any, Self
from unittest.mock import patch

import pytest
from moto import mock_aws
from moto_helpers import pk_sk_table

import projects

PROJECT = 'proj-a'
PERSONA = 'persona_1'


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


class _NoThreads:
    """A ThreadPoolExecutor stand-in that cannot start a worker (RuntimeError("can't start new thread"))."""

    def __init__(self, **_kwargs: Any) -> None:
        pass

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        return None

    def submit(self, *_args: Any, **_kwargs: Any) -> None:
        raise RuntimeError("can't start new thread")


def _attached(**patches: Any) -> dict:
    """One persona through ``_attach_avatars`` with ``patches`` on ``projects``; its item."""
    item = {'persona_id': PERSONA}
    with patch.multiple(projects, **patches):
        projects._attach_avatars(PROJECT, [(PERSONA, {'name': 'Ada'}, item)], lambda *_a: None, workspace=None)
    return item


def test_a_persona_whose_avatar_worker_cannot_start_is_marked():
    item = _attached(ThreadPoolExecutor=_NoThreads)
    assert (item.get('avatar_failed'), item.get('avatar_url')) == (True, None)


def test_a_persona_whose_avatar_worker_raises_is_marked():
    def raises(*_args: Any, **_kwargs: Any) -> dict:
        raise ValueError('the worker broke')

    item = _attached(_avatar_for=raises)
    assert (item.get('avatar_failed'), item.get('avatar_url')) == (True, None)


@pytest.fixture
def stored() -> Iterator[Any]:
    """A moto projects table holding one persona marked ``avatar_failed``, wired into ``projects``."""
    with mock_aws():
        table = pk_sk_table('avatar-failed-projects')
        table.put_item(Item={'pk': f'PROJECT#{PROJECT}', 'sk': f'PERSONA#{PERSONA}', 'persona_id': PERSONA,
                             'name': 'Ada', 'avatar_url': None, 'avatar_failed': True})
        with patch.object(projects, 'projects_table', table):
            yield table


def test_a_regenerate_that_makes_the_avatar_removes_the_stored_mark(stored):
    made = {'avatar_url': 's3://b/avatars/persona_1/new.jpeg', 'avatar_prompt': 'p'}
    with patch.object(projects, 'generate_persona_avatar', return_value=made), \
            patch.object(projects, '_sweep_superseded_avatar'), \
            patch.object(projects, 'get_avatar_cdn_url', return_value='https://cdn.example/new.jpeg'):
        projects.regenerate_persona_avatar(PROJECT, PERSONA, workspace=None)
    persona = stored.get_item(Key={'pk': f'PROJECT#{PROJECT}', 'sk': f'PERSONA#{PERSONA}'})['Item']
    assert ('avatar_failed' in persona, persona['avatar_url']) == (False, made['avatar_url'])
