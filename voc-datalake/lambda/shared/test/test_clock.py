"""Date seeds in tests are read when the test runs, never once at import (shared/test/clock.py).

A module-level ``TODAY = datetime.now(UTC)...`` goes stale when a run crosses 00:00 UTC:
the test seeds yesterday's partition while the code under test reads today's (4.00.03).
"""
import ast
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Final
from unittest.mock import patch

import pytest

from shared.test import clock
from shared.test.clock import held_now, today_utc
from shared.test.source_trees import FileScan

#: One worker runs this module's tests, so its scans share one parse or scan of each file (shared/test/source_trees.py).
pytestmark = pytest.mark.xdist_group(__name__)

ROOTS = [Path(__file__).resolve().parents[2], Path(__file__).resolve().parents[3] / 'plugins']
DATE_SEED_NAME_HINTS = ('TODAY', 'RECENT', 'YESTERDAY', 'DATE')


def _reads_the_clock(node: ast.AST) -> bool:
    return any(
        isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and call.func.attr in ('now', 'today', 'utcnow')
        for call in ast.walk(node)
    )


def _date_seeds_in(path: Path, tree: ast.Module) -> list[str]:
    found = []
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign) and _reads_the_clock(stmt.value):
            names = [t.id for t in stmt.targets if isinstance(t, ast.Name)]
            found += [f'{path.name}:{stmt.lineno} {n}' for n in names if any(h in n.upper() for h in DATE_SEED_NAME_HINTS)]
    return found


def test_today_utc_reads_the_clock_at_each_call():
    first, second = datetime(2026, 1, 1, 23, 59, 59, tzinfo=UTC), datetime(2026, 1, 2, 0, 0, 1, tzinfo=UTC)
    with patch.object(clock, 'datetime') as fake:
        fake.now.side_effect = [first, second]
        assert (today_utc(), today_utc()) == ('2026-01-01', '2026-01-02')
        fake.now.assert_called_with(UTC)


def test_no_test_module_pins_a_date_seed_at_import():
    offenders = [
        seed
        for root in ROOTS
        for path in root.rglob('test_*.py')
        if '/test' in str(path)
        for seed in _module_level_date_seeds(path)
    ]
    assert offenders == []


def test_the_scan_finds_an_import_time_date_seed(tmp_path):
    # Anti-vacuous: the shape that caused the midnight failures is detected.
    sample = tmp_path / 'test_sample.py'
    sample.write_text("from datetime import UTC, datetime\nTODAY = datetime.now(UTC).strftime('%Y-%m-%d')\n")
    assert _module_level_date_seeds(sample) == ['test_sample.py:2 TODAY']


def test_held_now_holds_the_clock_still_at_the_instant_it_yields():
    with held_now() as now:
        first = datetime.now(UTC)
        time.sleep(0.01)
        assert (first, datetime.now(UTC)) == (now, now)
    assert now.tzinfo is UTC
    assert now.microsecond == 0


ORDERINGS = (ast.Lt, ast.LtE, ast.Gt, ast.GtE)
#: Wrappers an elapsed time is read through: ``abs(d)``, ``float(d)``, ``int(d)``, ``d.total_seconds()``.
NUMERIC_WRAPPERS = ('abs', 'float', 'int')


def _is_a_clock_read(node: ast.AST) -> bool:
    """A call of ``now``, ``today`` or ``utcnow`` (as ``_reads_the_clock`` counts them), or ``time.time()``."""
    if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
        return False
    return node.func.attr in ('now', 'today', 'utcnow') or (
        node.func.attr == 'time' and isinstance(node.func.value, ast.Name) and node.func.value.id == 'time')


def _reads_a_clock_in_a_test(node: ast.AST) -> bool:
    return any(map(_is_a_clock_read, ast.walk(node)))


def _is_a_difference(node: ast.expr) -> bool:
    """``a - b``, read as it is or through ``NUMERIC_WRAPPERS`` and ``.total_seconds()``: an elapsed time."""
    while isinstance(node, ast.Call):
        if isinstance(node.func, ast.Name) and node.func.id in NUMERIC_WRAPPERS and len(node.args) == 1:
            node = node.args[0]
        elif isinstance(node.func, ast.Attribute) and node.func.attr == 'total_seconds' and not node.args:
            node = node.func.value
        else:
            break
    return isinstance(node, ast.BinOp) and isinstance(node.op, ast.Sub)


FUNCTION_NODES = (ast.FunctionDef, ast.AsyncFunctionDef)


def _tests_and_helpers(tree: ast.Module) -> list[ast.FunctionDef | ast.AsyncFunctionDef]:
    """The module's functions and its classes' methods, each once (a nested function is part of its own)."""
    found: list[ast.FunctionDef | ast.AsyncFunctionDef] = [
        node for node in tree.body if isinstance(node, FUNCTION_NODES)]
    for cls in (node for node in tree.body if isinstance(node, ast.ClassDef)):
        found += [node for node in cls.body if isinstance(node, FUNCTION_NODES)]
    return found


def _windows_in(path: Path, tree: ast.Module) -> list[str]:
    """(7.613.00, the flaky-test item) Each assert in a test (or helper) that reads the clock and orders an elapsed
    time, a difference, against a bound: the call under test must finish inside the window, which a starved worker
    does not (agents' start_run, 9.4 s of a 5 s window at load 212). Either side of the window can fail, by which
    reads come before the call. Hold the clock (``held_now``) and assert the stamp is the instant. A bracket of reads
    before and after the call (``before + d <= stamp <= after + d``) orders no difference, and is left alone."""
    found = []
    for function in _tests_and_helpers(tree):
        if _reads_a_clock_in_a_test(function):
            found += [f'{path.name}:{sub.lineno} {function.name}' for sub in ast.walk(function)
                      if isinstance(sub, ast.Assert) and isinstance(sub.test, ast.Compare)
                      and any(isinstance(op, ORDERINGS) for op in sub.test.ops)
                      and any(map(_is_a_difference, [sub.test.left, *sub.test.comparators]))]
    return found


