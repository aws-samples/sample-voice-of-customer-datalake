"""The network guard (shared/test/network_guard.py, 7.626.00): a test whose run sends a real HTTP request through
botocore fails, even when the code under test swallows the error, in its setup, call or teardown; a test that fails of
its own keeps its error, the guard's words added; a module that sends while it is collected fails its collection; a
request moto answers passes; PYTEST_PLUGINS loads it (as validate.sh's pytest step does, for both of its runs). Each
case runs pytest on a planted test file in a folder of its own."""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

from shared.test.network_guard import refusal

LAMBDA = Path(__file__).resolve().parents[2]
VALIDATE = LAMBDA.parents[1] / 'scripts' / 'validate.sh'
SENDS = re.compile(r'network guard: this test sent \d+ real HTTP request\(s\) through botocore')
_LIST_TABLES = """
import boto3
import botocore.exceptions
import pytest


def _read_nobody_mocked():
    try:
        boto3.client('dynamodb', region_name='us-east-1').list_tables()
    except botocore.exceptions.EndpointConnectionError:
        pass  # (the code under test shrugs the error off: the guard still fails the test)
"""
_IN_CALL = _LIST_TABLES + """

def test_a_read_nobody_mocked():
    _read_nobody_mocked()
"""
_IN_SETUP = _LIST_TABLES + """

@pytest.fixture
def reads_at_setup():
    _read_nobody_mocked()
    yield


def test_with_a_fixture_that_reads(reads_at_setup):
    pass
"""
_IN_TEARDOWN = _LIST_TABLES + """

@pytest.fixture
def reads_at_teardown():
    yield
    _read_nobody_mocked()


def test_with_a_fixture_that_reads_after(reads_at_teardown):
    pass
"""
_OWN_FAILURE = """
import boto3


def test_a_read_nobody_mocked_left_to_raise():
    boto3.client('dynamodb', region_name='us-east-1').list_tables()
"""
_AT_COLLECTION = _LIST_TABLES + """
_read_nobody_mocked()


def test_never_reached():
    pass
"""
_MOCKED = """
import boto3
from moto import mock_aws


def test_a_read_moto_answers():
    with mock_aws():
        assert boto3.client('dynamodb', region_name='us-east-1').list_tables()['TableNames'] == []
"""


def _run_planted(tmp_path: Path, source: str, *, by_env: bool = False) -> subprocess.CompletedProcess[str]:
    (tmp_path / 'pytest.ini').write_text('[pytest]\n', encoding='utf-8')
    (tmp_path / 'test_planted.py').write_text(source, encoding='utf-8')
    env = {k: v for k, v in os.environ.items() if k not in ('PYTEST_PLUGINS', 'PYTEST_ADDOPTS', 'PYTEST_XDIST_WORKER')}
    env.update({'PYTHONPATH': str(LAMBDA), 'PYTHONDONTWRITEBYTECODE': '1', 'AWS_ACCESS_KEY_ID': 'testing',
                'AWS_SECRET_ACCESS_KEY': 'testing', 'AWS_DEFAULT_REGION': 'us-east-1',
                'AWS_EC2_METADATA_DISABLED': 'true', 'AWS_MAX_ATTEMPTS': '1', 'AWS_RETRY_MODE': 'standard'})
    plugin = ['-p', 'shared.test.network_guard']
    if by_env:
        env['PYTEST_PLUGINS'] = 'shared.test.network_guard'
        plugin = []
    return subprocess.run(  # noqa: S603 (this interpreter, pytest, on a test file this test wrote)
        [sys.executable, '-B', '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '-p', 'no:xdist',
                           '-p', 'no:cov', *plugin, 'test_planted.py'],
                          cwd=tmp_path, env=env, capture_output=True, text=True, timeout=120, check=False)


def test_a_test_that_sends_a_request_nobody_mocked_fails_naming_it(tmp_path):
    run = _run_planted(tmp_path, _IN_CALL)
    assert (run.returncode, '1 failed' in run.stdout, SENDS.search(run.stdout) is not None,
            'POST https://dynamodb.us-east-1.amazonaws.com/' in run.stdout) == (1, True, True, True), run.stdout[-2000:]


def test_a_fixture_that_sends_at_setup_or_at_teardown_fails_its_test(tmp_path):
    setup, teardown = _run_planted(tmp_path, _IN_SETUP), _run_planted(tmp_path, _IN_TEARDOWN)
    assert [(run.returncode, '1 error' in run.stdout, SENDS.search(run.stdout) is not None)
            for run in (setup, teardown)] == [(1, True, True), (1, True, True)], setup.stdout[-1500:] + teardown.stdout[-1500:]


def test_a_test_that_fails_of_its_own_keeps_its_error_with_the_guards_words(tmp_path):
    run = _run_planted(tmp_path, _OWN_FAILURE)
    assert (run.returncode, 'EndpointConnectionError' in run.stdout, SENDS.search(run.stdout) is not None) == (
        1, True, True), run.stdout[-2000:]


def test_a_module_that_sends_while_it_is_collected_fails_its_collection(tmp_path):
    run = _run_planted(tmp_path, _AT_COLLECTION)
    assert (run.returncode != 0, '1 error' in run.stdout, SENDS.search(run.stdout) is not None,
            'test_never_reached' in run.stdout) == (True, True, True, False), run.stdout[-2000:]


def test_a_test_whose_request_moto_answers_passes(tmp_path):
    run = _run_planted(tmp_path, _MOCKED)
    assert (run.returncode, '1 passed' in run.stdout) == (0, True), run.stdout[-2000:]


def test_pytest_plugins_loads_the_guard_as_validate_and_a_child_run_see_it(tmp_path):
    run = _run_planted(tmp_path, _IN_CALL, by_env=True)
    assert (run.returncode, SENDS.search(run.stdout) is not None) == (1, True), run.stdout[-2000:]


def test_the_words_name_three_requests_and_count_the_rest():
    words = refusal([f'POST https://example.invalid/{n}' for n in range(5)])
    assert ('sent 5 real HTTP request(s)' in words, words.count('https://example.invalid/'), '; and 2 more' in words) == (
        True, 3, True)


def test_validate_loads_the_guard_for_every_pytest_run_of_its_pytest_steps():
    # The pytest step and CI's split of it (8.00.00) run pytest only through scripts/pytest-suite.sh, whose one pytest
    # command loads the guard, and whose traced and timing runs both go through it.
    steps = [line for line in VALIDATE.read_text(encoding='utf-8').splitlines()
             if line.startswith(('def py ', 'def py1 ', 'def py2 ', 'def pycov '))]
    suite = (VALIDATE.parent / 'pytest-suite.sh').read_text(encoding='utf-8')
    assert ([step.count('bash scripts/pytest-suite.sh ') for step in steps], [step.count('-m pytest') for step in steps],
            suite.count('"$PYTHON_BIN" -m pytest'), suite.count('PYTEST_PLUGINS=shared.test.network_guard \\\n'),
            suite.count('-m pytest'), suite.count('run_pytest -n '), suite.count('run_pytest -p no:xdist')) == (
        [1, 1, 1, 1], [0, 0, 0, 0], 1, 1, 1, 1, 1)
