"""``npm run orchestration:run -- --flow bug-hunt-and-fix --repo <divide-floor-bug> --models fake --issue 1``: the
compiled Bug hunt and fix flow, end to end on the local fake runtime, on the sandbox's seeded bug. The scripted models
act out its known fix; the hunter's check and the gate's pytest run for real; every step's assertions are evaluated on
what it recorded."""
from __future__ import annotations

from engineering.orchestration import __main__ as cli
from engineering.orchestration import runner
from engineering.orchestration.schema import ROOT
from engineering.orchestration.test import local_fake

DIVIDE = ROOT / 'evals' / 'bug-hunt-and-fix' / 'cases' / 'divide-floor-bug' / 'repo'
DURATION = ROOT / 'evals' / 'feature' / 'cases' / 'duration-hours-feature' / 'repo'
PAGINATION = ROOT / 'evals' / 'pr-review' / 'cases' / 'pagination-review' / 'repo'


def test_the_local_world_reads_no_freeze_even_outside_the_tests_stub(tmp_path, monkeypatch) -> None:
    """(7.607.00) The CLI's fake run, with no conftest stubbing the migration freeze: its world has no voc-workspaces,
    so a freeze read there fails closed (the board's 503); the local world holds the freeze unset itself."""
    from shared import deployment_freeze
    monkeypatch.setattr(deployment_freeze, 'FREEZE', deployment_freeze.FreezeCache(
        lambda: True, read_mark=lambda: None, read_guard=lambda: 'ws_frozen'))
    with local_fake._wired(tmp_path):
        assert deployment_freeze.FREEZE.state().frozen is False
    assert deployment_freeze.FREEZE.state().frozen is True


def test_the_case_and_its_known_fix_give_the_scripts_their_file_line_and_fixed_text() -> None:
    case = local_fake.load_case(DIVIDE)
    assert (case.source, case.line) == ('calculator/ops.py', 20)
    assert '    return a / b\n' in case.fixed['calculator/ops.py']
    assert 'def test_divide_returns_a_float' in case.fixed['tests/test_ops.py']
    assert case.check[1:4] == ['-I', '-P', '-c']
    assert set(case.files) >= {'calculator/ops.py', 'tests/test_ops.py', 'pyproject.toml', 'requirements-dev.txt'}


def test_divide_floor_bug_runs_from_the_hunt_to_its_pull_request_with_every_steps_assertions() -> None:
    lines: list[str] = []
    code = cli.main(['run', '--flow', 'bug-hunt-and-fix', '--repo', str(DIVIDE), '--models', 'fake', '--issue', '1'],
                    lines.append)
    text = '\n'.join(lines)
    for step in ('hunt', 'check', 'board', 'gate', 'commit', 'pr_author'):
        assert f'step {step}: done' in lines, text
    # (7.608.00: tasks.posted no longer: the coordinator posts the approved plan's fixes)
    for check in ('findings.cite_evidence', 'patch.submitted', 'patch.touches_tests',
                  'patch.no_ci_changes', 'review.no_blocking', 'gate.pack_checks_ran', 'gate.passed',
                  'push.tree_is_judged_tree', 'pr.opened', 'pr.links_issue'):
        assert f'    assert {check}: pass' in text, text
    # The gate runner's run_gate ran the python pack's pytest for real on the judged tree (the fix and its test), and
    # it passed.
    assert '    gate check py.test@.: pytest: pass' in lines, text
    assert ('flow: start done, hunt done, check done, board done, gate done, commit done, human skipped, '
            'pr_author done, pr done') in text
    # (7.608.00) The plan reviewer judged the hunter's plan, by its own review, before the fix was launched.
    assert '    the plan reviewer judged the hunter\'s plan plan-001.json: approve' in lines, text
    # (7.54.00) The coordinator waited for each agent it launched, as a model must: the agent's task.done went
    # through the inbox router and the delivery function into the conductor's inbox, and ended the wait.
    agents = ('hunter-2', 'plan-reviewer-3', 'fixer-4', 'commit-reviewer-5', 'gate-runner-6', 'final-go-7',
              'committer-8', 'pr-author-9')
    assert [line for line in lines if line.startswith('  coordinator-1 waited for ')] == [
        f'  coordinator-1 waited for {agent}: news (task.done)' for agent in agents], text
    # (7.54.00) The commit reviewer read the fixer's submitted patch, and its checkout holds the fixed file.
    assert any(line.startswith('    the commit reviewer read the submitted patch task-3-') and line.endswith(
        '(1 page(s)); its checkout has the fixed calculator/ops.py: yes') for line in lines), text
    assert len([line for line in lines if line.startswith('    assert ') and line.split(': ', 1)[1].startswith(
        'pass')]) == 11, text
    # The flow asks for a pull request ready for review, and the broker opened it so.
    assert '    assert pr.state_as_flow: pass (1 of 1 pull requests opened ready for review)' in lines, text
    assert code == 0, text
    assert lines[-1] == 'result: reached its pull request; every blocking assertion passed'


