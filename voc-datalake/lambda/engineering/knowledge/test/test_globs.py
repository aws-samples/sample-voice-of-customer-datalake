"""Repository globs are matched without a backtracking regex (8.00.00 review, engineering-10;
engineering/knowledge/globs.py): a hostile workspace member or CODEOWNERS pattern is matched in time, and the
patterns mean what the regexes they replace meant."""
from __future__ import annotations

import time

import pytest

from engineering.knowledge.globs import Glob


@pytest.mark.timing
@pytest.mark.parametrize('pattern', ['*a*a*a*a*a*a*a*a*a*a*a*b', '/'.join(['**'] * 40) + '/b', '**a**a**a**a**b'])
def test_a_hostile_pattern_is_matched_in_time(pattern: str) -> None:
    started = time.monotonic()
    for path in ('a' * 4096, '/'.join(['a'] * 2000), f'{"a" * 200}/{"a" * 200}'):
        assert Glob.of(pattern).match(path) is False
    assert time.monotonic() - started < 1.0


@pytest.mark.parametrize(('pattern', 'path', 'matched'), [
    ('packages/*', 'packages/web', True),
    ('packages/*', 'packages/web/src', False),
    ('packages/**', 'packages/web/src', True),
    ('packages/**', 'packages', True),
    ('crates/l?dger', 'crates/ledger', True),
    ('crates/l?dger', 'crates/lodger/x', False),
    ('apps/*-api', 'apps/billing-api', True),
    ('apps/[x]', 'apps/[x]', True),
    ('apps/[x]', 'apps/x', False),
    ('**/docs', 'a/b/docs', True),
])
def test_a_member_pattern_means_what_it_did(pattern: str, path: str, matched: bool) -> None:
    assert Glob.of(pattern).match(path) is matched


@pytest.mark.parametrize(('pattern', 'anchored', 'path', 'matched'), [
    ('*', False, '', True),
    ('services', False, 'apps/services/billing', True),
    ('services', True, 'apps/services', False),
    ('packages/web', True, 'packages/web/src', True),
    ('*.py', False, 'crates/ledger', False),
])
def test_a_codeowners_line_owns_its_path_and_everything_below(pattern: str, anchored: bool, path: str,
                                                              matched: bool) -> None:
    assert Glob.of(pattern, anywhere=not anchored, or_below=True).match(path) is matched
