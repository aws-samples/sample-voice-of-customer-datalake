"""Property tests of the global MCP server's tool names and their routing (shared/mcp_global_tools.py).

A client calls a tool by the name it saw in tools/list. These check the routing over many names and argument
shapes, in words a person would use:

- Every name a client can see is one tool.
- A name from before 6.10.00 runs nothing since 8.00.00, and the old ``generate`` with ``step: revise`` is refused
  by ``projects_generate`` whatever else it carries.
- A name nobody has ever listed runs nothing, and neither does a name that is not text.

The fixed catalogue (names unique, the removed names' table, each declaration exact) is pinned by
test_mcp_global_tools_mutation.py; these are the generated-input rules only.
"""
from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from shared import mcp_global_tools as tools
from shared.test.property_settings import PROPERTY

LISTED_NAMES = sorted(tools.TOOLS_BY_NAME)
#: The names before 6.10.00 that 8.00.00 removed (docs/mcp.md → Removed in 8.00.00).
REMOVED_NAMES = sorted({
    'search_feedback', 'get_feedback', 'get_metrics', 'list_categories', 'list_dimensions', 'get_feedback_catalogue',
    'edit_feedback', 'search_memory', 'search_library', 'get_company_context', 'list_projects', 'get_project',
    'generate', 'get_job', 'get_document', 'create_document', 'update_document', 'list_agents', 'get_agent_run',
    'run_agent', 'search_feature_requests', 'write_feature_request', 'read_radar', 'get_prioritization',
    'score_prioritization',
})
ARGUMENT_KEYS = ['mark_addressed', 'title', 'project_id', 'content', 'document_id', 'limit', 'thread_ids']
ARGUMENT_VALUES = st.one_of(
    st.none(), st.booleans(), st.integers(min_value=-3, max_value=3), st.text(max_size=8),
    st.lists(st.integers(), max_size=2), st.sampled_from(['outline', 'draft']),
)
ARGUMENTS = st.dictionaries(st.sampled_from(ARGUMENT_KEYS), ARGUMENT_VALUES, max_size=6)


class TestEveryListedNameIsItsOwnTool:
    """Invariant: each name in tools/list is one tool, the one of that name."""

    @PROPERTY
    @given(name=st.sampled_from(LISTED_NAMES))
    def test_a_listed_name_is_that_tool(self, name: str) -> None:
        tool = tools.tool_named(name)
        assert tool is not None
        assert tool.name == name


class TestARemovedNameRunsNothing:
    """Invariant: no name from before 6.10.00 runs a tool since 8.00.00, and the old revise call's arguments are
    refused by the tool that took over ``generate``'s other steps."""

    @PROPERTY
    @given(old=st.sampled_from(REMOVED_NAMES))
    def test_a_removed_name_is_no_tool(self, old: str) -> None:
        assert tools.tool_named(old) is None

    @PROPERTY
    @given(arguments=ARGUMENTS)
    def test_projects_generate_refuses_the_old_revise_step_whatever_else_it_carries(self, arguments: dict) -> None:
        with pytest.raises(tools.InvalidToolArgument, match=r'^step must be one of: '):
            tools.TOOLS_BY_NAME['projects_generate'].build({**arguments, 'step': 'revise'}, 'proj_1')


class TestANameNobodyListedRunsNothing:
    """Invariant: a name that is not listed is no tool, and neither is a name that is not text at all."""

    @PROPERTY
    @given(name=st.text(max_size=24).filter(lambda s: s not in tools.TOOLS_BY_NAME))
    def test_an_unknown_text_name_is_no_tool(self, name: str) -> None:
        assert tools.tool_named(name) is None

    @PROPERTY
    @given(name=st.one_of(st.none(), st.integers(), st.lists(st.text(max_size=3), max_size=2),
                          st.dictionaries(st.text(max_size=3), st.integers(), max_size=1)))
    def test_a_name_that_is_not_text_is_no_tool(self, name: object) -> None:
        assert tools.tool_named(name) is None
