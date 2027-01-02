"""
Shared DynamoDB table accessors for VoC Lambda functions.
Provides centralized table access with connection reuse.
"""

import os
from collections.abc import Callable, Iterable
from functools import lru_cache
from typing import Any

from shared.aws import get_dynamodb_resource
from shared.exceptions import ConfigurationError

# boto3 resources are built dynamically at runtime; typing these as the
# mypy_boto3 `Table` stub is a cross-module migration (every caller's
# Key/Item shapes would need TypedDicts), so they stay dynamically typed.
_cache: dict[str, Any] = {}


def _get_table(env_var: str) -> Any:
    """Get a DynamoDB table resource by env var name, with connection reuse."""
    if env_var not in _cache:
        table_name = os.environ.get(env_var, '')
        if table_name:
            _cache[env_var] = get_dynamodb_resource().Table(table_name)
    return _cache.get(env_var)


@lru_cache(maxsize=8)
def cached_table(resource: Any, name: str) -> Any:
    """One ``Table`` per (resource, name): boto3 rebuilds the resource class on every ``.Table()``.

    For tables read by name outside the env-var getters below (voc-radar, voc-participants,
    voc-feature-requests); ``cache_clear()`` resets it between tests.
    """
    return resource.Table(name)


def env_tables(envs: Iterable[str]) -> dict[str, Any]:
    """Each table the variables ``envs`` name, by variable; ``ConfigurationError`` naming every one unset."""
    names = {env: os.environ.get(env, '') for env in envs}
    missing = [env for env, name in names.items() if not name]
    if missing:
        raise ConfigurationError(f"Missing table configuration: {', '.join(missing)}")
    resource = get_dynamodb_resource()
    return {env: resource.Table(name) for env, name in names.items()}


#: The environment variable naming voc-jobs.
JOBS_TABLE_ENV = 'JOBS_TABLE'


def get_jobs_table():
    """Get jobs table resource. Requires JOBS_TABLE env var."""
    return _get_table(JOBS_TABLE_ENV)


def get_participants_table():
    """Get voc-participants' table resource (None when ``PARTICIPANTS_TABLE`` is unset): the projects API's, for a
    project's delete of its links (since 7.558.00)."""
    return _get_table('PARTICIPANTS_TABLE')


def get_aggregates_table():
    """Get aggregates table resource. Requires AGGREGATES_TABLE env var."""
    return _get_table('AGGREGATES_TABLE')


def get_feedback_table():
    """Get feedback table resource. Requires FEEDBACK_TABLE env var."""
    return _get_table('FEEDBACK_TABLE')


def get_projects_table():
    """Get projects table resource. Requires PROJECTS_TABLE env var."""
    return _get_table('PROJECTS_TABLE')


def get_workspaces_table():
    """The control plane's voc-workspaces (memberships, entry audits; shared/workspace.py), or None. Requires
    WORKSPACES_TABLE env var. Not a data-path table: no feedback or counter lives there."""
    return _get_table('WORKSPACES_TABLE')


def get_radar_table():
    """voc-radar (other brands' reviews and each scope's Radar settings, docs/radar.md), or None. Requires
    RADAR_TABLE env var."""
    return _get_table('RADAR_TABLE')


def configured_table(table: Any, name: str) -> Any:
    """``table``, or a ConfigurationError (500) naming it when its env var is unset."""
    if table is None:
        raise ConfigurationError(f'{name} table not configured')
    return table


def optional_aggregates_table(open_resource: Callable[[], Any]) -> Any:
    """The table ``AGGREGATES_TABLE`` names, opened on ``open_resource()``, or None when it is unset or empty.

    Read on every call and never cached (unlike ``get_aggregates_table``), and ``open_resource`` is not called
    without a name. Callers pass their own ``get_dynamodb_resource`` so it stays their module's seam.
    """
    name = os.environ.get('AGGREGATES_TABLE', '')
    return open_resource().Table(name) if name else None
