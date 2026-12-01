"""What a refresh kept and dropped, shown to its approver (7.210.00): a kept document names the version and commit its
claims come from, a document learned again lists the previous version's claims the refresh did not find again, and
a kept citation the refresh's commit no longer holds is marked in its footnote.

Before 7.210.00 a refresh's draft (7.186.00) kept the documents it learned nothing for, unmarked: the approver could
not tell a kept document from one learned again, nor see what a learned-again document had lost.
"""
from __future__ import annotations

from collections.abc import Callable

from engineering.knowledge.notes import Note
from engineering.knowledge.reduce import (
    Edit,
    Origin,
    Pack,
    apply_edits,
    from_json,
    reduce_package,
    render,
    to_json,
)
from engineering.knowledge.test.fixtures import SHA_A, SHA_B, SHA_C, rules

WEB = 'packages/web'
V1 = Origin(1, SHA_A)


def note(claim: str, *citations: str, kind: str = 'convention', subject: str = '', author: str = '') -> Note:
    return Note(kind, WEB, claim, tuple(citations), subject, author)


TESTS = note('Tests sit beside the code.', 'packages/web/test/app.test.ts:1', kind='test-strategy', subject='tests')
ERRORS = note('Errors are typed results.', 'packages/web/src/app.ts:12', subject='errors')
LOGGING = note('One logger per module.', 'packages/web/src/app.ts:3', subject='logging')
LATER = note('Errors are wrapped once.', SHA_B, subject='errors-wrap')


def _v1() -> Pack:
    return reduce_package(WEB, [TESTS, ERRORS, LOGGING])


def _refresh(previous: Pack, *notes: Note, base: Origin = V1,
             check: Callable[[str], bool | None] | None = None) -> Pack:
    return reduce_package(WEB, list(notes), previous, base=base, check=check)


def test_a_kept_document_names_the_version_and_commit_it_came_from() -> None:
    refreshed = _refresh(_v1(), LATER)
    assert refreshed.kept == {'test-strategy': V1}
    text = render(refreshed, 'test-strategy')
    assert f'Kept from version 1 (built from commit `{SHA_A[:12]}`)' in text
    assert 'Kept from version' not in render(refreshed, 'convention')


def test_a_document_kept_again_names_where_its_claims_first_came_from() -> None:
    v2 = _refresh(_v1(), LATER)
    v3 = _refresh(v2, note('Errors are wrapped twice.', SHA_C, subject='errors-wrap'), base=Origin(2, SHA_B))
    assert v3.kept['test-strategy'] == V1
    assert 'Kept from version 1' in render(v3, 'test-strategy')


def test_an_empty_kept_document_is_not_marked() -> None:
    refreshed = _refresh(_v1(), LATER)
    assert 'architecture' not in refreshed.kept
    assert 'Kept from version' not in render(refreshed, 'architecture')


def test_a_document_learned_again_lists_the_claims_it_did_not_find_again() -> None:
    refreshed = _refresh(_v1(), ERRORS, LATER)
    assert refreshed.dropped == (LOGGING,)
    text = render(refreshed, 'convention')
    dropped = text.split('## Dropped since version 1: not found again by this refresh', 1)
    assert len(dropped) == 2
    assert 'One logger per module.' in dropped[1]
    assert 'Errors are typed results.' not in dropped[1]   # (found again: not dropped)
    assert '`packages/web/src/app.ts:3`' in dropped[1]   # (its citation still shown)


def test_a_persons_edit_is_never_listed_as_dropped() -> None:
    edit = note('Logging goes through one logger.', subject='logging', author='admin-1')
    v1 = apply_edits(_v1(), [Edit(edit, LOGGING.id)], rules=rules())
    refreshed = _refresh(v1, LATER)
    assert edit not in refreshed.dropped
    assert edit in refreshed.documents['convention']


def test_a_kept_citation_the_refreshs_commit_no_longer_holds_is_marked() -> None:
    gone = {'packages/web/test/app.test.ts:1': False}
    refreshed = _refresh(_v1(), LATER, check=gone.get)
    assert refreshed.stale == ('packages/web/test/app.test.ts:1',)
    text = render(refreshed, 'test-strategy')
    assert "`packages/web/test/app.test.ts:1` (not found at this refresh's commit)" in text


def test_a_citation_found_or_not_checked_is_not_marked() -> None:
    refreshed = _refresh(_v1(), LATER, check=lambda citation: True if citation.endswith(':1') else None)
    assert refreshed.stale == ()
    assert 'not found at' not in render(refreshed, 'test-strategy')


