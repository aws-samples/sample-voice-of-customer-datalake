"""The processor's Silver history passes in any order beside the API's suite (7.205.00): the leaked S3 client.

``shared.aws`` keeps one client per service for the whole process (a warm Lambda reuses it). Some API handlers build
theirs at import (``manual_import_handler.py``'s ``s3 = get_s3_client()``), so collecting an API test file fills the
cache while no moto mock is active. That client comes from boto3's default session, which the processor's own import
(``processor.handler`` builds its clients at import) created before moto was imported, so moto's stubber is not on
it, and ``mock_aws`` swaps the default session only for clients made inside it. A later Silver version write through
``get_s3_client()`` inside the processor test world's ``mock_aws`` then got that client: it went to the real S3
endpoint (with the fake test keys), was refused, and kept nothing. test_silver_history.py failed: 4 tests when all of
lambda/processor/test/ ran before lambda/api/test/test_csv_links_workspace.py in one process, 3 with this pair. The
processor's test worlds now empty that cache inside their mock (processor/test/test_source_updates.py
``s3_client_of_this_mock``).

The pair is run here in one pytest process of its own, the order that leaked: red before the fix (3 failed).
"""
from __future__ import annotations

import os
import subprocess
import sys

from shared.test.repo_paths import repo_root

# (the processor's Silver history first, then an API file whose collection imports manual_import_handler)
_PAIR = ('lambda/processor/test/test_silver_history.py', 'lambda/api/test/test_csv_links_workspace.py')
# (the parent run's coverage and xdist settings stay the parent's: the child measures and splits nothing)
_PARENT_ONLY = ('COV_CORE_', 'COVERAGE_', 'PYTEST_XDIST', 'PYTEST_ADDOPTS')


def test_the_processors_silver_history_passes_after_an_api_file_is_collected_in_the_same_process() -> None:
    env = {name: value for name, value in os.environ.items() if not name.startswith(_PARENT_ONLY)}
    done = subprocess.run(  # noqa: S603 (this interpreter, pytest, on two of the repository's own test files)
        [sys.executable, '-m', 'pytest', '-q', '--no-cov', '-p', 'no:randomly', '-p', 'no:cacheprovider', *_PAIR],
        cwd=repo_root(), env=env, capture_output=True, text=True, timeout=300, check=False)
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-2000:]
    assert ' passed' in done.stdout
    assert ' failed' not in done.stdout
