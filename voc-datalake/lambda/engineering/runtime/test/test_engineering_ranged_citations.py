"""A citation of lines together, ``path:first-last``, is kept whole (the Mac's b- check of 7.223.00, run
01M8V6RFSDHM52JPCK331BA2ZT: the tests mapper's *divide by zero* cited only `tests/test_ops.py:18-20` and *coverage
gaps* only `:1-20`, both dropped for their citation; *tested operations* cited :3, :6-7, :10-11, :14-15 and :18-20,
and kept only :3).

One reading of a cited line or span (runtime/outputs.py ``cited_span``) for the harness's check (``write_notes``), the
run's end (knowledge/notes.py ``CitationRules``) and the refresh's (knowledge/understand.py ``citation_check``): each
end a line of the file, the first no later than the last; the harness's near rule holds when any line of the span is
near an occurrence of a name the claim gives.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from engineering.knowledge.notes import CitationRules, Note
from engineering.knowledge.shards import Entry
from engineering.knowledge.understand import Sources, citation_check
from engineering.runtime.outputs import cited_span
from engineering.runtime.test.test_engineering_citations import LONG, _mapper, _note, _write
from engineering.runtime.test.test_engineering_thinned_claims import _tests_pack
from engineering.runtime.test.test_engineering_understand_end import World
from engineering.runtime.test.test_engineering_understand_end import world as world  # (the moto world, a fixture)

TESTS = 'tests'
DIVIDE = Note('test-strategy', TESTS, 'Dividing by zero raises ZeroDivisionError, and a test checks it.',
              ('tests/test_ops.py:18-20',), 'divide by zero')
GAPS = Note('test-strategy', TESTS, 'percent_of has no test.', ('tests/test_ops.py:1-20',), 'coverage gaps')
TESTED = Note('test-strategy', TESTS, 'Each operation has a test of its own.',
              ('tests/test_ops.py:3', 'tests/test_ops.py:6-7', 'tests/test_ops.py:10-11', 'tests/test_ops.py:14-15',
               'tests/test_ops.py:18-20'), 'tested operations')


def _cited(world: World) -> dict[str, tuple[str, ...]]:
    pack = _tests_pack(world, DIVIDE, GAPS, TESTED)
    return {note.claim: note.citations for notes in pack.documents.values() for note in notes}


def test_the_b_checks_ranged_citations_are_kept_whole(world: World) -> None:
    cited = _cited(world)
    assert cited[DIVIDE.claim] == DIVIDE.citations
    assert cited[GAPS.claim] == GAPS.citations
    assert cited[TESTED.claim] == tuple(sorted(TESTED.citations))


@pytest.mark.parametrize(('citation', 'span'), [
    ('a.py:3', ('a.py', 3, 3)), ('a.py:3-5', ('a.py', 3, 5)), ('a.py:3-3', ('a.py', 3, 3)), ('a.py:0', ('a.py', 0, 0)),
    ('a.py:5-3', None), ('a.py:3-', None), ('a.py:-3', None), ('a.py:3-5-7', None), ('a.py:\uff13', None),
    ('a.py:٣', None), ('a.py', None), (':3', None), ('a.py:1234567890', None),
], ids=['a-line', 'a-span', 'a-span-of-one', 'line-zero', 'backwards', 'no-last', 'no-first', 'three-ends',
        'fullwidth-digit', 'arabic-digit', 'no-line', 'no-path', 'ten-digits'])
def test_a_cited_line_or_span_is_read_one_way(citation: str, span: tuple[str, int, int] | None) -> None:
    assert cited_span(citation) == span


@pytest.mark.parametrize(('citation', 'kept'), [
    ('src/a.py:3-9', True), ('src/a.py:2-9', True), ('src/a.py:1-3', False), ('src/a.py:3-10', False),
    ('src/a.py:0-3', False), ('src/a.py:9-3', False),
], ids=['inside', 'both-ends-at-the-edges', 'starts-before', 'ends-after', 'line-zero', 'backwards'])
def test_the_run_s_end_keeps_a_span_with_both_ends_in_what_was_shown(citation: str, kept: bool) -> None:
    rules = CitationRules('github', 'https://github.com/example/app', lines={'src/a.py': (2, 9)})
    assert rules.valid(citation) is kept


@pytest.mark.parametrize(('citation', 'held'), [
    ('src/a.py:1-3', True), ('src/a.py:2-4', False), ('src/a.py:0-2', None),
], ids=['inside', 'past-the-end', 'line-zero'])
def test_the_refresh_checks_a_spans_last_line(citation: str, held: bool | None) -> None:
    check = citation_check(Sources(files=[Entry('src/a.py', 6)], commits_newest_first=[], pull_requests=[],
                                   read=lambda _ref: 'a\nb\nc\n'))
    assert check(citation) is held


def test_the_harness_takes_a_span_of_the_lines_a_claim_is_about(tmp_path: Path) -> None:
    w = _mapper(tmp_path)
    # (ops.py: divide's zero check on lines 18-19)
    assert not _write(w, _note('divide() raises ZeroDivisionError when b is 0.', 'calculator/ops.py:18-19')).error


def test_a_span_past_the_files_end_is_refused_by_its_last_line(tmp_path: Path) -> None:
    w = _mapper(tmp_path)
    answer = _write(w, _note('The operations are pure.', 'calculator/ops.py:24-26'))
    assert "note 1: calculator/ops.py:24-26: past the file's end (it has 25 lines)" in answer.text


def test_a_span_starting_at_line_zero_is_refused(tmp_path: Path) -> None:
    w = _mapper(tmp_path)
    assert 'lines are numbered from 1' in _write(w, _note('The operations are pure.', 'calculator/ops.py:0-3')).text


@pytest.mark.parametrize(('span', 'refused'), [('17-22', False), ('17-21', True), ('24-25', False), ('1-3', True)],
                         ids=['ends-one-before', 'ends-two-before', 'starts-after', 'far-before'])
def test_a_span_is_near_a_name_when_any_of_its_lines_is(tmp_path: Path, span: str, refused: bool) -> None:
    w = _mapper(tmp_path)
    # (percent_of is on lines 23 and 24; 17-21 hold no definition line: divide's body, then two blank lines)
    answer = _write(w, _note('percent_of(pct, value) is the last operation.', f'calculator/ops.py:{span}'))
    assert answer.error is refused


def test_a_span_holding_a_definition_line_covers_the_body_below_it(tmp_path: Path) -> None:
    w = _mapper(tmp_path)
    # (divide's def is line 16, `ZeroDivisionError` on 19: the span 14-16 ends on the def, three lines above)
    assert not _write(w, _note('`ZeroDivisionError` is raised when b is 0.', 'calculator/ops.py:14-16')).error
    assert _write(w, _note('`ZeroDivisionError` is raised when b is 0.', 'calculator/ops.py:1-2')).error


def test_the_refusal_shows_a_span_as_it_was_cited(tmp_path: Path) -> None:
    w = _mapper(tmp_path)
    answer = _write(w, _note('percent_of(pct, value) is the last operation.', 'calculator/ops.py:1-3',
                             'calculator/ops.py:5'))
    assert 'percent_of is not at its citations of calculator/ops.py (1-3, 5); it is on line(s) 23, 24' in answer.text


def test_a_span_from_line_zero_is_refused_with_no_window_shown() -> None:
    rules = CitationRules('github', 'https://github.com/example/app')
    assert (rules.valid('src/a.py:0-3'), rules.valid('src/a.py:1-3')) == (False, True)


def test_a_span_ending_past_the_largest_line_is_refused_with_no_window_shown() -> None:
    rules = CitationRules('github', 'https://github.com/example/app')
    assert (rules.valid('src/a.py:1-10000000'), rules.valid('src/a.py:1-10000001')) == (True, False)


def test_a_span_running_on_past_the_window_is_still_near(tmp_path: Path) -> None:
    # (alpha_value is on line 2 of the settings file: the span 1-30 holds it, though its last line is far after)
    w = _mapper(tmp_path)
    (tmp_path / 'repo' / 'calculator' / 'settings.py').write_text(LONG)
    assert not _write(w, _note('alpha_value starts at 1.', 'calculator/settings.py:1-30')).error