def test_a_learned_again_documents_citations_are_not_checked() -> None:
    asked: list[str] = []

    def check(citation: str) -> bool | None:
        asked.append(citation)
        return None

    _refresh(_v1(), ERRORS, LATER, check=check)
    assert asked == ['packages/web/test/app.test.ts:1']   # (only the kept test-strategy's)


def test_without_a_base_nothing_is_marked() -> None:
    v1 = _v1()
    refreshed = reduce_package(WEB, [ERRORS, LATER], v1)
    assert (refreshed.kept, refreshed.dropped, refreshed.stale) == ({}, (), ())
    assert render(refreshed, 'test-strategy') == render(v1, 'test-strategy')


def test_the_marks_survive_pack_json_and_an_unmarked_pack_json_is_unchanged() -> None:
    marked = _refresh(_v1(), ERRORS, LATER, check=lambda citation: False if citation.endswith('test.ts:1') else None)
    again = from_json(to_json(marked))
    assert (again.kept, again.dropped, again.dropped_since, again.stale) == (
        marked.kept, marked.dropped, 1, marked.stale)
    assert set(to_json(_v1())) == {'schema', 'package', 'documents', 'flagged', 'packages'}
    assert from_json(to_json(_v1())).kept == {}


def test_a_marked_pack_json_off_its_shape_reads_without_the_bad_marks() -> None:
    data = to_json(_refresh(_v1(), ERRORS, LATER))
    data['kept'] = {'test-strategy': {'version': 'one'}, 'nonsense': {'version': 1, 'built_from': SHA_A}}
    data['dropped'] = [{'kind': 'convention'}, 'x']
    data['stale'] = [1, 'packages/web/x.ts:1']
    pack = from_json(data)
    assert (pack.kept, pack.dropped, pack.stale) == ({}, (), ('packages/web/x.ts:1',))


def test_an_edit_keeps_the_marks() -> None:
    marked = _refresh(_v1(), ERRORS, LATER)
    edit = note('Errors carry a code.', subject='codes', author='admin-1')
    edited = apply_edits(marked, [Edit(edit)], rules=rules())
    assert (edited.kept, edited.dropped, edited.dropped_since) == (marked.kept, marked.dropped, 1)


def test_a_claim_found_again_but_flagged_is_not_listed_as_dropped() -> None:
    edit = note('Logging is per request.', subject='logging', author='admin-1')
    v1 = apply_edits(_v1(), [Edit(edit)], rules=rules())   # (an edit on LOGGING's subject, added beside it)
    refreshed = _refresh(v1, LOGGING, ERRORS)
    assert [f.claim.claim for f in refreshed.flagged] == [LOGGING.claim]
    assert refreshed.dropped == ()


def test_a_dropped_claim_an_edit_says_again_is_no_longer_dropped() -> None:
    marked = _refresh(_v1(), ERRORS, LATER)
    again = note(LOGGING.claim, 'packages/web/src/app.ts:3', subject='logging', author='admin-1')
    edited = apply_edits(marked, [Edit(again)], rules=rules())
    assert (edited.dropped, edited.dropped_since) == ((), 0)
    assert 'Dropped since' not in render(edited, 'convention')


def test_the_agents_render_has_no_approver_only_part_and_an_unmarked_one_is_the_same_bytes() -> None:
    marked = _refresh(_v1(), ERRORS, LATER, check=lambda citation: False if citation.endswith('test.ts:1') else None)
    for_agents = {kind: render(marked, kind, review=False) for kind in ('test-strategy', 'convention')}
    assert all('Kept from version' not in text and 'not found at' not in text and 'Dropped since' not in text
               for text in for_agents.values())
    assert TESTS.claim in for_agents['test-strategy']
    assert '`packages/web/test/app.test.ts:1`' in for_agents['test-strategy']   # (its citation, unmarked)
    unmarked = _v1()
    assert all(render(unmarked, kind, review=False) == render(unmarked, kind)
               for kind in ('architecture', 'convention', 'review-guide', 'test-strategy', 'ci', 'glossary',
                            'how-we-work'))


def test_a_version_number_in_pack_json_is_never_a_bool() -> None:
    data = to_json(_refresh(_v1(), ERRORS, LATER))
    data['dropped_since'] = True
    data['kept'] = {'test-strategy': {'version': True, 'built_from': SHA_A}}
    pack = from_json(data)
    assert (pack.dropped_since, pack.kept) == (0, {})
