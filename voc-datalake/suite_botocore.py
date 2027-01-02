"""One botocore data loader for the whole test process (the root conftest installs it before collection).

moto's ``mock_aws()`` resets boto3's default session on every start, so each mocked world builds a new botocore
session, and with it a new data loader that lists every service directory and parses the service models again: in
a profile of four cross-workspace cases, 36,330 directory listings and 3,329 model parses, a third of their time. The
loader is a read-only cache of botocore's own model files, so one per search path serves every session alike: the
models, endpoints and paginators a client is built from are the same files either way.

The root conftest also puts moto's stubber in every session the suite makes (``stub_sessions_with_moto``).

Not for production code: the Lambdas build one session per container already.
"""
from __future__ import annotations

import importlib
from functools import cache

import botocore.loaders
import botocore.session

_create_loader = botocore.loaders.create_loader


@cache
def _shared_loader(search_path_string: str | None = None) -> botocore.loaders.Loader:
    """botocore's loader for ``search_path_string`` (AWS_DATA_PATH), made once and shared."""
    return _create_loader(search_path_string)


def share_botocore_loader() -> None:
    """Every botocore session made from now on gets the shared loader of its data path."""
    botocore.session.create_loader = _shared_loader


def stub_sessions_with_moto() -> None:
    """Put moto's request stubber in botocore's built-in handlers now, before any test module is imported.

    moto appends its stubber to ``botocore.handlers.BUILTIN_HANDLERS`` when ``moto.core.models`` is first imported, and
    a botocore session copies that list when it is made. Several handlers build a client at import
    (``dynamodb = get_dynamodb_resource()`` in the aggregator, the processor, most API handlers), which makes boto3's
    default session and caches the client in ``shared.aws``. When the first test module collected imported such a
    handler before any module imported moto (``shared/test/test_data_catalogues.py`` before
    ``api/test/test_cross_workspace_routes.py``: 74 failures), that session and client had no stubber: inside a later
    ``mock_aws()`` their calls left the machine and real AWS refused them (RequestTimeTooSkewed, the suite's clock).
    Imported here, the stubber is in every session the suite makes; it passes every call through while no mock runs.
    """
    importlib.import_module('moto.core.models')
