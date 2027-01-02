"""The agents' persona panel consults its personas in parallel in the run's workspace (8.00.00): every consultation
runs in a copy of the node's context (shared/concurrency.py ``ordered_map``), so its model call reads that
workspace's picks and is counted to it. A bare thread pool would start each worker in an empty context."""
from __future__ import annotations

import json
from unittest.mock import patch

from agents import artifacts
from agents.nodes.base import Node, NodeContext
from agents.persona_panel import handler as panel
from shared import usage_meter
from shared.test.attribution_recorder import AttributionRecorder

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
AGENT = {'agent_id': 'ag_1', 'owner_sub': 'o'}
PERSONAS = [{'persona_id': f'p{n}', 'name': f'Persona {n}'} for n in range(1, 5)]


def _ctx() -> NodeContext:
    run = {'run_id': 'ar_1', 'context': {'project_id': 'proj', 'documents': {'prfaq': 'doc_1'}}}
    node = Node(id='review_1', type='persona_review', title='Review', instructions='', role='persona', params={})
    return NodeContext(agent=AGENT, run=run, node=node, envelope='Review this', claims={'sub': 'agent:ag_1'})


def test_each_persona_consultation_is_counted_to_the_runs_workspace():
    seen = AttributionRecorder()
    verdict = json.dumps({'score': 5, 'objections': [], 'blocking': False, 'would_use': True})

    with (patch.object(artifacts, 'load_text', return_value=('prfaq', '# prfaq content')),
          patch.object(artifacts, 'personas_of', return_value=('Checkout', PERSONAS)),
          patch.object(panel.llm, 'reserve'), patch.object(panel.llm, 'invoke', side_effect=seen.answering(verdict)),
          usage_meter.attributed(WS)):
        panel.review(_ctx())

    assert seen.attributions == [WS] * len(PERSONAS)
