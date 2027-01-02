"""The deployment's tables under moto, empty, for a test whose own doubles leave a read unanswered (7.620.00).

A test that names ``empty_deployment_tables`` (imported from here) runs with the aggregates and projects tables (the
root conftest's names, AGGREGATES_TABLE and PROJECTS_TABLE, their indexes as core-stack.ts declares them) and the raw
bucket (RAW_DATA_BUCKET) under moto, empty: a category or source settings read, the model settings, a project's
product context, a persona's avatar objects or a data-version bump the test leaves open reads or writes a deployment
with nothing configured (while the test keeps those names), never AWS. A unit test makes no network call.

moto answers the botocore clients built from a session made after it is imported (and, while a mock runs, from the
fresh default session it swaps in); the app builds module-level clients (its tables) as its modules load, which a test
file may do before it imports this module. So the fixture also gives moto's hook (``patch_client``,
``patch_resource``) to every client and resource a loaded module of this folder holds as a module global. Not reached:
a client built so early and kept elsewhere (in a dict, an ``lru_cache``, a class attribute); a whole-suite run under a
network guard is what shows none is left. With no mock started the hook passes every request on.

A test that also creates one of these tables under its own mock fails (ResourceInUseException: a nested mock_aws
keeps the outer one's state); creating the bucket again is a no-op in moto's us-east-1.

Also here (7.626.00): ``patch_built_clients``, moto's hook on every client a loaded module holds, for a test world that
starts its own ``mock_aws`` (a handler imported before moto built its clients without the hook); and
``no_watermarks_table``, a plain function a module wraps as its autouse fixture (``pytest.fixture(no_watermarks_table,
autouse=True, name=...)``).
"""
from __future__ import annotations

import os
import sys
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import NonCallableMock

import boto3
import botocore.client
import pytest
from boto3.resources.base import ServiceResource
from moto import mock_aws
from moto.core.models import patch_client, patch_resource

from shared.test.moto_tables import create_aggregates_table_with_metric_index, create_projects_table_with_type_index

#: The lambda folder, a real path ending in its separator: only its modules' clients are patched (a library's are its
#: own).
LAMBDA_DIR = os.path.realpath(Path(__file__).parents[2]) + os.sep


def patch_built_clients() -> None:
    """moto's hook on every botocore client and boto3 resource a loaded module of this folder holds as a module global
    (``patch_client`` skips a client that has it already; a mock standing in for one is left alone)."""
    for module in list(sys.modules.values()):
        path = getattr(module, '__file__', None)
        # A module with no file (a builtin, a namespace package) holds no client of ours: realpath('') is the cwd.
        if not path or not os.path.realpath(path).startswith(LAMBDA_DIR):
            continue
        for value in list(vars(module).values()):
            if isinstance(value, NonCallableMock):
                continue
            if isinstance(value, botocore.client.BaseClient):
                patch_client(value)
            elif isinstance(value, ServiceResource):
                patch_resource(value)


def no_watermarks_table(monkeypatch: pytest.MonkeyPatch) -> None:
    """For a module's autouse fixture (``pytest.fixture(no_watermarks_table, autouse=True, name=...)``): its tests run
    with no WATERMARKS_TABLE, as they assume (a route then leaves its watermark fields out; the watermark path is
    pinned by its own tests, api/test/test_connector_last_import.py). plugins/conftest.py sets that name at import for
    the plugins' tests (plugins/_shared/base_ingestor.py reads it at import), and an xdist worker that loaded one keeps
    it: an API route listing connectors would then read voc-watermarks with no table mocked (7.626.00)."""
    monkeypatch.delenv('WATERMARKS_TABLE', raising=False)


@pytest.fixture
def empty_deployment_tables() -> Iterator[None]:
    """The module docstring's tables and bucket under moto, empty."""
    with mock_aws():
        patch_built_clients()
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        create_aggregates_table_with_metric_index(os.environ['AGGREGATES_TABLE'], resource)
        create_projects_table_with_type_index(os.environ['PROJECTS_TABLE'], resource)
        boto3.client('s3', region_name='us-east-1').create_bucket(Bucket=os.environ['RAW_DATA_BUCKET'])
        yield
