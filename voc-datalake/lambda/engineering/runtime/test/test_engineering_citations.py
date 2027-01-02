"""A mapper cites the lines it read, and its notes' citations are checked against the checkout before they are written
(the citations fix, the Mac's b- check of 7.218.00, run 01M8TR1E: calculator v7 cited divide's zero check at
ops.py 13-16 and percent_of at 19-21, where the file has them at 18-19 and 23-25).

The cause: the harness's read_file gave the model a file's raw text, so it counted lines itself. Now the mapper's
read_file numbers each line as git does (any role may ask with `numbered`; every other role reads the text as it is),
and write_notes refuses a citation of no file of the checkout, past a file's end, or far from every line where a code
identifier the claim names occurs, naming those lines, so the model re-cites. Nothing is corrected by the harness.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from engineering.runtime.harness.tools import ToolResult
from engineering.runtime.outputs import lines_of, numbered
from engineering.runtime.test.harness_fakes import world

# calculator/ops.py at the b- run's commit, its lines as the Mac read them: divide's docstring 17, the zero check
# 18-19, `return a // b` 20, percent_of 23-25.
OPS = '\n'.join([
    '"""Calculator operations."""', '', '',
    'def add(a, b):', '    return a + b', '', '',
    'def subtract(a, b):', '    return a - b', '', '',
    'def multiply(a, b):', '    return a * b', '', '',
    'def divide(a, b):', '    """Divide a by b; b must not be 0."""', '    if b == 0:',
    "        raise ZeroDivisionError('b is 0')", '    return a // b', '', '',
    'def percent_of(pct, value):', '    """percent_of(15, 200) == 30."""', '    return value * pct / 100',
]) + '\n'


def _mapper(tmp_path: Path, role: str = 'mapper'):
    w = world(tmp_path, role=role)
    (tmp_path / 'repo' / 'calculator').mkdir()
    (tmp_path / 'repo' / 'calculator' / 'ops.py').write_text(OPS)
    return w


def _write(w, *notes: dict) -> ToolResult:
    return w.session.tools.call('write_notes', {'package': 'calculator', 'shard': 'files-1', 'notes': list(notes)})


def _note(claim: str, *citations: str) -> dict:
    return {'kind': 'convention', 'subject': 'operations', 'claim': claim, 'citations': list(citations)}


def test_lines_are_numbered_as_git_numbers_them() -> None:
    assert lines_of('a\r\nb\fc\rd\n') == ['a', 'b\fc\rd']   # (CRLF folded; a form feed and a lone CR stay inside)
    assert lines_of('a\n\n') == ['a', '']                    # (no empty line after the final newline)
    assert numbered('x\ny', first=7).splitlines() == ['     7| x', '     8| y']


def test_the_mappers_read_shows_each_lines_number(tmp_path: Path) -> None:
    w = _mapper(tmp_path)
    read = w.session.tools.call('read_file', {'path': 'calculator/ops.py'})
    assert '    18|     if b == 0:' in read.text
    assert '    23| def percent_of(pct, value):' in read.text


def test_another_roles_read_is_the_text_as_it_is_unless_it_asks_for_numbers(tmp_path: Path) -> None:
    # (so a fixer never writes numbers back into a file)
    w = _mapper(tmp_path, role='fixer')
    read = w.session.tools.call('read_file', {'path': 'calculator/ops.py'})
    assert '| ' not in read.text
    assert '    if b == 0:\n' in read.text
    asked = w.session.tools.call('read_file', {'path': 'calculator/ops.py', 'numbered': True})
    assert '    18|     if b == 0:' in asked.text


def test_the_b_checks_shifted_citations_are_refused_naming_where_the_code_is(tmp_path: Path) -> None:
    # (v7's notes as written: percent_of cited 19-21 lies 2 lines above its def, refused; the zero-division note cites
    # 16, divide's own `def` line, which holds the body below, so it alone passes: the read's numbers fix the rest)
    w = _mapper(tmp_path)
    zero = _note('divide() raises ZeroDivisionError when b is 0.', 'calculator/ops.py:13', 'calculator/ops.py:15',
                 'calculator/ops.py:16')
    percent = _note('percent_of(pct, value) returns value * pct / 100.', 'calculator/ops.py:19',
                    'calculator/ops.py:20', 'calculator/ops.py:21')
    answer = _write(w, zero, percent)
    assert answer.error
    assert 'nothing was written' in answer.text
    assert 'note 2: percent_of is not at its citations of calculator/ops.py (19, 20, 21); it is on line(s) 23, 24' in \
        answer.text
    assert 'note 1:' not in answer.text
    assert w.store.objects == {}


def test_a_definitions_line_covers_the_body_below_it(tmp_path: Path) -> None:
    w = _mapper(tmp_path)
    assert not _write(w, _note('divide() raises ZeroDivisionError when b is 0.', 'calculator/ops.py:16')).error


LONG = '\n'.join(['"""Settings."""', 'alpha_value = 1', *(f'# line {n}' for n in range(3, 41))]) + '\n'


@pytest.mark.parametrize(('cited', 'refused'), [(1, False), (17, False), (18, True)],
                         ids=['one-before', 'fifteen-after', 'sixteen-after'])
def test_a_citation_is_near_a_name_from_one_line_before_to_fifteen_after(tmp_path: Path, cited: int,
                                                                         refused: bool) -> None:
    # (alpha_value is on line 2: a citation from line 1 to line 17 is at it, line 18 is not)
    w = _mapper(tmp_path)
    (tmp_path / 'repo' / 'calculator' / 'settings.py').write_text(LONG)
    answer = _write(w, _note('alpha_value starts at 1.', f'calculator/settings.py:{cited}'))
    assert answer.error is refused


def test_two_lines_before_a_name_is_not_at_it(tmp_path: Path) -> None:
    w = _mapper(tmp_path)
    # (percent_of's def is on line 23: line 21 is two before, line 22 one before)
    assert _write(w, _note('percent_of(pct, value) is the last operation.', 'calculator/ops.py:21')).error
    assert not _write(w, _note('percent_of(pct, value) is the last operation.', 'calculator/ops.py:22')).error


def test_a_name_after_a_dot_is_not_checked(tmp_path: Path) -> None:
    # (an attribute or a module's member, `self.read_all`, `os.path.join`: the name's own definition may be anywhere)
    w = _mapper(tmp_path)
    (tmp_path / 'repo' / 'calculator' / 'settings.py').write_text(LONG.replace('# line 30', 'def read_all(): ...'))
    assert not _write(w, _note('Settings are loaded by self.read_all().', 'calculator/settings.py:2')).error


def test_the_right_lines_are_written(tmp_path: Path) -> None:
    w = _mapper(tmp_path)
    zero = _note('divide() raises ZeroDivisionError when b is 0.', 'calculator/ops.py:18', 'calculator/ops.py:19')
    percent = _note('percent_of(pct, value) returns value * pct / 100.', 'calculator/ops.py:23',
                    'calculator/ops.py:25')
    answer = _write(w, zero, percent)
    assert not answer.error
    key = json.loads(answer.text)['key']
    assert [json.loads(line)['citations'] for line in w.store.objects[key].decode().splitlines()] == [
        zero['citations'], percent['citations']]


@pytest.mark.parametrize(('citation', 'said'), [
    ('calculator/ops.py:26', "past the file's end (it has 25 lines)"),
    ('calculator/ops.py:0', 'lines are numbered from 1'),
    ('calculator/ops.py:19-18', 'cite path:line or path:first-last'),
    ('calculator/ops.py', 'cite path:line or path:first-last'),
    ('calculator/gone.py:1', 'no such file in the checkout'),
    ('calculator/gone/a.py:1', 'no such file in the checkout'),
    ('../etc/passwd:1', 'name the path as the checkout does'),
    ('/etc/passwd:1', 'name the path as the checkout does'),
    ('./calculator/ops.py:3', 'name the path as the checkout does'),
    ('calculator//ops.py:3', 'name the path as the checkout does'),
    ('calculator/my ops.py:3', 'name the path as the checkout does'),
], ids=['past-the-end', 'line-zero', 'a-backwards-span', 'a-bare-path', 'no-such-file', 'no-such-folder', 'outside',
       'absolute', 'dot-segment', 'empty-segment', 'a-space'])
def test_a_citation_of_no_line_of_the_checkout_is_refused(tmp_path: Path, citation: str, said: str) -> None:
    w = _mapper(tmp_path)
    answer = _write(w, _note('The operations are pure.', citation))
    assert (answer.error, f'note 1: {citation}: {said}' in answer.text) == (True, True)


def test_a_commits_sha_and_a_comments_url_are_not_checked_here(tmp_path: Path) -> None:
    w = _mapper(tmp_path)
    answer = _write(w, _note('A review asked for tests.', 'a1' * 20, 'b2' * 32,
                             'https://github.com/example/calculator/pull/3#discussion_r1'))
    assert not answer.error


@pytest.mark.parametrize(('claim', 'refused'), [
    ('The settings are written in TypeScript and kept on GitHub.', False),
    ('`AlphaValue` starts at 1.', True),
], ids=['prose', 'in-backticks'])
def test_a_camelcase_name_is_checked_only_in_backticks(tmp_path: Path, claim: str, refused: bool) -> None:
    # (prose names products in CamelCase, review round 2: a README's "TypeScript" on a later line is no miscount)
    w = _mapper(tmp_path)
    text = LONG.replace('# line 30', 'AlphaValue = 1  # TypeScript, GitHub')
    (tmp_path / 'repo' / 'calculator' / 'settings.py').write_text(text)
    assert _write(w, _note(claim, 'calculator/settings.py:2')).error is refused


@pytest.mark.parametrize('definition', [
    'export default async function percent_of(pct, value) {', 'pub(crate) fn percent_of(pct: u8) -> u8 {',
    'public static class Percent {', 'func percent_of(pct int) int {', 'impl Percent {',
    'private fun percent_of(pct: Int): Int {', 'def percent_of(pct, value):',
], ids=['typescript', 'rust', 'java', 'go', 'rust-impl', 'kotlin', 'python'])
def test_a_definition_line_is_known_in_each_language(tmp_path: Path, definition: str) -> None:
    # (the final go of round 1: an exported, async or scoped definition covers its body too, up to fifteen lines
    # below it: the name is on line 16, so line 1 is the definition, line 2 is neither it nor near the name)
    w = _mapper(tmp_path)
    body = [definition, *(f'  // step {n}' for n in range(1, 15)), '  percent_of_total = value * pct / 100', '}']
    (tmp_path / 'repo' / 'calculator' / 'percent.ts').write_text('\n'.join(body) + '\n')
    answer = _write(w, _note('percent_of_total is the result.', 'calculator/percent.ts:1'))
    assert not answer.error
    assert _write(w, _note('percent_of_total is the result.', 'calculator/percent.ts:2')).error


def test_the_refusal_says_the_definition_line_may_be_cited(tmp_path: Path) -> None:
    w = _mapper(tmp_path)
    answer = _write(w, _note('percent_of(pct, value) is the last operation.', 'calculator/ops.py:4'))
    assert 'it is on line(s) 23, 24 (or add a citation of the definition line of the body it is in)' in answer.text


def test_a_definition_line_covers_fifteen_lines_below_it_and_no_more(tmp_path: Path) -> None:
    w = _mapper(tmp_path)
    body = ['def percent_of(pct, value):', *(f'    # step {n}' for n in range(1, 16)), '    percent_of_total = 1']
    (tmp_path / 'repo' / 'calculator' / 'percent.py').write_text('\n'.join(body) + '\n')
    # (percent_of_total is on line 17: sixteen below the definition)
    assert _write(w, _note('percent_of_total is the result.', 'calculator/percent.py:1')).error


def test_a_name_in_a_path_or_after_a_module_is_not_checked(tmp_path: Path) -> None:
    w = _mapper(tmp_path)
    (tmp_path / 'repo' / 'calculator' / 'settings.py').write_text(LONG.replace('# line 3', 'import my_module'))
    claim = 'The settings sit beside `src/my_module/x.py` and use crate::my_module for parsing.'
    assert not _write(w, _note(claim, 'calculator/settings.py:30')).error


def test_at_most_twenty_problems_are_named(tmp_path: Path) -> None:
    w = _mapper(tmp_path)
    answer = _write(w, *(_note('The operations are pure.', f'calculator/ops.py:{100 + n}') for n in range(25)))
    assert answer.text.count('past the file') == 20


def test_a_path_the_run_s_end_keeps_is_taken(tmp_path: Path) -> None:
    # (the shape check refuses only what knowledge/notes.py would drop: @, + and - are path characters)
    w = _mapper(tmp_path)
    (tmp_path / 'repo' / 'calculator' / '@scope').mkdir()
    (tmp_path / 'repo' / 'calculator' / '@scope' / 'a-b+c.ts').write_text('export const one = 1\n')
    assert not _write(w, _note('The scope exports one.', 'calculator/@scope/a-b+c.ts:1')).error
