"""A rewording is never a contradiction, and never replaces a kept claim (7.218.00, the b- check's P3; voc-lead's 02:30).

The Mac's b- check of 7.213.00 (calculator v6, run 01M8SDYJ, base v1) flagged three rewordings of v1's cited claims as
contradictions: same subject, other words, same meaning. 7.211.00's rule took any other claim on a kept claim's
subject for a contradiction. Now, on a kept machine claim's subject, what a refresh says that is new is, in turn:
- flagged as before when it opposes the kept claim: (a) its polarity differs over shared content words, (b) a
  quantifier on the same word is of another class, (c) the same anchor carries another value (a number, a version, a
  path, a code identifier), or (d) it says the opposite word;
- left out, unflagged, when none of it has a citation not known gone;
- a likely rewording when every claim of it is the same fact as a kept claim (a shared value, two shared content
  words, the same numbers). It is never applied and never flagged, and is listed beside the kept claim under "Said
  again in other words by this refresh (not applied)". A word-level rule cannot tell "reads" from "writes", so the
  kept claim always stands, and the approver takes a new wording by editing the claim;
- flagged as before otherwise.
A person's edit is outside the rule: every other claim on its subject is flagged against it, as before.
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace

from engineering.knowledge.notes import Note
from engineering.knowledge.reduce import (
    REWORDED,
    REWORDED_HELP,
    Edit,
    Origin,
    Pack,
    apply_edits,
    from_json,
    opposes,
    reduce_package,
    render,
    same_fact,
    to_json,
)
from engineering.knowledge.test.fixtures import rules

CALC = 'calculator'
V1 = Origin(1, 'a1' * 20)


def note(kind: str, subject: str, claim: str, *citations: str, author: str = '') -> Note:
    return Note(kind, CALC, claim, tuple(citations), subject, author)


# The b- check's three flagged rewordings (~/reports/voc-kb-flag-pairs.txt: v1's claim, then v6's refreshed one).
PERCENT_V1 = note('convention', 'percent_of semantics',
                  'percent_of(pct, value) returns value * pct / 100, so percent_of(15, 200) == 30; the docstring gives '
                  'this example.', 'calculator/ops.py:24', 'calculator/ops.py:25')
PERCENT_V6 = note('convention', 'percent_of semantics',
                  'percent_of(pct, value) returns value * pct / 100; its docstring gives the example '
                  'percent_of(15, 200) == 30.', 'calculator/ops.py:23', 'calculator/ops.py:24', 'calculator/ops.py:25')
LAYOUT_V1 = note('architecture', 'module layout',
                 'All operations are defined in calculator/ops.py and re-exported by the package __init__.py, which '
                 'holds no logic of its own.', 'calculator/__init__.py:2', 'calculator/ops.py:4')
LAYOUT_V6 = note('architecture', 'module layout',
                 'All operations live in calculator/ops.py; __init__.py only imports and re-exports them, with no '
                 'logic of its own.', 'calculator/__init__.py:2', 'calculator/ops.py:4')
API_V1 = note('architecture', 'public api',
              'The public API is exported from calculator/__init__.py: add, subtract, multiply, divide and percent_of, '
              'listed in __all__.', 'calculator/__init__.py:2', 'calculator/__init__.py:4')
API_V6 = note('architecture', 'public api',
              'The package re-exports add, subtract, multiply, divide and percent_of from .ops via __all__, which is '
              'the public surface.', 'calculator/__init__.py:2', 'calculator/__init__.py:4')
# The true contradiction (v1 against the rejected v3), here on one subject so the rule meets it.
DIVIDE_V1 = note('convention', 'input validation',
                 'Only divide() validates its input; add, subtract, multiply and percent_of perform no checks and let '
                 'Python arithmetic behave as it does.', 'calculator/ops.py:12', 'calculator/ops.py:4')
NONE_V3 = note('convention', 'input validation',
               "None of the operations validate their inputs; non-numeric arguments fail only through Python's own "
               'operator errors.', 'calculator/ops.py:10', 'calculator/ops.py:4')


def _refresh(kept: Sequence[Note], refreshed: Sequence[Note],
             check: Callable[[str], bool | None] | None = None) -> Pack:
    return reduce_package(CALC, list(refreshed), reduce_package(CALC, list(kept)), base=V1, check=check)


def _outcome(kept: Sequence[Note], refreshed: Sequence[Note],
             check: Callable[[str], bool | None] | None = None) -> tuple:
    """A refresh saying ``refreshed`` on ``kept``: the document's claims, the flags and the likely rewordings (each a
    refreshed claim's text beside its kept claim's), and the dropped claims."""
    pack = _refresh(kept, refreshed, check)
    return (set(pack.documents[kept[0].kind]), sorted((f.claim.claim, f.edit.claim) for f in pack.flagged),
            sorted((f.claim.claim, f.edit.claim) for f in pack.reworded), pack.dropped)


def _flagged(kept: Note, *refreshed: Note) -> tuple:
    """``_outcome``'s answer when the kept claim stays and each refreshed claim is flagged against it."""
    return {kept}, sorted((n.claim, kept.claim) for n in refreshed), [], ()


