"""A refresh never silently replaces a cited claim it contradicts (the owner's 08:40, KB P2): when a refreshed claim on
a subject says something else than the previous version's cited claim on it, and that claim's citations still hold,
the previous claim is kept and the refreshed one is flagged for the approver with both citations, not applied.

Before this, a document the refresh learned again was built from its notes alone: calculator v1's "Only divide()
validates its input." (cited at calculator/ops.py) gave way to v3's "None of the operations validate their inputs.",
which the code says is false, and only a person's edit would have stood.
"""
from __future__ import annotations

from engineering.knowledge.notes import Note
from engineering.knowledge.reduce import Edit, Origin, Pack, apply_edits, from_json, reduce_package, render, to_json
from engineering.knowledge.test.fixtures import SHA_A, SHA_B, rules

WEB = 'packages/web'
V1 = Origin(1, SHA_A)
KIND = 'convention'
FLAGGED = "## Flagged for review: contradicts version 1's claim, which is kept; not applied"


def note(claim: str, *citations: str, subject: str = 'input validation', author: str = '') -> Note:
    return Note(KIND, WEB, claim, tuple(citations), subject, author)


ONLY_DIVIDE = note('Only divide() validates its input.', 'packages/web/src/app.ts:12')
NONE_VALIDATE = note('None of the operations validate their inputs.', 'packages/web/src/app.ts:3')


def _v1(*claims: Note) -> Pack:
    return reduce_package(WEB, list(claims or (ONLY_DIVIDE,)))


def _refreshed_over_an_edit() -> tuple[Note, Pack]:
    """A person's edit on the subject (beside v1's machine claim), and v1 refreshed with ``NONE_VALIDATE``."""
    edit = note('Inputs are validated at the boundary.', subject='input validation', author='admin-1')
    v1 = apply_edits(_v1(), [Edit(edit)], rules=rules())
    return edit, reduce_package(WEB, [NONE_VALIDATE], v1, base=V1)


def test_a_refresh_contradicting_a_cited_claim_keeps_it_and_flags_the_refreshed_one() -> None:
    refreshed = reduce_package(WEB, [NONE_VALIDATE], _v1(), base=V1)
    assert refreshed.documents[KIND] == (ONLY_DIVIDE,)
    assert [(f.claim, f.edit) for f in refreshed.flagged] == [(NONE_VALIDATE, ONLY_DIVIDE)]
    assert refreshed.dropped == ()


def test_the_approver_sees_both_claims_with_their_citations() -> None:
    text = render(reduce_package(WEB, [NONE_VALIDATE], _v1(), base=V1), KIND)
    section = text.split(FLAGGED, 1)
    assert len(section) == 2
    assert 'None of the operations validate their inputs.' in section[1]
    assert 'contradicts: "Only divide() validates its input."' in section[1]
    assert '`packages/web/src/app.ts:3`' in text
    assert '`packages/web/src/app.ts:12`' in text


def test_a_claim_whose_citation_is_gone_is_not_kept_and_the_refreshed_one_applies() -> None:
    gone = {'packages/web/src/app.ts:12': False}
    refreshed = reduce_package(WEB, [NONE_VALIDATE], _v1(), base=V1, check=gone.get)
    assert refreshed.documents[KIND] == (NONE_VALIDATE,)
    assert refreshed.flagged == ()
    assert refreshed.dropped == (ONLY_DIVIDE,)


def test_an_uncited_claim_is_not_kept() -> None:
    uncited = note('Only divide() validates its input.')
    refreshed = reduce_package(WEB, [NONE_VALIDATE], _v1(uncited), base=V1)
    assert refreshed.documents[KIND] == (NONE_VALIDATE,)
    assert refreshed.flagged == ()


def test_a_subject_the_refresh_does_not_touch_is_dropped_as_before() -> None:
    other = note('Errors are typed results.', 'packages/web/src/app.ts:20', subject='errors')
    refreshed = reduce_package(WEB, [NONE_VALIDATE], _v1(ONLY_DIVIDE, other), base=V1)
    assert refreshed.dropped == (other,)
    assert ONLY_DIVIDE in refreshed.documents[KIND]


def test_the_refresh_saying_the_same_claim_flags_nothing_and_keeps_one_claim() -> None:
    again = note('Only divide() validates its input.', SHA_B)
    refreshed = reduce_package(WEB, [again], _v1(), base=V1)
    assert refreshed.flagged == ()
    assert refreshed.documents[KIND] == (again,)   # (said again: the refresh's claim, with its citations, as before)


def test_a_persons_edit_on_the_subject_is_still_what_the_refresh_is_flagged_against() -> None:
    edit, refreshed = _refreshed_over_an_edit()
    assert [f.edit for f in refreshed.flagged] == [edit]


def test_the_flag_on_a_kept_claim_survives_pack_json() -> None:
    refreshed = reduce_package(WEB, [NONE_VALIDATE], _v1(), base=V1)
    assert from_json(to_json(refreshed)).flagged == refreshed.flagged


def test_an_edit_replacing_the_kept_claim_settles_the_flag() -> None:
    refreshed = reduce_package(WEB, [NONE_VALIDATE], _v1(), base=V1)
    fixed = note('divide() alone raises on a zero divisor.', subject='input validation', author='admin-1')
    edited = apply_edits(refreshed, [Edit(fixed, ONLY_DIVIDE.id)], rules=rules())
    assert edited.flagged == ()
    assert FLAGGED not in render(edited, KIND)


def test_the_agents_read_leaves_the_flag_out() -> None:
    text = render(reduce_package(WEB, [NONE_VALIDATE], _v1(), base=V1), KIND, review=False)
    assert FLAGGED not in text
    assert NONE_VALIDATE.claim not in text
    assert ONLY_DIVIDE.claim in text