def test_no_test_bounds_an_elapsed_time_by_a_window_of_the_wall_clock():
    offenders = [
        window
        for root in ROOTS
        for path in root.rglob('test_*.py')
        if '/test' in str(path)
        for window in _wall_clock_windows(path)
    ]
    assert offenders == []


def test_the_window_scan_finds_an_elapsed_time_bounded_by_seconds(tmp_path):
    # Anti-vacuous: the shape start_run's test had, its abs() and total_seconds() forms, and time.time()'s.
    sample = tmp_path / 'test_sample.py'
    sample.write_text("import time\nfrom datetime import UTC, datetime, timedelta\n\n\nclass TestX:\n"
                      "    def test_x(self, stamp, ttl):\n"
                      "        before = datetime.now(UTC)\n"
                      "        assert timedelta(0) <= stamp - before < timedelta(seconds=5)\n"
                      "        assert abs((stamp - datetime.now(UTC)).total_seconds()) < 60\n"
                      "        assert 60 <= int(ttl) - time.time()\n")
    assert _wall_clock_windows(sample) == [f'test_sample.py:{line} test_x' for line in (8, 9, 10)]


def test_the_window_scan_leaves_a_bracket_of_reads_before_and_after(tmp_path):
    # A read after the call bounds the stamp whatever the call took: no window.
    sample = tmp_path / 'test_sample.py'
    sample.write_text("from datetime import UTC, datetime, timedelta\n\n\ndef test_x(stamp):\n"
                      "    before = datetime.now(UTC)\n"
                      "    assert before + timedelta(days=1) <= stamp <= datetime.now(UTC) + timedelta(days=1)\n")
    assert _wall_clock_windows(sample) == []


def _reads_a_clock_outside_a_lambda(node: ast.AST) -> bool:
    """A clock read (``_is_a_clock_read``) evaluated where ``node`` is, a lambda's body left out: a lambda runs when
    the test calls it, never at collection (its defaults do run then, and are read)."""
    if isinstance(node, ast.Lambda):
        defaults = [*node.args.defaults, *(d for d in node.args.kw_defaults if d is not None)]
        return any(map(_reads_a_clock_outside_a_lambda, defaults))
    return _is_a_clock_read(node) or any(map(_reads_a_clock_outside_a_lambda, ast.iter_child_nodes(node)))


def _parametrize_reads_in(path: Path, tree: ast.Module) -> list[str]:
    """(7.613.00, the flaky-test item) Each test whose ``parametrize`` arguments read a clock at collection: a full
    run reaches the test an hour or more later, so a time taken then is stale (the OAuth clock cases' ``iat``,
    00f44d936)."""
    found = []
    for function in _tests_and_helpers(tree):
        found += [f'{path.name}:{decorator.lineno} {function.name}' for decorator in function.decorator_list
                  if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute)
                  and decorator.func.attr == 'parametrize' and _reads_a_clock_outside_a_lambda(decorator)]
    return found


#: The three scans of each test module from one parse of it (about 2,000 modules: 3 parses each before).
_SCAN: Final = FileScan(lambda path, source: _clock_scans(path, ast.parse(source)))


def _clock_scans(path: Path, tree: ast.Module) -> tuple[list[str], list[str], list[str]]:
    return _date_seeds_in(path, tree), _windows_in(path, tree), _parametrize_reads_in(path, tree)


def _module_level_date_seeds(path: Path) -> list[str]:
    return _SCAN(path)[0]


def _wall_clock_windows(path: Path) -> list[str]:
    return _SCAN(path)[1]


def _collection_time_clock_reads(path: Path) -> list[str]:
    return _SCAN(path)[2]


def test_no_test_reads_a_clock_in_its_parametrize_arguments():
    offenders = [
        read
        for root in ROOTS
        for path in root.rglob('test_*.py')
        if '/test' in str(path)
        for read in _collection_time_clock_reads(path)
    ]
    assert offenders == []


def test_the_parametrize_scan_finds_a_clock_read_and_leaves_one_inside_a_lambda(tmp_path):
    # Anti-vacuous: the shape the OAuth clock cases had (a time taken at collection) is found, in a method, in a
    # pytest.param and in a lambda's default; the same read inside a lambda's body runs when the test calls it.
    sample = tmp_path / 'test_sample.py'
    sample.write_text("import time\nfrom datetime import UTC, datetime\nimport pytest\n\n\nclass TestX:\n"
                      "    @pytest.mark.parametrize('iat', [time.time() + 3600])\n"
                      "    def test_x(self, iat):\n        pass\n\n"
                      "    @pytest.mark.parametrize('iat', [lambda: time.time() + 3600])\n"
                      "    def test_y(self, iat):\n        pass\n\n\n"
                      "@pytest.mark.parametrize('at', [pytest.param(datetime.now(UTC), id='now')])\n"
                      "def test_z(at):\n    pass\n\n\n"
                      "@pytest.mark.parametrize('at', [lambda at=datetime.now(UTC): at])\n"
                      "def test_w(at):\n    pass\n")
    assert sorted(_collection_time_clock_reads(sample)) == [
        'test_sample.py:16 test_z', 'test_sample.py:21 test_w', 'test_sample.py:7 test_x']
