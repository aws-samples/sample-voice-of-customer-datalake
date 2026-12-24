"""Helpers shared by the tests of M3's verify and step 7's last check (scripts/workspaces/migration_verify.py,
migration_last_check.py) and the delta steps they judge: the two scripts as fixtures (alone, or on a borrowed world's
M2 module), the projects' steps, the participants' step and two of its rows, default's members as held, moto's versioned buckets, a step's M2 pass
before its delta, and the last check of one step's rows with its object reads watched."""
from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from datetime import UTC, datetime
from types import ModuleType
from typing import Any, Final

import boto3
import pytest
from boto3.dynamodb.conditions import Key

from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script, run_copy_step
from shared.test.repo_paths import repo_root

VERIFY_SCRIPT: Final = repo_root() / 'scripts' / 'workspaces' / 'migration_verify.py'
LAST_CHECK_SCRIPT: Final = repo_root() / 'scripts' / 'workspaces' / 'migration_last_check.py'

#: The deployment's brand and categories as M2's settings step finds them (the delta steps' and the verify's rows).
BRAND: Final = {'pk': 'SETTINGS#brand', 'sk': 'config', 'name': 'Old name', 'colors': ['#111111']}
CATEGORIES: Final = {'pk': 'SETTINGS#categories', 'sk': 'config', 'categories': [{'name': 'billing'}]}

#: The copy steps that write more than ``copy_page``'s copies: the projects', their participant links', the docshares'.
PROJECT_STEPS: Final = ('projects', 'project_links', 'docshares')

#: A person as the deployment holds them, before M2's participants step.
PERSON: Final = {'pk': 'PERSON#per_1', 'sk': 'META', 'email': 'pat@example.com', 'status': 'active',
                 'gsi1pk': 'PEOPLE', 'gsi1sk': 'pat@example.com', 'updated_at': '2026-12-01T00:00:00+00:00'}

#: The participants' copy step alone: its table and the families it copies.
PARTICIPANTS_STEPS: Final = {'participants': ('voc-participants', ('participants',))}

#: A list whose ``ttl`` (2027-01-01) passes between the delta and a check run after it (the last check's clock).
SWEPT_LIST: Final = {'pk': 'LIST#lst_2', 'sk': 'META', 'name': 'Old list', 'gsi1pk': 'LISTS', 'gsi1sk': 'old list',
                     'ttl': int(datetime(2027, 1, 1, tzinfo=UTC).timestamp())}


def _verify_loaded(*more: str) -> Iterator[ModuleType]:
    """migration_verify.py loaded with M2's script, for a module-scoped fixture to yield from (``more``: the further
    modules it brings in, removed after the test module too)."""
    yield from loaded_script('migration_verify', VERIFY_SCRIPT, (*LOADED_BY_MIGRATE_COPY, 'migration_verify',
                                                                 'migration_routes', *more))


@pytest.fixture(scope='module')
def verify() -> Iterator[ModuleType]:
    """The verify, for a test module to borrow (``verify = support.verify``)."""
    yield from _verify_loaded()


@pytest.fixture(scope='module', name='verify')
def verify_objects_gone() -> Iterator[ModuleType]:
    """The verify with delta-gone's object half (migration_objects_gone.py) brought in, borrowed as ``verify``."""
    yield from _verify_loaded('migration_objects_gone')


@pytest.fixture(scope='module', name='verify')
def verify_on_world(script: ModuleType) -> Iterator[ModuleType]:  # noqa: ARG001 - loaded after the world's M2 module
    """The verify, on the same M2 module a borrowed world's store was built from (its ``script`` fixture)."""
    yield from loaded_script('migration_verify', VERIFY_SCRIPT, ('migration_verify', 'migration_routes'))


@pytest.fixture(scope='module', name='check')
def last_check_on_world(script: ModuleType) -> Iterator[ModuleType]:  # noqa: ARG001 - loaded after the world's M2 module
    """The last check, on the same M2 module a borrowed world's store was built from (its ``script`` fixture)."""
    yield from loaded_script('migration_last_check', LAST_CHECK_SCRIPT, ('migration_last_check', 'migration_verify',
                                                                         'migration_routes'))


def held_members(world: Any) -> dict[str, str]:
    """Default's ``MEMBER#`` rows as it holds them (read consistently): each member's role, by sub."""
    rows = world.workspaces.query(KeyConditionExpression=Key('pk').eq(f'WS#{world.ws}') & Key('sk').begins_with(
        'MEMBER#'), ConsistentRead=True)['Items']
    return {str(row['sk']).removeprefix('MEMBER#'): str(row.get('role')) for row in rows}


def versioned_s3(*buckets: str) -> Any:
    """moto's S3 client with each of ``buckets`` made, versioning on."""
    s3 = boto3.client('s3', region_name='us-east-1')
    for bucket in buckets:
        s3.create_bucket(Bucket=bucket)
        s3.put_bucket_versioning(Bucket=bucket, VersioningConfiguration={'Status': 'Enabled'})
    return s3


def delta_after_m2(script: ModuleType, step: str, store: Any, holder: str, freeze: str) -> Any:
    """M2's pass of ``step`` on ``store`` (its answer not judged), then the store of the delta pass of ``freeze``."""
    run_copy_step(script, step, store, holder)
    return dataclasses.replace(store, delta=freeze)


def projects_delta(script: ModuleType, store: Any, holder: str, freeze: str) -> Any:
    """The delta pass of ``freeze`` over the projects' steps (``PROJECT_STEPS``), each held to end ``ready``: the
    store of that pass."""
    delta = dataclasses.replace(store, delta=freeze)
    for step in PROJECT_STEPS:
        status = run_copy_step(script, step, delta, holder).get('status')
        if status != 'ready':
            raise AssertionError(f'{step}: {status}')
    return delta


def objects_delta_done(deployment: Any, freeze: str) -> None:
    """The objects' delta walk of ``freeze`` recorded done in default: a step whose rule rewrites object links to
    default's copies runs after it."""
    deployment.workspaces.put_item(Item={'pk': f'WS#{deployment.ws}',
                                         'sk': f'MIGRATION#raw-bucket#objects#delta#{freeze}',
                                         'done': True, 'pages': 1, 'families': {}})


def step_rows(check: ModuleType, script: ModuleType, store: Any, ws: str, *, step: str, at: str) -> dict[str, Any]:
    """The last check of default's rows on the one copy step ``step``, at ``at``, the hold always renewed."""
    return check.last_check_rows(store, ws, lambda: True, at=at, steps={step: script.COPY_STEPS[step]})


def watched_step_rows(check: ModuleType, script: ModuleType, store: Any, ws: str, *, step: str,
                      at: str) -> tuple[dict[str, Any], list[str]]:
    """``step_rows`` on ``store`` with its object reads watched: its answer, and every key it asked a HEAD or a
    listing of."""
    asked: list[str] = []
    watched = dataclasses.replace(store, object_copied=lambda key: asked.append(key) or True,
                                  object_listed=asked.append)
    return step_rows(check, script, watched, ws, step=step, at=at), asked
