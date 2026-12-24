"""The indexer's scale target: a 1M-line repository in at most 5 minutes on a standard session's 2 vCPUs."""
import time

import pytest

from engineering.codekb.test import repo

FILES = 5_000
FUNCTIONS = 20   # 10 lines each: 200 lines a file, 1,000,000 in all


def _synthetic() -> dict[str, str]:
    files = {}
    for index in range(FILES):
        package = f'pkg{index // 100:02d}'
        other = f'pkg{(index // 100 + 1) % (FILES // 100):02d}.mod{index % 100:03d}'
        body = [f'from {other} import f{index % FUNCTIONS}_0', '']
        for function in range(FUNCTIONS):
            body += [f'def f{index}_{function}(value):',
                     f'    """Step {function} of module {index}."""',
                     f'    total = value + {function}',
                     f'    total = f{index % FUNCTIONS}_0(total)' if function else '    total = total * 2',
                     '    if total > 1000:',
                     '        return total',
                     '    for item in range(3):',
                     '        total += item',
                     '    return total',
                     '']
        files[f'{package}/mod{index % 100:03d}.py'] = '\n'.join(body)
    return files


@pytest.mark.slow
@pytest.mark.timing
def test_a_million_lines_index_within_five_minutes_on_two_workers(tmp_path):
    files = _synthetic()
    assert sum(text.count('\n') + 1 for text in files.values()) >= 1_000_000
    started = time.monotonic()
    out, summary = repo.build(tmp_path, files, workers=2)
    seconds = time.monotonic() - started
    assert summary['status'] == 'built'
    assert summary['counts']['symbols'] == FILES * (FUNCTIONS + 1)
    assert seconds <= 300, f'{seconds:.0f} s'
    assert out.stat().st_size < 2 * 1024 ** 3
