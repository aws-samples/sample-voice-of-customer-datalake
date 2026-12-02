"""A refresh that says a kept claim again under a new subject name lists it as said again in other words, not as
dropped plus new (the Mac's b- check of 7.225.00, run 01M8VPRD1GX92R7XHFJ2BFHS1M: calculator v9 restated v8's claims
as *signatures* for *numeric signatures*, *divide error handling* for *divide by zero*, *percent_of argument order*
for *percent_of semantics*, and the rest; 7.218.00's rewording rule pairs only claims on one subject, so v8's were all
"Dropped since version 8" and v9's new). The claims below are written for the test under the run's subject names,
citing calculator/ops.py's real lines (the run's record keeps the subjects, not the claims' text).

A kept claim and a refreshed one pair when both hold: the same fact (7.218.00's ``same_fact``, no ``opposes``) and a
shared cited line (the same path, overlapping lines). Then, as 7.218.00 does on one subject, the kept claim stays and
the refreshed one is listed beside it, never applied. One to one; a kept claim with no citation, or one whose citation
the refresh's commit no longer holds, never pairs; a renamed subject saying something else, or citing other lines,
is dropped plus new as before.
"""
from __future__ import annotations

from collections.abc import Callable

import pytest

from engineering.knowledge.notes import Note
from engineering.knowledge.reduce import Origin, reduce_package, render

CALC = 'calculator'
SHA = 'b2' * 20
KIND = 'convention'


def _note(subject: str, claim: str, *citations: str) -> Note:
    return Note(KIND, CALC, claim, citations, subject)


V8 = [
    _note('numeric signatures', 'add(), subtract() and multiply() take two numbers a and b and return a number.',
          'calculator/ops.py:4', 'calculator/ops.py:8', 'calculator/ops.py:12'),
    _note('divide by zero', 'divide() raises ZeroDivisionError when b is 0.', 'calculator/ops.py:18',
          'calculator/ops.py:19'),
    _note('percent_of semantics', 'percent_of(pct, value) returns value * pct / 100, so percent_of(15, 200) is 30.',
          'calculator/ops.py:23', 'calculator/ops.py:25'),
]
V9 = [
    _note('signatures', 'add(), subtract() and multiply() each take two numbers a and b, then return a number.',
          'calculator/ops.py:4', 'calculator/ops.py:12'),
    _note('divide error handling', 'divide() raises ZeroDivisionError if its divisor b is 0.', 'calculator/ops.py:18'),
    _note('percent_of argument order', 'percent_of(pct, value) takes the percentage first and returns value * pct / '
          '100, so percent_of(15, 200) is 30.', 'calculator/ops.py:23'),
]


def _all_there(_citation: str) -> bool:
    return True


def _refresh(notes: list[Note], previous: list[Note] = V8, check: Callable[[str], bool | None] | None = _all_there):
    # (single-line citations, as the run's end keeps today: a span reaches the reduce once ranges land)
    v8 = reduce_package(CALC, previous)
    return reduce_package(CALC, notes, v8, base=Origin(8, SHA), check=check)


def test_the_b_checks_renamed_claims_are_said_again_not_dropped() -> None:
    pack = _refresh(V9)
    assert pack.dropped == ()
    # (in the kept document's order: by subject)
    assert [(f.claim.subject, f.edit.subject) for f in pack.reworded] == [
        ('divide error handling', 'divide by zero'), ('signatures', 'numeric signatures'),
        ('percent_of argument order', 'percent_of semantics')]
    # (the kept claims stand, with their own subjects and citations; the refreshed ones are not applied)
    assert pack.documents[KIND] == reduce_package(CALC, V8).documents[KIND]


def test_the_approver_reads_each_renamed_claim_beside_the_kept_one() -> None:
    shown = render(_refresh(V9), KIND)
    assert '## Said again in other words by this refresh (not applied)' in shown
    assert '**divide error handling**: divide() raises ZeroDivisionError if its divisor b is 0.' in shown
    assert 'Dropped since version 8' not in shown


def test_a_renamed_subject_saying_something_else_is_dropped_plus_new() -> None:
    # (on divide's own lines, so only the claim tells them apart)
    other = _note('divide error handling', 'divide() floors its result with the // operator.', 'calculator/ops.py:18-20')
    pack = _refresh([other], previous=[V8[1]])
    assert [n.subject for n in pack.dropped] == ['divide by zero']
    assert [n.claim for n in pack.documents[KIND]] == [other.claim]
    assert pack.reworded == ()


@pytest.mark.parametrize('cited', ['calculator/ops.py:20', 'calculator/divide.py:18-19'],
                         ids=['other-lines', 'the-same-lines-of-another-file'])
