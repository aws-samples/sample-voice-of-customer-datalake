"""(7.607.00 part C) The roles' rules as they ship: each rule's sentence in the bundle the Lambdas serve (as their
reader, ``shared/engineering_templates.bundle_file``, finds it), the templates' bundle and the compiled Kiro agents'
prompts, so none is dropped unseen from a SKILL.md, ``_shared/PLATFORM_RULES.md`` or the compile. One test per rule."""
from __future__ import annotations

import json
from functools import cache
from pathlib import Path

from engineering.runtime.interface import CODE_ROLES
from shared import engineering_templates

ROOT = Path(__file__).resolve().parents[4]
TEMPLATES = ROOT / 'templates' / 'orchestration'


@cache
def _bundles() -> tuple[dict, ...]:
    return tuple(json.loads(path.read_text()) for path in (engineering_templates.bundle_file(),
                                                           TEMPLATES / 'bundle.json'))


def _shipped(role: str) -> list[str]:
    """``role``'s instructions in each bundle, and its compiled Kiro agent's prompt (each one line per paragraph's
    words, so a sentence wrapped across lines reads whole)."""
    texts = [next(agent['skill']['instructions'] for agent in bundle['agents'] if agent['id'] == role)
             for bundle in _bundles()]
    texts.append(json.loads((TEMPLATES / 'kiro-agents' / f'{role}.json').read_text())['prompt'])
    return [' '.join(text.split()) for text in texts]


def _platform() -> list[str]:
    """The platform rules in each bundle and in every compiled Kiro agent's prompt (each carries them)."""
    texts = [bundle['platform_rules']['text'] for bundle in _bundles()]
    prompts = sorted((TEMPLATES / 'kiro-agents').glob('*.json'))
    assert prompts
    texts += [json.loads(path.read_text())['prompt'] for path in prompts]
    return [' '.join(text.split()) for text in texts]


def test_the_coordinators_tasks_each_name_an_objective_files_a_test_and_bounds():
    for text in _shipped('coordinator'):
        assert ('Every build or fix task you post names, in its instructions: - its objective: what it must achieve, in '
                'a sentence a person could check; - the files or areas it covers; - its acceptance test: the test or the '
                'command that shows it is done; - what is out of bounds: what it must not change.') in text


def test_the_coordinator_posts_a_bounded_number_of_tasks_and_never_two_on_one_file():
    for text in _shipped('coordinator'):
        assert ('How many tasks: one for a change to one file; two to five for a change across files; more only for '
                'packages that do not depend on each other; never more than the board takes (it refuses past the run\'s '
                'task cap). Two tasks never edit the same file: put such work in one task.') in text


def test_the_coordinator_posts_no_new_work_to_round_off_a_done_run():
    for text in _shipped('coordinator'):
        assert '### Finishing work Post no new work to round off a run that is done.' in text


def test_the_coordinator_has_each_plan_written_before_its_review_and_posts_the_approved_plans_tasks_alone():
    """(7.608.00 B3) The coordinator's rules at a plan check."""
    for text in _shipped('coordinator'):
        assert ('When you are its planner, write the plan with `write_plan` before you record your plan step done: '
                'every requirement of the issue or the PRD, and the tasks under the task rules above, each naming the '
                'requirements it covers.') in text
        assert ("When it asks for changes, have the plan written again, answering each of its findings, before you post "
                "the plan reviewer's task again: write it yourself for your own plan, or post a hunter task at the "
                "check with the reviewer's findings for the hunter's.") in text
        assert ('Once the check passes, read the approved plan with `read_plan` and post one task on the board for '
                "each of its tasks, with that task's objective, files, acceptance test and bounds; post no other build "
                'or fix task.') in text


def test_the_hunter_writes_its_fixes_as_the_plan_posts_none_and_answers_the_reviewers_findings():
    """(7.608.00 B3) The hunter's rules at a plan check after its step."""
    for text in _shipped('hunter'):
        assert ('Write them with `write_plan` in place of `post_subtask`: one requirement per confirmed bug, and one '
                "fix task for each, under the task rules above. Post no fix task: the coordinator posts the approved "
                "plan's.") in text
        assert ("A task at the check gives you the plan reviewer's findings: write the plan again with `write_plan`, "
                'answering each of them.') in text


def test_the_hunters_fix_tasks_each_name_one_bug_its_place_a_test_and_bounds():
    for text in _shipped('hunter'):
        assert ('Every fix task you post names: - its objective: the one bug it fixes, in a sentence a person could '
                'check; - the file and line it covers; - its acceptance test: the test or the command that shows the bug, '
                'which passes once it is fixed; - what is out of bounds: the code around the bug that the fix must not '
                'change.') in text