def _reworded(kept: Note, *refreshed: Note) -> tuple:
    """``_outcome``'s answer when the kept claim stays and each refreshed claim is listed as its rewording."""
    return {kept}, [], sorted((n.claim, kept.claim) for n in refreshed), ()


# --- the reduce


def test_each_of_the_b_checks_three_rewordings_is_listed_beside_its_kept_claim_never_flagged_never_applied() -> None:
    for kept, refreshed in ((PERCENT_V1, PERCENT_V6), (LAYOUT_V1, LAYOUT_V6), (API_V1, API_V6)):
        assert _outcome([kept], [refreshed]) == _reworded(kept, refreshed), kept.subject
    pack = _refresh([PERCENT_V1], [PERCENT_V6])
    assert [(f.claim, f.edit, f.since) for f in pack.reworded] == [(PERCENT_V6, PERCENT_V1, 1)]


def test_the_true_divide_contradiction_is_still_flagged_and_the_cited_claim_kept() -> None:
    assert _outcome([DIVIDE_V1], [NONE_V3]) == _flagged(DIVIDE_V1, NONE_V3)
    assert [f.since for f in _refresh([DIVIDE_V1], [NONE_V3]).flagged] == [1]


def test_a_contradiction_no_word_rule_can_read_is_listed_beside_the_kept_claim_never_replacing_it() -> None:
    # (the reason a rewording is never applied: these read as the same fact, and are not)
    reads = note('convention', 'config', 'load_config() reads settings from config.yaml.', 'calculator/config.py:3')
    writes = note('convention', 'config', 'load_config() writes settings to config.yaml.', 'calculator/config.py:9')
    assert _outcome([reads], [writes]) == _reworded(reads, writes)
    minutes = note('convention', 'sessions', 'Sessions expire after 30 minutes in auth.py.', 'calculator/auth.py:4')
    seconds = note('convention', 'sessions', 'Sessions expire after 30 seconds in auth.py.', 'calculator/auth.py:4')
    assert _outcome([minutes], [seconds]) == _reworded(minutes, seconds)


def test_a_plain_negation_of_a_cited_claim_is_flagged() -> None:
    kept = note('convention', 'retries', 'Uploads are retried.', 'calculator/upload.py:3')
    negated = note('convention', 'retries', 'Uploads are not retried.', 'calculator/upload.py:9')
    assert _outcome([kept], [negated]) == _flagged(kept, negated)


def test_an_opposing_claim_sharing_a_value_is_flagged_never_taken_for_a_rewording() -> None:
    # (voc-lead's 01:25: the opposition rules decide before the same-fact gate, so sharing divide() changes nothing)
    kept = note('convention', 'input validation', 'divide() validates its input.', 'calculator/ops.py:18')
    negated = note('convention', 'input validation', 'divide() does not validate its input.', 'calculator/ops.py:19')
    assert _outcome([kept], [negated]) == _flagged(kept, negated)


