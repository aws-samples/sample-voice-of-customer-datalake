"""3h-M1 item 2 (``families_placed``): the six forms M1 found unplaced on a deployment are each a family of
``scripts/workspaces/migration_families.py``, its kind decided by its writer (docs/multi-workspace.md, "What moves: the
row families"):

- voc-agents ``AGENTSEED`` / ``AGENTSEED#…``: the seeded agents' markers, written once per scope (8.00.00: moved with
  ``agents`` into default's registry, so default seeds none of them again);
- voc-agents ``PLAN#…`` / ``PLANCAP#…``: a plan's rows and its approver's cap, keyed alike in every scope
  (shared/plans_store.py; a workspace's plan names its workspace on its META only): kept, a person's, every row;
- voc-aggregates ``USERFLAGS#…``: a person's flags, keyed alike in every scope (shared/user_flags.py,
  shared/ai_mode.py): kept, a person's;
- voc-participants ``SETTINGS``: the engagement settings and the board audience (which may list addresses), a
  workspace kind with no workspace form yet (shared/participants_settings.py): a blocker, named, personal."""
from __future__ import annotations

import pytest

from shared.test.migrate_scripts import loaded_script
from shared.test.repo_paths import repo_root

_FAMILIES = repo_root() / 'scripts' / 'workspaces' / 'migration_families.py'
_WS = 'ws_01HZY5W2X3C4V5B6N7M8K9J0H1'


@pytest.fixture(scope='module')
def families():
    yield from loaded_script('migration_families', _FAMILIES, ('migration_families',))


def _placed(families, table: str, pk: str, sk: str = 'META', owners=None) -> tuple[str, str, bool] | None:
    form = families.classify(table, pk, sk, owners or {})
    return None if form is None else (form.family, form.kind, form.personal)


def test_an_engineering_seed_marker_moves_with_the_agents(families):
    """(8.00.00) A workspace seeds its engineering agents once each: default takes the deployment's markers, so an
    archived one is not seeded again. A claim that never settled keeps its claimer's sub (shared/agent_seed.py
    ``claimed_by``): personal."""
    assert _placed(families, 'voc-agents', 'AGENTSEED#bug-fixer') == ('agent_seed', families.MOVES, True)


def test_the_default_agents_seed_marker_moves_with_the_agents(families):
    """(8.00.00) A workspace seeds its own default agent once: default takes the deployment's marker."""
    assert _placed(families, 'voc-agents', 'AGENTSEED') == ('agent_seed', families.MOVES, True)


def test_a_plans_rows_are_kept_as_a_persons(families):
    assert _placed(families, 'voc-agents', 'PLAN#pl_1', 'STEP#s1') == ('plans', families.KEPT, True)


def test_an_approvers_plan_cap_is_kept_as_a_persons(families):
    assert _placed(families, 'voc-agents', 'PLANCAP#sub-ada') == ('plans', families.KEPT, True)


def test_a_workspaces_plan_is_counted_kept_with_the_others(families):
    """Its META names the workspace, its steps and events do not (shared/plans_store.py): every row of a plan is
    counted alike, kept where it is, never copied."""
    assert _placed(families, 'voc-agents', 'PLAN#pl_2', 'META', {'workspace_id': _WS}) == ('plans', families.KEPT, True)


def test_a_persons_flags_are_kept_as_theirs(families):
    assert _placed(families, 'voc-aggregates', 'USERFLAGS#sub-ada', 'config') == ('person_flags', families.KEPT, True)


def test_a_persons_way_of_working_is_kept_as_theirs(families):
    assert _placed(families, 'voc-aggregates', 'USERFLAGS#sub-ada', 'ai_mode') == ('person_flags', families.KEPT, True)


def test_the_participants_settings_move_and_the_boards_audience_is_rebuilt(families):
    """The engagement settings move (their workspace form since 7.448.00, working; M2's ``participant-settings``
    step); the boards' audience, derived from the boards and possibly listing addresses
    (shared/participants_settings.py ``emails``), is rebuilt in default from its own boards, never copied."""
    assert _placed(families, 'voc-participants', 'SETTINGS', 'engagement') == (
        'participant_settings', families.MOVES, True)
    assert _placed(families, 'voc-participants', 'SETTINGS', 'board_audience') == (
        'board_audience', families.REBUILT, True)
    # any other row of the partition: a blocker, refused by name until it is placed, never copied as the engagement's
    assert _placed(families, 'voc-participants', 'SETTINGS', 'something_new') == (
        'participant_settings_other', families.BLOCKER, True)
