"""A refresh keeps what it did not learn again (7.186.00): a document the refresh's notes do not touch is v1's, with
its claims, citations and flags, never blanked.

Before 7.186.00 the reduce built every document from the refresh's notes alone (only people's edits carried), so a
refresh whose mapper notes covered only some documents drafted the others as 'Nothing is known about this yet.' and an
approver who approved it lost v1's knowledge of them.
"""
from __future__ import annotations

from engineering.knowledge.notes import Note
from engineering.knowledge.reduce import Edit, Flagged, Pack, apply_edits, reduce_package, render
from engineering.knowledge.test.fixtures import SHA_A, SHA_B, rules

WEB = 'packages/web'


def note(claim: str, *citations: str, kind: str = 'convention', subject: str = '', author: str = '') -> Note:
    return Note(kind, WEB, claim, tuple(citations), subject, author)


V1_TESTS = note('Tests sit beside the code.', 'packages/web/test/app.test.ts:1', SHA_A, kind='test-strategy',
                subject='tests')
V1_ARCH = note('Routes live under src/routes.', 'packages/web/src/routes/home.ts:3', kind='architecture')
V1_CONVENTION = note('Errors are typed results.', 'packages/web/src/app.ts:12', subject='errors')


def _v1() -> Pack:
    return reduce_package(WEB, [V1_TESTS, V1_ARCH, V1_CONVENTION])


def test_a_refresh_whose_notes_cover_some_documents_keeps_v1s_others_with_their_citations() -> None:
    v1 = _v1()
    refreshed = reduce_package(WEB, [note('Errors are wrapped once.', SHA_B, subject='logging')], v1)
    assert refreshed.documents['test-strategy'] == (V1_TESTS,)
    assert refreshed.documents['architecture'] == (V1_ARCH,)
    assert render(refreshed, 'test-strategy') == render(v1, 'test-strategy')
    assert 'Nothing is known about this yet.' not in render(refreshed, 'architecture')


def test_a_document_the_refresh_learned_again_is_the_refreshs() -> None:
    refreshed = reduce_package(WEB, [note('Errors are wrapped once.', SHA_B, subject='logging')], _v1())
    assert [n.claim for n in refreshed.documents['convention']] == ['Errors are wrapped once.']


def test_a_refresh_with_no_notes_at_all_is_v1() -> None:
    v1 = _v1()
    assert reduce_package(WEB, [], v1).documents == v1.documents


def test_a_kept_documents_edits_and_flags_stay_as_v1_had_them() -> None:
    edit = note('Tests are end to end only.', subject='tests', author='admin-1', kind='test-strategy')
    v1 = apply_edits(_v1(), [Edit(edit, V1_TESTS.id)], rules=rules())
    flagged = reduce_package(WEB, [note('Tests sit in test/.', SHA_A, subject='tests', kind='test-strategy')], v1)
    assert flagged.flagged == (Flagged(note('Tests sit in test/.', SHA_A, subject='tests', kind='test-strategy'),
                                       edit),)
    again = reduce_package(WEB, [note('Errors are wrapped once.', SHA_B, subject='logging')], flagged)
    assert again.documents['test-strategy'] == flagged.documents['test-strategy']
    assert again.flagged == flagged.flagged


def test_a_flag_of_a_document_learned_again_without_its_contradiction_is_gone() -> None:
    edit = note('Tests are end to end only.', subject='tests', author='admin-1', kind='test-strategy')
    v1 = apply_edits(_v1(), [Edit(edit, V1_TESTS.id)], rules=rules())
    flagged = reduce_package(WEB, [note('Tests sit in test/.', SHA_A, subject='tests', kind='test-strategy')], v1)
    again = reduce_package(WEB, [note('Fixtures are shared.', SHA_B, subject='fixtures', kind='test-strategy')],
                           flagged)
    assert flagged.flagged != ()
    assert again.flagged == ()
    assert [n.claim for n in again.documents['test-strategy']] == ['Fixtures are shared.', 'Tests are end to end only.']


def test_another_packages_notes_do_not_count_as_learning_a_document_again() -> None:
    v1 = _v1()
    billing = Note('test-strategy', 'services/billing', 'Invoices are tested by snapshot.', (SHA_B,))
    assert reduce_package(WEB, [billing], v1).documents['test-strategy'] == (V1_TESTS,)


def test_without_a_previous_version_an_untouched_document_is_empty() -> None:
    pack = reduce_package(WEB, [V1_CONVENTION])
    assert pack.documents['test-strategy'] == ()