def test_a_review_that_cannot_read_its_patch_holds_the_board_at_a_person_and_fails_review_no_blocking() -> None:
    # (7.54.00: the first live run's commit reviewer could not read the fixer's patch, reviewed the unchanged files,
    # wrote nothing, and its board step passed on zero findings, 01M7QXJN02WSFMG92VWWZ00NKB)
    lines: list[str] = []
    code = local_fake.run_flow(runner._flow('bug-hunt-and-fix', ROOT), DIVIDE.resolve(), out=lines.append,
                               unreadable_review=True)
    text = '\n'.join(lines)
    assert code == 1, text
    assert ("    the commit reviewer's read_patch: read_patch refused: the submitted patch task-9-00000000.diff could "
            'not be read (NoSuchKey): write_review could_not_review, saying so') in lines, text
    assert '  coordinator-1 waited for commit-reviewer-5: news (task.needs_human)' in lines, text
    assert '    the board is blocked: a task on the board ended without being done: a person decides' in lines, text
    assert 'step board: blocked' in lines, text
    assert ('    assert review.no_blocking: FAIL (the commit-reviewer could not review 1 of 1 change(s): the submitted '
            'patch could not be read)') in lines, text
    assert 'gate-runner' not in text, text
    assert lines[-1] == ('result: did not reach its pull request; 1 blocking assertion(s) failed: '
                         'board: review.no_blocking'), text


def test_the_feature_case_runs_its_plan_check_and_board_then_stops_at_a_gate_that_planned_no_check() -> None:
    """(7.608.00 E) The compiled Feature flow on its eval case, on the local fake runtime: the understander, the
    coordinator's plan and its plan check, the builder's change with the case's acceptance tests run for real, the
    commit reviewer's approval; then the gate, whose packs plan no check for a plain JavaScript repository, so its
    record says STOPPED and the run waits at a person, as a real run of the case would. Its board's
    patch.touches_tests fails: the case's acceptance tests are given and protected, so the change touches none. Both
    are the owner's open questions (a gate for JavaScript, or a TypeScript fixture; the assertion on a case whose
    tests are given): this test changes with their answer, never a regression."""
    lines: list[str] = []
    code = cli.main(['run', '--flow', 'feature', '--repo', str(DURATION), '--models', 'fake'], lines.append)
    text = '\n'.join(lines)
    for step in ('understand', 'plan', 'check', 'board'):
        assert f'step {step}: done' in lines, text
    assert "    the plan reviewer judged the coordinator's plan plan-001.json: approve" in lines, text
    # (the plan the coordinator read is the approved one, the coordinator's own plan-001, its tasks then posted)
    assert '    the coordinator read the approved plan, coordinator-1\'s, and posted its task' in lines, text
    # (the count as either node --test default reporter prints it, TAP's or spec's: the node on PATH decides)
    assert any(line.startswith('    the builder ran node --test in the node image: exit code 0')
               and line.endswith(('# pass 5', '\N{INFORMATION SOURCE} pass 5')) for line in lines), text
    assert '    assert patch.touches_tests: FAIL (0 of 1 patches change a test)' in lines, text
    assert ('    the gate record: STOPPED (nothing_checked: the packs planned no check for the repository, so nothing '
            'judged the code); packs none') in lines, text
    assert 'step gate: blocked' in lines, text
    assert any(line.startswith('flow: start done, understand done, plan done, check done, board done, gate blocked')
               and line.endswith('at a person at gate: a task of the gate ended without being done: a person decides')
               for line in lines), text
    agents = ('understander-2', 'plan-reviewer-3', 'builder-4', 'commit-reviewer-5')
    assert [line for line in lines if line.startswith('  coordinator-1 waited for ')] == [
        *(f'  coordinator-1 waited for {agent}: news (task.done)' for agent in agents),
        '  coordinator-1 waited for gate-runner-6: news (task.needs_human)'], text
    assert (code, lines[-1]) == (1, ('result: did not reach its pull request; 3 blocking assertion(s) failed: board: '
                                     'patch.touches_tests, gate: gate.pack_checks_ran, gate: gate.passed')), text


