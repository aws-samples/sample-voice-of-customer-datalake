"""The PR review flow's compatibility rule (8.00.00, docs/autonomous-engineering.md "The PR review flow").

Before 8.00.00 the PR review template (version 2) mapped by ``pr_pages``, meaning "the pages of one pull request",
and every flow saved from it keeps that map (a saved revision is never rewritten: D1). 8.00.00 builds that meaning as
``pr_files`` (the changed files of the pull request a run reviews, the template's version 3), while ``pr_pages`` is
the pages of the repository's pull requests (G248), which only a mapper reads. So the rule ``PR_PAGES_REVIEW``:

- a map step by ``pr_pages`` whose steps up to its reduce are all PR reviewer agent steps (``pr_pages_review_maps``:
  the PR reviewer reads no page of the repository's pull requests) is the template's original map;
- a flow holding one reviews a pull request (``engineering_agent_runs.reviews_pull_request``, beside a declared
  ``pull_request_ref`` input, which a copy saved before 7.52.00 does not have): its start names the pull request's
  number, as version 3's does;
- in a run started on a pull request (META's ``review``), the conductor reads such a map as ``pr_files`` of that pull
  request (``engineering/flow/conductor.py`` ``map_source``), says so in the coordinator's view of the step, and the
  board records the source it ran and this rule on the map's ``fan_out`` row (tenet 2: no silent change).

A ``pr_pages`` map with a mapper's step after it keeps its meaning, in every flow. The rule changes no flow that ran
before it: a ``pr_pages`` map with only PR reviewers after it always stopped at a person (its reviewers could not read
its pages), and no step after it could comment without a pull request recorded on the run.

Pure (no AWS): the agents API (a start's check), the web app's port (``frontend/src/pages/Agents/startRunRules.ts``
``reviewsPullRequest``, held to the same answers by ``frontend/src/test/reviewFlows.json``) and the conductor read it.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Mapping, Sequence
from typing import Any, Final

from shared.workflow_engineering import NODE_STOP_AT_PR, agent_role, step_nodes, step_params

#: The rule's name, as the conductor's view and the map's ``fan_out`` row name it.
PR_PAGES_REVIEW: Final = 'pr_pages_review'
#: The source such a map reads in a run started on a pull request.
PR_PAGES_REVIEW_SOURCE: Final = 'pr_files'
#: The map source the rule reads otherwise (G248: the pages of the repository's pull requests).
PR_PAGES: Final = 'pr_pages'
#: The one role whose steps make a ``pr_pages`` map the PR review flow's (``runtime/outputs.py``
#: ``PAGE_READERS['pr_files']``, held to it by a test).
REVIEW_ROLE: Final = 'pr-reviewer'
#: Why the conductor reads such a map as ``pr_files``, in the coordinator's view and on the map's record.
PR_PAGES_REVIEW_REASON: Final = (f'rule {PR_PAGES_REVIEW}: a map by {PR_PAGES} for the PR reviewer is the PR review '
                                 'flow saved before 8.00.00, whose map meant the pages of one pull request; in this '
                                 'run, started on a pull request, it reads that pull request\'s changed files '
                                 f'({PR_PAGES_REVIEW_SOURCE}); the saved flow is unchanged')
#: The steps a map's shards stop at (its reduce, or an end of the flow), as the conductor's regions stop.
_REGION_ENDS: Final = frozenset({'reduce', 'end', NODE_STOP_AT_PR})


def _forward(definition: Mapping[str, Any]) -> dict[str, list[str]]:
    """Each step's ids after it, from the definition's arrows (an arrow off its shape left out)."""
    edges = definition.get('edges')
    forward: dict[str, list[str]] = {}
    for edge in edges if isinstance(edges, list) else ():
        if isinstance(edge, Mapping) and isinstance(edge.get('source'), str) and isinstance(edge.get('target'), str):
            forward.setdefault(edge['source'], []).append(edge['target'])
    return forward


def _reviewers_only(map_id: str, nodes: Mapping[str, Mapping[str, Any]], forward: Mapping[str, Sequence[str]]) -> bool:
    """Whether the steps between map ``map_id`` and its reduce are all ``REVIEW_ROLE`` agent steps, and there is one."""
    seen: set[str] = set()
    queue = deque(forward.get(map_id, ()))
    while queue:
        step = queue.popleft()
        node = nodes.get(step)
        if step in seen or node is None or node.get('type') in _REGION_ENDS:
            continue
        seen.add(step)
        if agent_role(node.get('type'), step_params(node)) != REVIEW_ROLE:
            return False
        queue.extend(forward.get(step, ()))
    return bool(seen)


def pr_pages_review_maps(definition: Mapping[str, Any]) -> frozenset[str]:
    """The ids of the definition's map steps the rule ``PR_PAGES_REVIEW`` reads: by ``pr_pages``, with only PR
    reviewer agent steps up to their reduce (none: a flow whose ``pr_pages`` maps keep their meaning, or that has
    none)."""
    nodes = {node['id']: node for node in step_nodes(definition) if isinstance(node.get('id'), str)}
    forward = _forward(definition)
    return frozenset(node_id for node_id, node in nodes.items()
                     if node.get('type') == 'map' and step_params(node).get('shard_by') == PR_PAGES
                     and _reviewers_only(node_id, nodes, forward))