def test_the_same_fact_citing_other_lines_is_dropped_plus_new(cited: str) -> None:
    elsewhere = _note('divide error handling', 'divide() raises ZeroDivisionError if its divisor b is 0.', cited)
    pack = _refresh([elsewhere], previous=[V8[1]])
    assert [n.subject for n in pack.dropped] == ['divide by zero']
    assert pack.reworded == ()


def test_a_span_overlapping_the_kept_claims_line_shares_it() -> None:
    kept = _note('divide by zero', 'divide() raises ZeroDivisionError when b is 0.', 'calculator/ops.py:19')
    pack = _refresh([_note('divide error handling', V9[1].claim, 'calculator/ops.py:17-20')], previous=[kept])
    assert [(f.claim.subject, f.edit.subject) for f in pack.reworded] == [('divide error handling', 'divide by zero')]


def test_only_a_claim_of_this_refresh_says_a_kept_claim_again() -> None:
    # (a kept claim the refresh contests stays in the document beside its flag: it never pairs with another kept claim)
    held = _note('zero divisor', 'divide() raises ZeroDivisionError when its b is 0.', 'calculator/ops.py:18-19')
    other = _note('divide by zero', 'divide() raises ZeroDivisionError when b is 0.', 'calculator/ops.py:18-19')
    contest = _note('zero divisor', 'divide() returns infinity for a zero divisor.', 'calculator/ops.py:20')
    pack = _refresh([contest], previous=[held, other])
    assert pack.reworded == ()
    assert [n.subject for n in pack.dropped] == ['divide by zero']


def test_a_kept_claim_whose_citation_is_gone_is_dropped_though_a_refreshed_claim_matches() -> None:
    pack = _refresh([V9[1]], previous=[V8[1]], check=lambda citation: citation != 'calculator/ops.py:19')
    assert [n.subject for n in pack.dropped] == ['divide by zero']
    assert pack.reworded == ()


def test_a_kept_claim_with_no_citation_never_pairs() -> None:
    uncited = Note(KIND, CALC, V8[1].claim, (), V8[1].subject)
    pack = _refresh([V9[1]], previous=[uncited])
    assert pack.reworded == ()


def test_one_refreshed_claim_pairs_with_one_kept_claim_only() -> None:
    # (two kept claims, one refreshed claim matching both: the first pairs, the second is dropped)
    first = _note('divide by zero', 'divide() raises ZeroDivisionError when b is 0.', 'calculator/ops.py:18')
    second = _note('zero divisor', 'divide() raises ZeroDivisionError when its b is 0.', 'calculator/ops.py:18')
    pack = _refresh([V9[1]], previous=[first, second])
    assert [(f.claim.subject, f.edit.subject) for f in pack.reworded] == [('divide error handling', 'divide by zero')]
    assert [n.subject for n in pack.dropped] == ['zero divisor']


def test_an_opposing_claim_under_a_new_subject_never_pairs() -> None:
    opposed = _note('divide error handling', 'divide() does not raise ZeroDivisionError when b is 0.',
                    'calculator/ops.py:18-19')
    pack = _refresh([opposed], previous=[V8[1]])
    assert pack.reworded == ()
    assert [n.subject for n in pack.dropped] == ['divide by zero']


def test_a_kept_claim_said_again_word_for_word_stays_and_pairs_with_no_other() -> None:
    # (round 1: v9 says A again as it was; B, the same fact under another subject, is dropped, never paired with A)
    a = _note('divide by zero', 'divide() raises ZeroDivisionError when b is 0.', 'calculator/ops.py:18')
    b = _note('zero divisor', 'divide() raises ZeroDivisionError when its b is 0.', 'calculator/ops.py:18')
    pack = _refresh([a], previous=[a, b])
    assert [n.claim for n in pack.documents[KIND]] == [a.claim]
    assert [n.subject for n in pack.dropped] == ['zero divisor']
    assert pack.reworded == ()


def test_a_refreshed_claim_with_no_citation_never_pairs() -> None:
    uncited = Note(KIND, CALC, V9[1].claim, (), V9[1].subject)
    pack = _refresh([uncited], previous=[V8[1]])
    assert pack.reworded == ()
    assert [n.subject for n in pack.dropped] == ['divide by zero']


def test_with_no_check_the_two_tests_decide() -> None:
    # (the run's end has no listing and passes no check: the same fact on a shared line pairs)
    pack = _refresh([V9[1]], previous=[V8[1]], check=None)
    assert [(f.claim.subject, f.edit.subject) for f in pack.reworded] == [('divide error handling', 'divide by zero')]
