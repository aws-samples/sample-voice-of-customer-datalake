"""The plan step's copy of the refusal before the flip (lambda/stream/src/plan-step/deployment-shared.ts): a plan's
``create_agent``, ``create_workflow`` and ``duplicate_workflow`` call the agents API without the workspace header, so
the server cannot refuse them and the plan step does, by the server's rule (api/workspaces_handler.py
``deployment_shared``). The copy's constants are held here to the server's flip, default slug and sentence, and its
read to its grant's attributes (LOCKSTEP); its rule is pinned by its own tests. It goes with the flip."""
from __future__ import annotations

import json
import re
from pathlib import Path

from shared import project_request_scope
from shared.project_request_scope import SHARED_UNTIL_SWITCHED
from shared.workspace_ids import DEFAULT_WORKSPACE_SLUG

PLAN_STEP_RULE = Path(__file__).resolve().parents[2] / 'stream/src/plan-step/deployment-shared.ts'
GRANTS = Path(__file__).resolve().parents[3] / 'lib/utils/workspace-resolution-grants.ts'


def _ts_constant(source: str, name: str) -> str:
    match = re.search(rf"^(?:export )?const {name}(?:: [\w<>]+)? = ([^;]+);", source, re.MULTILINE)
    assert match is not None, name
    return match.group(1)


def _attributes(source: str, name: str) -> list[str]:
    return re.findall(r"'([a-z_]+)'", _ts_constant(source, name))


def test_its_flip_is_the_servers():
    assert _ts_constant(PLAN_STEP_RULE.read_text('utf-8'), 'DEPLOYMENT_RESOLVED') == json.dumps(project_request_scope.RESOLVE)


def test_its_default_slug_is_the_servers():
    assert _ts_constant(PLAN_STEP_RULE.read_text('utf-8'), 'DEFAULT_WORKSPACE_SLUG') == f"'{DEFAULT_WORKSPACE_SLUG}'"


def test_its_sentence_is_the_servers():
    literal = _ts_constant(PLAN_STEP_RULE.read_text('utf-8'), 'SHARED_UNTIL_SWITCHED')
    assert ''.join(re.findall(r"'([^']*)'", literal)) == SHARED_UNTIL_SWITCHED


def test_its_read_is_exactly_what_its_grant_allows():
    read = _attributes(PLAN_STEP_RULE.read_text('utf-8'), 'SLUG_READ_ATTRIBUTES')
    assert read == _attributes(GRANTS.read_text('utf-8'), 'PLAN_STEP_SLUG_ATTRIBUTES') == ['pk', 'sk', 'slug']
