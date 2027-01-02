"""A pair that both opposes and says the same fact reads "differs", not "contradicts" (the Mac's b- check of 7.229.00,
run 01M8W1GS: calculator v10 flagged *module layout* "All logic lives in calculator/ops.py; __init__.py only
re-exports names and holds no logic." as contradicting v8's "All operations are defined in calculator/ops.py and
re-exported by the package __init__.py, which holds no logic of its own.": the two say the same thing).

7.218.00's ``opposes`` is kept as it is: its rules fire on this pair (v10 says *logic* un-negated in one clause where
v8 negates it), and four rules that tried to tell such a pair from a contradiction by shared words each missed a real
contradiction or opposed a rewording (review rounds). What is known is that the two are the same fact by 7.218.00's
evidence and oppose by its rules: the lexicon cannot tell, so the pair reads as 7.231.00's "differs" (the approver
checks whether it adds or replaces), still flagged with the same weight, never applied, never "said again". A pair
that opposes and is not the same fact still reads "contradicts".
"""
from __future__ import annotations

import pytest

from engineering.knowledge.notes import Note
from engineering.knowledge.reduce import Origin, from_json, opposes, reduce_package, render, same_fact, to_json

V8_LAYOUT = ('All operations are defined in calculator/ops.py and re-exported by the package __init__.py, which holds '
             'no logic of its own.')
V10_LAYOUT = 'All logic lives in calculator/ops.py; __init__.py only re-exports names and holds no logic.'
DIFFERS = "differs from version 8's claim on this subject"
CONTRADICTS = "contradicts version 8's claim"


def _refreshed(kind: str, kept: str, refreshed: str):
    old = Note(kind, 'calculator', kept, ('calculator/ops.py:1',), 'module layout')
    new = Note(kind, 'calculator', refreshed, ('calculator/__init__.py:1',), 'module layout')
    return reduce_package('calculator', [new], reduce_package('calculator', [old]), base=Origin(8, 'c8' * 20))


def test_the_b_checks_module_layout_pair_reads_as_differing() -> None:
    shown = render(_refreshed('architecture', V8_LAYOUT, V10_LAYOUT), 'architecture')
    assert DIFFERS in shown
    assert CONTRADICTS not in shown


def test_the_b_checks_module_layout_pair_stays_flagged_and_unapplied() -> None:
    pack = _refreshed('architecture', V8_LAYOUT, V10_LAYOUT)
    assert [(f.claim.claim, f.opposed) for f in pack.flagged] == [(V10_LAYOUT, False)]
    assert [n.claim for n in pack.documents['architecture']] == [V8_LAYOUT]
    assert pack.reworded == ()


def test_the_opposition_rules_are_7_218s() -> None:
    # (unchanged: the pair opposes and is the same fact, both by 7.218.00's rules)
    assert (opposes(V10_LAYOUT, V8_LAYOUT), same_fact(V10_LAYOUT, V8_LAYOUT)) == (True, True)


def test_a_contradiction_that_is_not_the_same_fact_still_reads_contradicts() -> None:
    shown = render(_refreshed('architecture', 'The handler validates its input.',
                              'The handler never validates its input.'), 'architecture')
    assert CONTRADICTS in shown
    assert DIFFERS not in shown


@pytest.mark.parametrize(('kept', 'refreshed'), [
    ('Logic lives in calculator/ops.py and in __init__.py.',
     'All logic lives in calculator/ops.py; __init__.py holds no logic.'),
    ('Unit tests and integration tests run in CI on every push.',
     'Unit tests run in CI on every push; integration tests do not run in CI.'),
    ('ops.py holds state; cache.py holds no state.', 'ops.py holds no state; cache.py holds state.'),
    ('The worker in jobs.py logs jobs from the queue.',
     'The worker in jobs.py reads jobs from the queue and writes results to the store; it does not log jobs.'),
], ids=['logic-in-init', 'integration-in-ci', 'swapped-negations', 'negated-in-a-side-clause'])
def test_a_real_contradiction_is_never_said_again_nor_applied(kept: str, refreshed: str) -> None:
    # (the review rounds' cases, each a design's miss: whatever its heading, it stays flagged for the approver)
    pack = _refreshed('architecture', kept, refreshed)
    assert [f.claim.claim for f in pack.flagged] == [refreshed]
    assert pack.reworded == ()
    assert [n.claim for n in pack.documents['architecture']] == [kept]


V3_TESTED = 'The tests cover add, subtract and multiply with one happy-path assertion each.'
V8_TESTED = ('Four pytest functions cover add, subtract, multiply with one case each, and divide by zero expecting '
             'ZeroDivisionError.')


def test_the_b_checks_what_is_tested_pair_reads_as_differing() -> None:
    kept = Note('test-strategy', 'tests', V3_TESTED, ('tests/test_ops.py:3',), 'what is tested')
    refreshed = Note('test-strategy', 'tests', V8_TESTED, ('tests/test_ops.py:1',), 'what is tested')
    pack = reduce_package('tests', [refreshed], reduce_package('tests', [kept]), base=Origin(3, 'c3' * 20))
    shown = render(pack, 'test-strategy')
    assert "differs from version 3's claim on this subject" in shown
    assert 'contradicts' not in shown


def test_the_differing_mark_is_kept_in_pack_json() -> None:
    data = to_json(_refreshed('architecture', V8_LAYOUT, V10_LAYOUT))
    assert [f.opposed for f in from_json(data).flagged] == [False]


def test_a_rewording_that_does_not_oppose_is_still_said_again() -> None:
    # (7.218.00's path, unchanged: the same fact, a shared value among it, and no opposition)
    kept = 'All operations live in calculator/ops.py, one function each.'
    reworded = 'Every operation is defined in calculator/ops.py, one function per operation.'
    pack = _refreshed('architecture', kept, reworded)
    assert (pack.flagged, [f.claim.claim for f in pack.reworded]) == ((), [reworded])
