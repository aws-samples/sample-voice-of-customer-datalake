"""Bounds found in review round 2: the credential check's cost, a crash early in a large build, a refusal's exit."""
import time

import pytest

from engineering.codekb.index import files as listing
from engineering.codekb.kbfile import open_kb
from engineering.codekb.query import Reader
from engineering.codekb.test import repo, workers
from engineering.quality_gate.text import redact


@pytest.mark.timing
@pytest.mark.parametrize('text', ['token' * 200_000, 'a' * 1_000_000, ('x' * 5_000 + '\n') * 200],
                         ids=['keyword-run', 'word-run', 'long-lines'])
def test_the_credential_check_of_a_hostile_megabyte_is_bounded(text):
    started = time.monotonic()
    listing._holds_secret(text)   # the check itself, on its worst inputs
    assert time.monotonic() - started < 10


# Fixture parts no scanner takes for a credential where they are written: they are joined into the texts below.
_KEY_LINE = '-----{} RSA PRIVATE KEY-----'
_VALUE = 'abcdefgh' + '1234'


def test_a_credential_straddling_two_windows_is_still_found():
    assert listing._holds_secret('x' * 1000 + ' AKIAIOSFODNN7EXAMPLE ')
    block = _KEY_LINE.format('BEGIN') + '\n' + 'A' * 3000 + '\n' + _KEY_LINE.format('END')
    assert listing._holds_secret(block)


def test_the_gate_still_masks_a_quoted_value_under_a_secret_name():
    assert redact('api_key = "' + _VALUE + '"') == '<redacted>'


def test_a_crash_early_in_a_large_build_costs_only_its_file(tmp_path):
    files = {f'm{i:03d}.py': f'def f{i}():\n    return {i}\n' for i in range(400)}
    files['m003.py'] += f'# {workers.MARKER.decode()}\n'
    out, _summary = repo.build(tmp_path, files, workers=4, work=workers.crash_on_marker)
    statuses = dict(repo.rows(out, 'SELECT path, parse_status FROM files'))
    crashed = statuses.pop('m003.py')
    assert crashed == 'error'
    assert set(statuses.values()) == {'ok'}


def test_changed_since_never_reports_a_path_the_kb_never_lists(tmp_path):
    out, _ = repo.build(tmp_path, {'a.py': 'x = 1\n'})
    reader = Reader(open_kb(out))
    current = dict(reader.conn.execute('SELECT path, blob_sha FROM files').fetchall())
    current['docs/someone@example.com.md'] = '1' * 40
    assert reader.changed_since(current)['added'] == []


def test_a_key_in_a_docstring_longer_than_the_cut_never_reaches_the_kb(tmp_path):
    key = _KEY_LINE.format('BEGIN') + '\n' + 'MIIEpAIBAAKCAQEA' * 100 + '\n' + _KEY_LINE.format('END')
    out, _ = repo.build(tmp_path, {'a.py': f'def f():\n    """{key}"""\n'})
    [(doc,)] = repo.rows(out, "SELECT doc FROM symbols WHERE name = 'f'")
    assert 'MIIEpAIBAAKCAQEA' not in doc


@pytest.mark.timing
def test_the_gates_key_block_pattern_on_many_unclosed_blocks_is_bounded():
    started = time.monotonic()
    redact('-----BEGIN RSA PRIVATE KEY-----\n' * 20_000)
    assert time.monotonic() - started < 10