def test_a_changed_number_is_flagged_never_a_rewording() -> None:
    kept = note('convention', 'retries', 'MAX_RETRIES is 3 in retry.py.', 'calculator/retry.py:2')
    changed = note('convention', 'retries', 'MAX_RETRIES is 5 in retry.py.', 'calculator/retry.py:2')
    assert _outcome([kept], [changed]) == _flagged(kept, changed)


def test_a_claim_not_the_same_fact_as_the_kept_one_is_flagged() -> None:
    # (no opposition the rule can read, and nothing in common to show it is the same fact: flagged, as before)
    kept = note('convention', 'retries', 'Failed jobs are retried with a backoff.', 'calculator/jobs.py:3')
    other = note('convention', 'retries', 'Failed jobs are retried at once.', 'calculator/jobs.py:9')
    assert not opposes(other.claim, kept.claim)
    assert _outcome([kept], [other]) == _flagged(kept, other)


def test_a_rewording_beside_a_claim_that_is_no_rewording_leaves_the_subject_flagged() -> None:
    # (review round 3: one rewording never carries another claim past the flag)
    kept = note('convention', 'retries', 'Failed jobs are retried by retry_job() with a backoff.',
                'calculator/jobs.py:3')
    reworded = note('convention', 'retries', 'retry_job() retries failed jobs with a backoff.', 'calculator/jobs.py:4')
    other = note('convention', 'retries', 'Failed jobs are retried at once.', 'calculator/jobs.py:9')
    assert _outcome([kept], [reworded]) == _reworded(kept, reworded)
    assert _outcome([kept], [reworded, other]) == _flagged(kept, reworded, other)


def test_a_kept_claim_the_rewording_does_not_reword_stays_beside_it() -> None:
    # (review rounds 3 and 4: nothing is ever dropped for a rewording; one sharing only percent_of, or __init__.py
    # and one word, is simply not what it rewords)
    beside = note('convention', 'percent_of semantics', 'percent_of has no type checks of its own.',
                  'calculator/ops.py:26')
    assert _outcome([PERCENT_V1, beside], [PERCENT_V6]) == (
        {PERCENT_V1, beside}, [], [(PERCENT_V6.claim, PERCENT_V1.claim)], ())
    generated = note('architecture', 'module layout', '__init__.py is generated by the build.', 'calculator/build.py:1')
    assert _outcome([LAYOUT_V1, generated], [LAYOUT_V6]) == (
        {LAYOUT_V1, generated}, [], [(LAYOUT_V6.claim, LAYOUT_V1.claim)], ())


def test_a_rewording_with_no_live_citation_is_left_out_unlisted_and_a_live_one_is_listed() -> None:
    reworded = replace(LAYOUT_V6, citations=('calculator/__init__.py:9', 'calculator/ops.py:90'))
    gone = dict.fromkeys(reworded.citations, False)   # (v1's own citations: not known gone)
    assert _outcome([LAYOUT_V1], [reworded], gone.get) == ({LAYOUT_V1}, [], [], ())
    assert _outcome([LAYOUT_V1], [replace(LAYOUT_V6, citations=())]) == ({LAYOUT_V1}, [], [], ())
    sibling = note('architecture', 'module layout', 'All operations are defined in calculator/ops.py.',
                   'calculator/ops.py:99')
    assert _outcome([LAYOUT_V1], [LAYOUT_V6, sibling], {'calculator/ops.py:99': False}.get) == _reworded(
        LAYOUT_V1, LAYOUT_V6)


def test_a_rewording_said_by_two_map_tasks_is_listed_once_with_both_citations() -> None:
    again = replace(PERCENT_V6, citations=('calculator/ops.py:26',))
    pack = _refresh([PERCENT_V1], [PERCENT_V6, again])
    assert [(f.claim.claim, f.claim.citations) for f in pack.reworded] == [
        (PERCENT_V6.claim, (*PERCENT_V6.citations, 'calculator/ops.py:26'))]