def test_the_pr_review_case_stops_at_its_map_then_reviews_but_cannot_comment_on_a_pull_request_it_has_none_of() -> None:
    """(7.608.00 E2) The compiled PR review flow on its eval case, on the local fake runtime: its map stops at a person
    (8.00.00, G248: pr_pages is a shard source now, but its pages are read by the mapper alone, and the step after the
    map is the pr-reviewer's); after their Resume a new coordinator runs the comment step, whose
    pr-reviewer reads the change and writes the case's three known findings (their round trip through the record
    judged by the benchmark's own rule), then asks
    to comment on the run's pull request: the broker refuses, since a run carries no pull request yet (its start takes
    none, and the broker's run record has none), so review.commented fails though the flow reaches its end. That gap
    is the owner's open question: this test changes with its answer, never a regression."""
    lines: list[str] = []
    code = cli.main(['run', '--flow', 'pr-review', '--repo', str(PAGINATION), '--models', 'fake'], lines.append)
    text = '\n'.join(lines)
    assert ('step map: stopped: a map by pr_pages gives each shard a page, which only a mapper task reads, and step '
            'review after it is not one: a person decides') in lines, text
    assert '    the run is needs_human at flow:map; a person resumes it' in lines, text
    assert '  coordinator-2 waited for pr-reviewer-3: news (task.done)' in lines, text
    assert ("    the recorded findings, by the benchmark's rule: pass (every expected finding reported (3), 0 "
            "other(s))") in lines, text
    assert ("    the PR reviewer's comment: post_comment refused: the broker refused (403): An agent comments only on "
            "its own run's pull request.") in lines, text
    assert '    assert review.commented: FAIL (0 review comment(s) on the pull request)' in lines, text
    assert 'flow: start done, map passed, review not_yet_run, reduce done, comment done, end done' in lines, text
    assert (code, lines[-1]) == (1, 'result: reached its end; 1 blocking assertion(s) failed: comment: review.commented')


def test_a_stored_7_47_pr_review_runs_its_memory_step_unchanged_and_its_reviewer_recalls_what_it_recalled() -> None:
    """(8.00.00) The PR review flow as 7.47.00 shipped it (a stored flow, never edited): its memory step (a read of the
    repository's memory) runs as the coordinator first reads the flow, then the flow goes on as the template's does,
    and the comment step's pr-reviewer has the recalled memory in its brief, fenced as data."""
    from engineering.flow.test.fixtures import STORED_7_47
    remembered = 'The export paginates from page one and counts sizes in kibibytes.'
    flow = {'template_id': 'pr-review', 'version': 1, 'definition': STORED_7_47['pr-review']}
    lines: list[str] = []
    code = local_fake.run_pr_review(flow, PAGINATION.resolve(), out=lines.append, remember=[remembered])
    text = '\n'.join(lines)
    [recalled] = [line for line in lines if line.startswith('    the memory step: ')]
    assert recalled.startswith('    the memory step: recalled 1 agent memory and 0 company memories; company memory '
                               'not recalled: no memory API is wired to this runtime (agent memories: amem_'), text
    assert ('flow: start done, memory done, map passed, review not_yet_run, reduce done, comment done, end done'
            in lines), text
    assert (code, lines[-1]) == (1, 'result: reached its end; 1 blocking assertion(s) failed: comment: review.commented')
    assert "    the PR reviewer's brief holds the recalled memory: yes" in lines, text


def test_a_stored_7_47_understand_runs_its_remember_the_repository_step_and_saves_the_repositorys_memory() -> None:
    """(8.00.00, the owner's decision of 2026-12-26) The Understand flow as 7.47.00 shipped it (a stored flow, never
    edited): the mapper's notes on its package, then its "Remember the repository" step (a memory write of scope
    repo), which the platform runs as the coordinator reads the flow: the repository's memory saved by topic, the
    step's record naming each memory by id and version, and the run then waits at its approval, at a person."""
    from engineering.flow.test.fixtures import STORED_7_47
    from engineering.orchestration.test.local_understand import run_understand
    flow = {'template_id': 'understand-repository', 'version': 1, 'definition': STORED_7_47['understand-repository']}
    lines: list[str] = []
    code = run_understand(flow, DIVIDE.resolve(), out=lines.append)
    text = '\n'.join(lines)
    [saved] = [line for line in lines if line.startswith('    the memory step: ')]
    assert saved.startswith('    the memory step: saved 3 repository memories (3 created) (memories: amem_'), text
    remembered = {line.removeprefix("    the repository's memory: ") for line in lines
                  if line.startswith("    the repository's memory: ")}
    assert remembered == {'packages: 1 package mapped: calculator.',
                          'conventions: calculator: Every operation takes and returns floats, with type hints.',
                          'layout: calculator: The four operations and the percentage helper live in calculator/ops.py.'
                          }, text
    [flow_line] = [line for line in lines if line.startswith('flow: ')]
    assert 'mapper done, reduce done, understander done, memory done' in flow_line, text
    assert code == 1 and lines[-1] == 'result: did not reach its end; every blocking assertion passed', text
