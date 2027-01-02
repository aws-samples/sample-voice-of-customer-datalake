"""A refreshed claim that differs from a kept claim on its subject, with no cue that it opposes it, is flagged as
differing, not as contradicting (the Mac's b- check of 7.223.00, run 01M8V6RF: tests v6 flagged *test layout* as
"contradicts version 3's claim", but the two claims are compatible facts on one subject).

7.218.00's rule flags a refreshed claim on a contested subject in two cases: it opposes a kept claim (``opposes``), or
it is not the same fact as any kept claim. A lexical rule cannot tell, in the second case, a claim that adds to the
kept one from one that contradicts it with no cue, so the heading says what is known: it differs; the approver checks
whether it adds to the kept claim or replaces it. It stays in the flagged section, with the same weight, and neither
case is applied: the kept claim stands.
"""
from __future__ import annotations

from engineering.knowledge.notes import Note
from engineering.knowledge.reduce import Edit, Origin, apply_edits, from_json, reduce_package, render, to_json
from engineering.knowledge.test.fixtures import rules

TESTS = 'tests'
SHA = 'a1' * 20
KEPT = Note('architecture', TESTS, 'All tests live in one flat file, tests/test_ops.py, named after the operations '
            'module it covers.', ('tests/test_ops.py:3',), 'test layout')
REFRESHED = Note('architecture', TESTS, 'Tests are plain pytest functions named test_<operation> in one module, '
                 'test_ops.py, with bare assert statements and no classes or fixtures.', ('tests/test_ops.py:1',),
                 'test layout')
DIFFERS = ("## Flagged for review: differs from version 3's claim on this subject: check whether it adds to it or "
           "replaces it; not applied (approving applies the rest of this draft and keeps version 3's claim as it "
           'is; rejecting applies nothing from this draft)')
CONTRADICTS = "## Flagged for review: contradicts version 3's claim, which is kept; not applied"


def _refreshed(*notes: Note):
    approved = reduce_package(TESTS, [KEPT])
    return reduce_package(TESTS, list(notes), approved, base=Origin(3, SHA))


def test_the_b_checks_test_layout_pair_reads_as_differing() -> None:
    shown = render(_refreshed(REFRESHED), 'architecture')
    assert DIFFERS in shown
    assert 'contradicts' not in shown


def test_an_opposed_pair_still_reads_as_contradicting() -> None:
    opposed = Note('architecture', TESTS, 'Tests do not live in one flat file.', ('tests/test_ops.py:1',),
                   'test layout')
    shown = render(_refreshed(opposed), 'architecture')
    assert CONTRADICTS in shown
    assert 'differs from' not in shown


def test_neither_is_applied_and_the_kept_claim_stands() -> None:
    for note in (REFRESHED, Note('architecture', TESTS, 'Tests do not live in one flat file.',
                                 ('tests/test_ops.py:1',), 'test layout')):
        pack = _refreshed(note)
        assert [n.claim for n in pack.documents['architecture']] == [KEPT.claim]
        assert [f.claim.claim for f in pack.flagged] == [note.claim]


def test_a_differing_flag_is_kept_in_pack_json_and_an_older_flag_reads_as_contradicting() -> None:
    data = to_json(_refreshed(REFRESHED))
    assert [f.get('opposed') for f in data['flagged']] == [False]
    assert [f.opposed for f in from_json(data).flagged] == [False]
    opposed = to_json(_refreshed(Note('architecture', TESTS, 'Tests do not live in one flat file.',
                                      ('tests/test_ops.py:1',), 'test layout')))
    assert 'opposed' not in str(opposed['flagged'])
    assert [f.opposed for f in from_json(opposed).flagged] == [True]


def test_the_agents_read_shows_neither() -> None:
    assert 'Flagged' not in render(_refreshed(REFRESHED), 'architecture', review=False)


OPPOSED = Note('architecture', TESTS, 'Tests do not live in one flat file.', ('tests/test_ops.py:1',), 'test layout')


def test_a_subject_with_an_opposing_claim_and_a_differing_one_shows_each_under_its_heading() -> None:
    shown = render(_refreshed(OPPOSED, REFRESHED), 'architecture')
    assert CONTRADICTS in shown
    assert DIFFERS in shown
    contradicting, differing = shown.split(CONTRADICTS)[1].split(DIFFERS)
    new = 'bare assert statements and no classes or fixtures'   # (a part of REFRESHED Markdown leaves as it is)
    assert OPPOSED.claim in contradicting
    assert new not in contradicting
    assert new in differing
    assert OPPOSED.claim not in differing


def test_a_flag_against_a_persons_edit_still_reads_as_contradicting_it() -> None:
    edit = Note('architecture', TESTS, KEPT.claim, (), KEPT.subject, author='admin-1')   # (a person may cite nothing)
    edited = apply_edits(reduce_package(TESTS, [KEPT]), [Edit(edit)], rules=rules())
    shown = render(reduce_package(TESTS, [REFRESHED], edited, base=Origin(3, SHA)), 'architecture')
    assert '## Flagged for review: contradicts an edit, not applied' in shown
    assert 'differs from' not in shown


def test_a_differing_flag_kept_with_its_document_still_reads_as_differing() -> None:
    # (a later refresh that learns only another document keeps this one, its flags with it)
    approved = from_json(to_json(_refreshed(REFRESHED)))
    later = reduce_package(TESTS, [Note('ci', TESTS, 'CI runs pytest.', ('tests/test_ops.py:1',), 'ci')], approved,
                           base=Origin(4, SHA))
    assert DIFFERS in render(later, 'architecture')


def test_a_persons_edits_flag_reads_as_opposed_whatever_pack_json_says() -> None:
    # (a flag against an edit is always "contradicts an edit": a stored opposed false never makes it differ)
    edit = Note('architecture', TESTS, KEPT.claim, (), KEPT.subject, author='admin-1')
    edited = apply_edits(reduce_package(TESTS, [KEPT]), [Edit(edit)], rules=rules())
    data = to_json(reduce_package(TESTS, [REFRESHED], edited, base=Origin(3, SHA)))
    assert data['flagged']
    for flag in data['flagged']:
        flag['opposed'] = False
    assert [f.opposed for f in from_json(data).flagged] == [True] * len(data['flagged'])