def test_every_kinds_kept_citations_are_checked_before_any_refreshed_claims() -> None:
    # (review round 3: the check's read bounds go to the kept claims first, so a later kind's kept claim whose file is
    # gone is still known gone when an earlier kind's rewordings cite many files)
    asked: list[str] = []

    def check(citation: str) -> bool | None:
        asked.append(citation)
        return None

    layout = replace(LAYOUT_V6, citations=('calculator/ops.py:5',))
    _refresh([LAYOUT_V1, PERCENT_V1], [layout, PERCENT_V6], check)
    kept = {*LAYOUT_V1.citations, *PERCENT_V1.citations}
    first_refreshed = min(asked.index(c) for c in asked if c not in kept)
    assert all(asked.index(c) < first_refreshed for c in kept)


def test_a_rewording_of_a_persons_edit_is_still_flagged_against_it() -> None:
    # (edits are outside the rule: the edit is the person's word, and a flag there only asks them)
    edit = note('architecture', 'module layout', LAYOUT_V1.claim, author='admin-1')
    v1 = apply_edits(reduce_package(CALC, [LAYOUT_V1]), [Edit(edit, LAYOUT_V1.id)], rules=rules())
    pack = reduce_package(CALC, [LAYOUT_V6], v1, base=V1)
    assert ([(f.claim, f.edit) for f in pack.flagged], pack.reworded) == ([(LAYOUT_V6, edit)], ())
    assert pack.documents['architecture'] == (edit,)


# --- the section, pack.json and edits


def test_the_approver_sees_both_claims_and_how_to_take_the_new_wording_and_the_agents_read_neither() -> None:
    pack = _refresh([PERCENT_V1], [PERCENT_V6])
    review, agents = render(pack, 'convention'), render(pack, 'convention', review=False)
    section = review.split(REWORDED, 1)
    assert len(section) == 2
    assert REWORDED_HELP in section[1]
    assert 'its docstring gives the example' in section[1]   # (the rewording, escaped as Markdown)
    assert 'in other words: "percent\\_of(pct, value) returns value \\* pct / 100, so' in section[1]
    assert '`calculator/ops.py:23`' in review   # (the rewording's own citation, footnoted)
    assert (REWORDED in agents, 'its docstring gives the example' in agents, 'ops.py:23' in agents) == (
        False, False, False)
    assert agents == render(reduce_package(CALC, [PERCENT_V1]), 'convention', review=False)


def test_an_older_pack_json_reads_unchanged_and_a_new_one_keeps_its_rewordings() -> None:
    older = to_json(_refresh([DIVIDE_V1], [NONE_V3]))   # (no rewording: the bytes a version before 7.218.00 wrote)
    assert 'reworded' not in older
    assert (from_json(older).reworded, to_json(from_json(older))) == ((), older)
    pack = _refresh([PERCENT_V1], [PERCENT_V6])
    assert from_json(to_json(pack)).reworded == pack.reworded


def test_an_edit_taking_the_new_wording_settles_the_rewording() -> None:
    pack = _refresh([PERCENT_V1], [PERCENT_V6])
    taken = note('convention', 'percent_of semantics', PERCENT_V6.claim, author='admin-1')
    edited = apply_edits(pack, [Edit(taken, PERCENT_V1.id)], rules=rules())
    assert (edited.reworded, edited.documents['convention']) == ((), (taken,))
    # (the new wording added as an edit of its own, replacing nothing: the kept claim it rewords goes, never both)
    added = apply_edits(pack, [Edit(taken)], rules=rules())
    assert (added.reworded, added.documents['convention']) == ((), (taken,))


def test_a_refresh_that_learns_nothing_for_the_document_keeps_its_rewordings() -> None:
    pack = _refresh([PERCENT_V1], [PERCENT_V6])
    tests = Note('test-strategy', CALC, 'Tests sit beside the code.', ('calculator/test_ops.py:1',), 'tests')
    again = reduce_package(CALC, [tests], pack, base=Origin(2, 'b2' * 20))
    assert again.reworded == pack.reworded


# --- the opposition rules


