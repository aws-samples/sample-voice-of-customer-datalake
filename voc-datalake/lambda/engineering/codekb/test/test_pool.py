"""The build's process pool: a worker that dies costs only its own file, and the deadline ends the build."""
import time

import pytest

from engineering.codekb.test import repo, workers


def _files(count, marker_at=None):
    files = {f'm{i:02d}.py': f'def f{i}():\n    return {i}\n' for i in range(count)}
    if marker_at is not None:
        files[f'm{marker_at:02d}.py'] += f'# {workers.MARKER.decode()}\n'
    return files


def test_a_pool_that_cannot_start_is_a_refusal_never_an_unguarded_parse(tmp_path, monkeypatch):
    from engineering.codekb.index import build as builder

    def no_pool(*_args, **_kwargs):
        raise OSError('no /dev/shm')
    monkeypatch.setattr(builder.concurrent.futures, 'ProcessPoolExecutor', no_pool)
    out, summary = repo.build(tmp_path, _files(3), workers=2)
    assert (summary['status'], summary['reason']) == ('refused', 'no worker pool: OSError')
    assert not out.exists()


def test_a_worker_that_dies_costs_only_its_own_file(tmp_path):
    out, summary = repo.build(tmp_path, _files(40, marker_at=7), workers=2, work=workers.crash_on_marker)
    statuses = dict(repo.rows(out, 'SELECT path, parse_status FROM files'))
    crashed = statuses.pop('m07.py')
    assert crashed == 'error'
    assert set(statuses.values()) == {'ok'}
    assert summary['status'] == 'partial'
    assert summary['skipped'] == {'error': 1}


@pytest.mark.timing
def test_the_deadline_ends_a_build_whose_workers_hang(tmp_path):
    started = time.monotonic()
    out, summary = repo.build(tmp_path, _files(10), workers=2, seconds=3.0, work=workers.hang)
    assert time.monotonic() - started < 30
    assert summary['status'] == 'partial'
    assert {status for (status,) in repo.rows(out, 'SELECT parse_status FROM files')} == {'timeout'}