def test_the_hunter_at_the_task_cap_posts_the_most_severe_and_names_the_rest():
    for text in _shipped('hunter'):
        assert ('The board refuses tasks past the run\'s task cap: when the confirmed bugs are more than it takes, post '
                'the most severe first and name the rest, with their findings, in your finish.') in text
        assert '### Finishing work Your finish names each task you posted.' in text


def test_the_builder_writes_the_acceptance_tests_first_and_sees_them_fail():
    for text in _shipped('builder'):
        assert ('Write the acceptance tests first, with `write_file`: one for every acceptance criterion your part '
                'covers.') in text
        assert ('`run` the new tests and see each fail on the code as it is. A test that passes already tests nothing '
                'new: write it again once; if it still passes, the criterion holds already (When to stop).') in text


def test_the_builder_stops_without_submitting_when_every_criterion_holds_already():
    for text in _shipped('builder'):
        assert ('- Every criterion your part covers holds already (each acceptance test passes before any change): '
                '`finish` and say so, with no `submit_work`.') in text


def test_the_fixer_writes_a_failing_test_first_and_never_changes_a_test_to_pass():
    for text in _shipped('fixer'):
        assert 'Write a test that fails on the bug as it is, with `write_file`' in text
        assert ('A test that passes already does not show it: write it again once; if the bug still does not show, '
                'stop (When to stop).') in text
        assert 'Fix what you broke; never change a test to make it pass.' in text


def test_the_commit_reviewer_blocks_a_secret_or_customer_text():
    for text in _shipped('commit-reviewer'):
        assert ('- A secret or customer text in the change (a key, a token, a customer\'s words, in code, a fixture or a '
                'message) is blocking, whatever its tests say.') in text


def test_the_commit_reviewer_reviews_against_the_task_and_writes_every_issue():
    for text in _shipped('commit-reviewer'):
        assert ('Review against the task (a requirement not built, an acceptance test missing or one that cannot fail), '
                'and skip style the guide does not make.') in text
        assert ('- Write every issue you find as a finding, the small and the uncertain ones too: its severity marks a '
                'small one and its evidence says how sure you are.') in text


def test_the_pr_reviewer_blocks_a_secret_and_reviews_against_its_task_not_the_prs_description():
    for text in _shipped('pr-reviewer'):
        assert ('- A secret or customer text in the change (a key, a token, a customer\'s words, in code, a fixture or a '
                'message) is blocking.') in text
        assert ('- Review against your task (the change it names, and the tenets and the review guide it carries), never '
                'against the pull request\'s own description of itself, and skip style the review guide does not make.'
                ) in text
        assert '- Write every issue you find with `write_findings`, the small and the uncertain ones too' in text


def test_the_final_go_cites_the_gates_commands_and_the_findings_by_place():
    for text in _shipped('final-go'):
        assert ('- Your reasons cite the gate\'s evidence: each check\'s command and how it ended, as the gate runner\'s '
                'record has them, and the open or closed findings by their file and line.') in text
        assert 'Read the reviewers\' findings, every round\'s: none blocking may be open' in text


def test_the_retry_exception_covers_only_the_boards_safe_calls_and_never_a_broker_write():
    for text in _platform():
        assert ('A refusal from the board or the broker is an answer, never something to work around, with one exception '
                'that needs no approval: a refusal or a lost answer that says to try again (the board could not be read, '
                'it is busy) may be tried again as it was, for the board\'s reads, posts, claims and moves, which are '
                'safe to repeat.') in text
        assert ('After a lost answer to `relay_steering` or `set_direction`, read the board first instead (the first may '
                'have landed). Nothing else is retried to get past a refusal, and never a call to the broker that '
                'writes.') in text


def test_the_fixer_and_the_builder_prefer_edit_file_for_a_small_change():
    # (8.00.00: an exact-replacement edit costs the change, not the whole file, in output tokens)
    for text in _shipped('fixer'):
        assert ('Make the smallest change that corrects the bug, with `edit_file` (exact text replaced: prefer it for a '
                'small change; `write_file` for a new file)') in text
    for text in _shipped('builder'):
        assert ('Build with `write_file` (a new file) and `edit_file` (exact text replaced: prefer it for a small change '
                'to a file) until they pass') in text


def test_every_role_that_reads_files_is_told_read_file_reads_in_pages():
    # (8.00.00: read_file's offset and limit; the code roles also read a long command output's file the same way)
    pages = ('A long file a page at a time: `read_file` takes `offset` (the first line) and `limit`, and a page that '
             'stops early names the offset to read on from')
    output = 'A long command output shows its head and tail: read all of it in the file its `run` result names'
    for role in ('builder', 'commit-reviewer', 'committer', 'coordinator', 'final-go', 'fixer', 'gate-runner', 'hunter',
                 'mapper', 'plan-reviewer', 'pr-author', 'pr-reviewer', 'understander'):
        for text in _shipped(role):
            assert pages in text, role
            assert (output in text) == (role in CODE_ROLES), role