def test_the_rewordings_oppose_nothing_either_way_and_the_divide_claims_oppose_each_other() -> None:
    for one, other in ((PERCENT_V6, PERCENT_V1), (LAYOUT_V6, LAYOUT_V1), (API_V6, API_V1)):
        assert (opposes(one.claim, other.claim), opposes(other.claim, one.claim)) == (False, False), one.subject
        assert (same_fact(one.claim, other.claim), same_fact(other.claim, one.claim)) == (True, True), one.subject
    assert (opposes(NONE_V3.claim, DIVIDE_V1.claim), opposes(DIVIDE_V1.claim, NONE_V3.claim)) == (True, True)
    assert opposes('None of the operations validate their inputs.', 'Only divide() validates its input.')


def test_a_polarity_that_differs_over_shared_words_opposes() -> None:
    assert opposes('Handlers never validate their input.', 'Each handler validates its input.')
    assert opposes("The cache isn't cleared on deploy.", 'The cache is cleared on deploy.')
    # (a short claim negated flips one word of the two it shares: still the opposite)
    assert opposes('Uploads are not retried.', 'Uploads are retried.')
    assert opposes('__init__.py holds no logic.', '__init__.py holds logic.')


def test_a_polarity_that_differs_without_shared_content_words_does_not_oppose() -> None:
    assert not opposes('The cache is never cleared.', 'Errors are logged as they happen.')
    # (one shared word is not enough to compare: another thing, said of differently)
    assert not opposes('Downloads are not retried.', 'Uploads are retried.')


def test_a_quantifier_of_another_class_on_the_same_word_opposes() -> None:
    assert opposes('Some routes have a test.', 'Every route has a test.')
    # (another word: "only" governs "imports", "all" governs "operations")
    assert not opposes('__init__.py only imports them.', 'All operations are in ops.py.')
    assert not opposes('All operations validate their inputs.', 'Only divide() validates its input.')


def test_a_listed_word_is_read_before_it_is_stemmed_and_a_curly_apostrophe_is_an_apostrophe() -> None:
    # ("always" was folded to "alway" and never read as a quantifier; "aren't" with a curly apostrophe was never read
    # as a negation)
    assert opposes('Failed jobs are sometimes retried.', 'Failed jobs are always retried.')
    assert opposes(f'Uploads aren{chr(0x2019)}t retried.', 'Uploads are retried.')
    assert opposes('Requests are sent without a token.', 'Requests are sent with a token.')


def test_another_value_on_the_same_anchor_opposes() -> None:
    assert opposes('Requests time out after 60 seconds.', 'Requests time out after 30 seconds.')
    assert opposes('Routes live in app/.', 'Routes live in src/routes.')
    assert opposes('Settings are read by read_settings().', 'Settings are read by load_config().')
    assert opposes('The project builds with Python 3.12.', 'The project builds with Python 3.11.')
    # (a CamelCase name is a code identifier: the exception divide() raises)
    assert opposes('divide() raises ZeroDivisionError when b == 0.', 'divide() raises ValueError when b == 0.')
    # (a value both name on the anchor is the same fact, whatever else is listed beside it)
    assert not opposes('Routes live in src/routes and src/pages.', 'Routes live in src/routes.')


def test_a_word_and_its_opposite_oppose_its_verb_forms_too() -> None:
    assert opposes('Caching is off by default.', 'Caching is on by default.')
    assert opposes('Validation runs after the write.', 'Validation runs before the write.')
    assert opposes('load_config() is optional.', 'load_config() is required.')
    assert opposes('ShardWriter disables compression for every batch.',
                   'ShardWriter enables compression for every batch.')
    assert opposes('The parser excludes comments.', 'The parser includes comments.')
    assert not opposes('The public API is listed in __all__.', 'The public functions are listed in __all__.')


def test_the_same_fact_needs_a_shared_value_two_shared_words_and_the_same_numbers() -> None:
    assert same_fact('load_config() is called lazily.', 'load_config() is called first.')
    assert not same_fact('Failed jobs are retried at once.', 'Failed jobs are retried with a backoff.')   # (no value)
    assert not same_fact('__init__.py is generated by the build.', LAYOUT_V1.claim)   # (one shared word)
    assert not same_fact('MAX_RETRIES is 5 in retry.py.', 'MAX_RETRIES is 3 in retry.py.')   # (another number)