def test_an_edit_saying_the_refreshed_claim_takes_the_kept_one_out() -> None:
    refreshed = reduce_package(WEB, [NONE_VALIDATE], _v1(), base=V1)
    agree = note(NONE_VALIDATE.claim, subject='input validation', author='admin-1')
    edited = apply_edits(refreshed, [Edit(agree)], rules=rules())
    assert edited.flagged == ()
    assert edited.documents[KIND] == (agree,)   # (never both claims published)


def test_another_refreshed_claim_on_a_superseded_kept_claim_is_then_flagged_against_the_edit() -> None:
    also = note('add() validates nothing.', SHA_B)
    refreshed = reduce_package(WEB, [NONE_VALIDATE, also], _v1(), base=V1)
    agree = note(NONE_VALIDATE.claim, subject='input validation', author='admin-1')
    edited = apply_edits(refreshed, [Edit(agree)], rules=rules())
    assert [(f.claim, f.edit) for f in edited.flagged] == [(also, agree)]
    assert ONLY_DIVIDE not in edited.documents[KIND]


def test_a_claim_said_again_beside_a_kept_one_on_its_subject_is_applied_not_flagged() -> None:
    also = note('add() validates nothing.', 'packages/web/src/app.ts:30')
    refreshed = reduce_package(WEB, [also, NONE_VALIDATE], _v1(ONLY_DIVIDE, also), base=V1)
    assert set(refreshed.documents[KIND]) == {ONLY_DIVIDE, also}
    assert [(f.claim, f.edit) for f in refreshed.flagged] == [(NONE_VALIDATE, ONLY_DIVIDE)]
    assert refreshed.dropped == ()


def test_the_same_text_moved_to_a_subject_with_a_kept_claim_is_a_new_claim_there_and_flagged() -> None:
    moved = note('add() validates nothing.', 'packages/web/src/app.ts:30', subject='errors')   # (v1: on errors)
    refreshed = reduce_package(WEB, [note(moved.claim, 'packages/web/src/app.ts:30'), NONE_VALIDATE],
                               _v1(ONLY_DIVIDE, moved), base=V1)
    assert sorted(f.claim.claim for f in refreshed.flagged) == sorted([moved.claim, NONE_VALIDATE.claim])
    assert ONLY_DIVIDE in refreshed.documents[KIND]


def test_a_refresh_only_repeating_a_claim_contests_nothing_and_the_other_is_dropped_as_before() -> None:
    also = note('add() validates nothing.', 'packages/web/src/app.ts:30')
    refreshed = reduce_package(WEB, [also], _v1(ONLY_DIVIDE, also), base=V1)
    assert refreshed.documents[KIND] == (also,)
    assert (refreshed.flagged, refreshed.dropped) == ((), (ONLY_DIVIDE,))


def test_a_subject_a_persons_edit_holds_is_never_contested_by_a_kept_machine_claim() -> None:
    edit, refreshed = _refreshed_over_an_edit()   # (the edit beside v1's machine claim on that subject)
    assert ONLY_DIVIDE not in refreshed.documents[KIND]
    assert [(f.claim, f.edit, f.since) for f in refreshed.flagged] == [(NONE_VALIDATE, edit, 0)]


def test_a_refreshed_claim_is_flagged_against_each_kept_claim_on_its_subject() -> None:
    also = note('multiply() checks its types.', 'packages/web/src/app.ts:30')
    refreshed = reduce_package(WEB, [NONE_VALIDATE], _v1(ONLY_DIVIDE, also), base=V1)
    assert sorted(f.edit.claim for f in refreshed.flagged) == sorted([ONLY_DIVIDE.claim, also.claim])
    assert set(refreshed.documents[KIND]) == {ONLY_DIVIDE, also}


def test_the_kept_documents_citations_are_checked_before_the_contradictions() -> None:
    asked: list[str] = []

    def check(citation: str) -> bool | None:
        asked.append(citation)
        return None

    tests = Note('test-strategy', WEB, 'Tests sit beside the code.', ('packages/web/test/app.test.ts:1',), 'tests')
    reduce_package(WEB, [NONE_VALIDATE], _v1(ONLY_DIVIDE, tests), base=V1, check=check)
    assert asked == ['packages/web/test/app.test.ts:1', 'packages/web/src/app.ts:12']


def test_a_claim_said_again_on_a_subject_a_persons_edit_holds_is_flagged_while_another_subject_is_contested() -> None:
    # (voc-eval's 16:40 gap: while "input validation" is contested, "errors" is held by a person's edit, not by a kept
    # machine claim. So v1's errors claim said again there is a claim the edit decides, flagged against it, never applied beside it.)
    errors = note('Errors are typed results.', 'packages/web/src/app.ts:20', subject='errors')
    edit = note('Errors are raised, never returned.', subject='errors', author='admin-1')
    v1 = apply_edits(_v1(ONLY_DIVIDE, errors), [Edit(edit)], rules=rules())   # (the edit beside v1's errors claim)
    refreshed = reduce_package(WEB, [NONE_VALIDATE, note(errors.claim, 'packages/web/src/app.ts:20', subject='errors')],
                               v1, base=V1)
    assert sorted((f.claim.claim, f.edit.claim) for f in refreshed.flagged) == sorted(
        [(NONE_VALIDATE.claim, ONLY_DIVIDE.claim), (errors.claim, edit.claim)])
    assert errors.claim not in [n.claim for n in refreshed.documents[KIND]]   # (not applied beside the edit)
    assert edit in refreshed.documents[KIND]
