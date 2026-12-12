"""The plan step's copy of the refusal before the flip (lambda/stream/src/plan-step/deployment-shared.ts, its rule
and read in assistant/session/workspace-sharing.ts since 7.272.00, which the chat run reads too): a plan's
``create_agent``, ``create_workflow`` and ``duplicate_workflow`` call the agents API without the workspace header, so
the server cannot refuse them and the plan step does, by the server's rule (api/workspaces_handler.py
``deployment_shared``). The copy's constants are held here to the server's flip, default slug and sentence, and its
read to its grant's attributes (LOCKSTEP); its rule is pinned by its own tests. It goes with the flip."""
from __future__ import annotations

import json
import re
from pathlib import Path

from shared import deployment_freeze, project_request_scope
from shared.project_request_scope import (
    SHARED_IN_EVERY_WORKSPACE,
    SHARED_IN_EVERY_WORKSPACE_MOVED,
    SHARED_MOVED_ASK_ADMINISTRATOR,
    SHARED_UNTIL_SWITCHED,
    SHARED_UNTIL_SWITCHED_MOVED,
)
from shared.workspace_ids import DEFAULT_WORKSPACE_SLUG

# The rule and its read live in assistant/session/workspace-sharing.ts since 7.272.00 (the plan step and the chat run
# read one copy).
PLAN_STEP_RULE = Path(__file__).resolve().parents[2] / 'stream/src/assistant/session/workspace-sharing.ts'
GRANTS = Path(__file__).resolve().parents[3] / 'lib/utils/workspace-resolution-grants.ts'
# The stream's reader of the freeze and the move (slice D: its 409 after the move).
STREAM_FREEZE = Path(__file__).resolve().parents[2] / 'stream/src/assistant/runtime/deployment-freeze.ts'


def _ts_constant(source: str, name: str) -> str:
    match = re.search(rf"^(?:export )?const {name}(?:: [\w<>]+)? = ([^;]+);", source, re.MULTILINE)
    assert match is not None, name
    return match.group(1)


def _text(source: str, name: str) -> str:
    """A TS string constant's text, its pieces joined (single- or double-quoted: a sentence with an apostrophe)."""
    return ''.join(single or double for single, double in re.findall(r"'([^']*)'|\"([^\"]*)\"",
                                                                      _ts_constant(source, name)))


def _attributes(source: str, name: str) -> list[str]:
    return re.findall(r"'([a-z_]+)'", _ts_constant(source, name))


def test_its_flip_is_the_servers():
    # (3h-S12a-1: the automations are a shared store, so the copy follows the shared stores' flag, never the projects'
    # switch)
    rule = PLAN_STEP_RULE.read_text('utf-8')
    assert _ts_constant(rule, 'DEPLOYMENT_RESOLVED') == json.dumps(project_request_scope.SHARED_STORES_SPLIT)


def test_its_projects_switch_is_the_servers():
    # (3h-S12a-1: the stream reads the deployment's switch as the server does, the same variable and its one value)
    # (the variable and value written out, so the check does not stop on the names before its assertion)
    expected = "process.env['PROJECTS_RESOLVE'] === 'true'"
    assert (getattr(project_request_scope, 'RESOLVE_ENV', None), getattr(project_request_scope, 'RESOLVE_ON', None)) == (
        'PROJECTS_RESOLVE', 'true')
    assert _ts_constant(PLAN_STEP_RULE.read_text('utf-8'), 'PROJECTS_RESOLVED') == expected


def test_its_default_slug_is_the_servers():
    assert _ts_constant(PLAN_STEP_RULE.read_text('utf-8'), 'DEFAULT_WORKSPACE_SLUG') == f"'{DEFAULT_WORKSPACE_SLUG}'"


def test_its_sentence_is_the_servers():
    literal = _ts_constant(PLAN_STEP_RULE.read_text('utf-8'), 'SHARED_UNTIL_SWITCHED')
    assert ''.join(re.findall(r"'([^']*)'", literal)) == SHARED_UNTIL_SWITCHED


def test_its_switch_on_sentence_is_the_servers():
    literal = _ts_constant(PLAN_STEP_RULE.read_text('utf-8'), 'SHARED_IN_EVERY_WORKSPACE')
    assert ''.join(re.findall(r"'([^']*)'", literal)) == SHARED_IN_EVERY_WORKSPACE


def test_its_read_is_exactly_what_its_grant_allows():
    read = _attributes(PLAN_STEP_RULE.read_text('utf-8'), 'SLUG_READ_ATTRIBUTES')
    assert read == _attributes(GRANTS.read_text('utf-8'), 'WORKSPACE_SLUG_ATTRIBUTES') == ['pk', 'sk', 'slug']


def test_its_moved_sentences_are_the_servers():
    """The route split, slice D: after the move into default the server refuses by sentences that point to default or
    ask an administrator (project_request_scope.py ``_refusal_sentence``); the stream says them, word for word."""
    rule = PLAN_STEP_RULE.read_text('utf-8')
    assert [_text(rule, name) for name in ('SHARED_UNTIL_SWITCHED_MOVED', 'SHARED_IN_EVERY_WORKSPACE_MOVED',
                                           'SHARED_MOVED_ASK_ADMINISTRATOR')] == [
        SHARED_UNTIL_SWITCHED_MOVED, SHARED_IN_EVERY_WORKSPACE_MOVED, SHARED_MOVED_ASK_ADMINISTRATOR]


def test_the_streams_answer_after_the_move_is_the_servers():
    """A chat run naming no workspace after the move answers the server's 409 (deployment_freeze.py
    ``WorkspaceRequired``): its code and its sentence."""
    source = STREAM_FREEZE.read_text('utf-8')
    assert (_text(source, 'WORKSPACE_REQUIRED_CODE'), _text(source, 'WORKSPACE_REQUIRED_MESSAGE')) == (
        deployment_freeze.WORKSPACE_REQUIRED_CODE, deployment_freeze.WORKSPACE_REQUIRED_MESSAGE)

