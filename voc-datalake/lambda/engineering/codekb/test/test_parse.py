"""One file's parse: bounded by its deadline, never raising for the file's sake, cutting what it keeps."""
import time

import pytest

from engineering.codekb.index import parse as parsing
from engineering.codekb.index.grammars import load


def test_a_parse_past_its_deadline_is_a_timeout_with_no_rows():
    source = ('def f(value):\n    return [value for value in range(10) if value]\n\n' * 20_000).encode()
    assert parsing.parse(load('python'), source, seconds=0.0) == parsing.Parsed('timeout')


def test_the_same_file_within_its_deadline_parses():
    source = ('def f(value):\n    return value\n\n' * 200).encode()
    result = parsing.parse(load('python'), source, seconds=5.0)
    assert result.status == 'ok'
    assert len(result.symbols) == 200


def test_an_error_the_binding_raises_is_the_files_error(monkeypatch):
    def refuse(*_args, **_kwargs):
        raise ValueError('refused')
    monkeypatch.setattr(parsing, '_records', refuse)
    assert parsing.parse(load('python'), b'x = 1\n') == parsing.Parsed('error', detail='ValueError')


@pytest.mark.timing
def test_a_hostile_file_of_many_nested_definitions_and_calls_stays_within_its_deadline():
    depth = 400   # nested definitions, each holding the next and a call: the indexer's own loops, not tree-sitter's
    nested = ''.join(f'{"    " * i}def f{i}():\n{"    " * (i + 1)}g{i}()\n' for i in range(depth))
    flat = ''.join(f'def h{i}():\n    k{i}()\n' for i in range(40_000))
    started = time.monotonic()
    result = parsing.parse(load('python'), (nested + flat).encode()[:1024 * 1024], seconds=1.0)
    assert time.monotonic() - started < 4.0
    assert result.status in {'ok', 'partial', 'timeout'}


def test_a_constants_signature_never_holds_its_value():
    [symbol] = parsing.parse(load('python'), b'WEBHOOK = "https://hooks.example.com/T000/B000/XXXX"\n').symbols
    assert symbol.signature == 'WEBHOOK'


def test_a_file_after_a_timed_out_one_is_parsed_from_its_own_start():
    grammar = load('python')
    long = ('def f(value):\n    return [value for value in range(10) if value]\n\n' * 20_000).encode()
    assert parsing.parse(grammar, long, seconds=0.0).status == 'timeout'
    result = parsing.parse(grammar, b'def g():\n    return h()\n')
    assert [(s.name, s.start_line) for s in result.symbols] == [('g', 1)]
    assert [c.name for c in result.calls] == ['h']


def test_bytes_that_are_not_utf8_are_a_partial_parse_never_an_error():
    result = parsing.parse(load('python'), b'def caf\xe9():\n    return 1\n')
    assert result.status == 'partial'
    assert [s.name for s in result.symbols] == ['caf']


def test_a_shell_source_command_is_no_call():
    result = parsing.parse(load('bash'), b'. ./lib.sh\nsource ./other.sh\nmake all\n')
    assert [c.name for c in result.calls] == ['source', 'make']
