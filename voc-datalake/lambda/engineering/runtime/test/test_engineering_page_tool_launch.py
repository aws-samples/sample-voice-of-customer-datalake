"""(8.00.00) A page reader's skill has its page's tool: every skill a flow can select for a task on a page shard
(``history/<n>``, ``pr_pages/<n>``, ``pr_files/<n>``) reads its page with that source's tool (runtime/outputs.py
``PAGE_TOOLS``). The templates every default and stored flow selects with ``@latest`` have it (the card, the compiled
bundle and the Kiro agent's config); a store version a person accepted before the tool existed (a pin, or the store's
current version) has not, and its launch on a page is refused, saying how to fix it, never a session that cannot read
its page (handler.py ``_check_page_tool``)."""
from __future__ import annotations

import json
from typing import Any

import pytest

from engineering.connectors.identity import DEFAULT_WORKSPACE as WORKSPACE
from engineering.orchestration.compile import load
from engineering.orchestration.schema import ROOT
from engineering.runtime import handler
from engineering.runtime.harness import page_tools
from engineering.runtime.harness.skills import SKILLS
from engineering.runtime.interface import RuntimeRefused
from engineering.runtime.outputs import PAGE_READERS, PAGE_TOOLS, missing_page_tool
from engineering.runtime.test.conftest import TABLE
from engineering.runtime.test.test_engineering_runtime_handler import LAUNCH, _session_row
from engineering.skills.templates import bundled

REVIEWER = 'pr-reviewer'
FILES = PAGE_TOOLS['pr_files']
REVIEW_LAUNCH = {**LAUNCH, 'agent_id': 'pr-reviewer-1', 'role': REVIEWER, 'shard': 'pr_files/1'}


def test_each_page_source_names_the_harness_tool_that_reads_it() -> None:
    assert {source: tool for tool, (source, _kind, _items) in page_tools.SOURCES.items()} == dict(PAGE_TOOLS)
    assert FILES == page_tools.PULL_REQUEST_FILES == 'read_pull_request_files'


@pytest.mark.parametrize(('role', 'shard', 'tools', 'missing'), [
    (REVIEWER, 'pr_files/1', ('read_file',), FILES),
    (REVIEWER, 'pr_files/1', ('read_file', FILES), ''),
    ('mapper', 'history/2', ('read_file',), 'read_history_page'),
    ('mapper', 'pr_pages/1', ('read_file',), 'read_pull_requests'),
    (REVIEWER, 'src/export', ('read_file',), ''),        # (a package shard: its files are read)
    (REVIEWER, '', ('read_file',), ''),                  # (no shard: the comment step)
    ('fixer', 'pr_files/1', ('read_file',), ''),         # (no reader of that source)
], ids=['reviewer-without', 'reviewer-with', 'mapper-history', 'mapper-pull-requests', 'package', 'no-shard',
        'not-a-reader'])
def test_a_task_on_a_page_needs_its_sources_tool(role: str, shard: str, tools: tuple[str, ...], missing: str) -> None:
    assert missing_page_tool(role, shard, tools) == missing


def test_every_page_readers_template_has_its_pages_tool_in_the_card_the_bundle_and_the_kiro_config() -> None:
    # (what @latest selects with no store version, in every default flow and every stored one: the role's template;
    # the compiled copies need `npm run orchestration:compile` after a card changes)
    cards, templates = load().cards, bundled()
    for source, roles in PAGE_READERS.items():
        tool = PAGE_TOOLS[source]
        for role in sorted(roles):
            assert tool in cards[role]['tools'], (role, tool)
            template = templates.skill(role)
            assert template is not None, (role, tool)
            assert tool in template.skill.tool_policy, (role, tool)
            assert tool in SKILLS[role].tool_policy, (role, tool)
            allowed = json.loads((ROOT / 'kiro-agents' / f'{role}.json').read_text(encoding='utf-8'))['allowedTools']
            assert f'@voc/{tool}' in allowed, (role, tool)


def _accepted_without(role: str, tool: str) -> str:
    """A shared store version of ``role``'s skill, a person's, accepted, whose tools lack ``tool``: its label."""
    from engineering.knowledge.store import Actor
    from engineering.skills.model import Reason
    from engineering.skills.model import Skill as StoredSkill
    from engineering.skills.store import SkillStore
    from shared.aws import get_dynamodb_client
    admin = Actor('admin-sub-1', 'person', admin=True)
    store = SkillStore(get_dynamodb_client(), TABLE)
    record = SKILLS[role].to_record()
    record['tool_policy'] = [name for name in record['tool_policy'] if name != tool]
    proposed = store.propose_version(WORKSPACE, '', role, StoredSkill.from_record(record).content, proposer=admin,
                                     reason=Reason(comment='accepted before the tool existed'),
                                     base=store.resolved(WORKSPACE, '', role))
    accepted = store.accept_version(WORKSPACE, '', role, proposed.version.version, admin).version
    return accepted.label


def test_a_reviewer_on_its_template_launches_on_its_page(wired: Any) -> None:
    assert wired is not None
    handler.lambda_handler(REVIEW_LAUNCH, None)
    assert _session_row('pr-reviewer-1')['skill_scope'] == 'template'


def test_a_store_version_without_the_pages_tool_is_refused_on_a_page_and_launches_off_one(wired: Any) -> None:
    assert wired is not None
    label = _accepted_without(REVIEWER, FILES)
    with pytest.raises(RuntimeRefused, match=f'{label} has no {FILES}') as refused:
        handler.lambda_handler(REVIEW_LAUNCH, None)
    assert 'accepts a version of the role\'s skill with it' in str(refused.value)
    assert handler._supervisor().sessions.get(LAUNCH['run_id'], 'pr-reviewer-1') is None
    # (the same version on a task that reads no page, the comment step: it runs, as before)
    handler.lambda_handler({**REVIEW_LAUNCH, 'agent_id': 'pr-reviewer-2', 'task_id': 'task-2', 'shard': ''}, None)
    assert _session_row('pr-reviewer-2')['skill_version'] == label
