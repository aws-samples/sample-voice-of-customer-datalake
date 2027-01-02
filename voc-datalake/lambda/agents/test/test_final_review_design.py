"""The final review can judge the prototype's design (8.00.00).

Live, three runs failed "the prototype follows the company design system" with "the design system cannot be checked
from text alone": the reviewer read the prototype's visible text only. It now reads the prototype's HTML source with its
CSS (``artifacts.design_source``) beside the ``<design_system>`` block. The reviewer here is a fixture judgement: it
passes the design check only when the prompt lets it compare the brand's colour and font with the prototype's.
"""
from __future__ import annotations

import json
import re
from unittest.mock import patch

import pytest

from agents import artifacts
from agents.graph import Node
from agents.nodes import final_review
from agents.nodes.base import NodeContext

PROJECT = 'proj_1'
CLAIMS = {'sub': 'agent:ag_1'}
DESIGN_SYSTEM = '<design_system>\nColours: primary #FF5A00.\nFonts: Inter.\n</design_system>'
BRANDED = (
    '<html><head><style>:root { --brand: #FF5A00; } body { font-family: Inter, sans-serif; }</style>'
    '<script>const secret = "#FF5A00 Inter";</script></head>'
    '<body><h1 style="color: var(--brand)">Pay now</h1><button>Pay</button></body></html>'
)
OFF_BRAND = BRANDED.replace('#FF5A00', '#0000FF').replace('Inter', 'Comic Sans MS')
DESIGN_CHECK = next(item for item in final_review.CHECKLIST if 'design system' in item)


def _prototype_block(prompt: str) -> str:
    match = re.search(r'<artifact>\nPROTOTYPE:\n(.*?)\n</artifact>', prompt, re.DOTALL)
    return match.group(1) if match else ''


def _fixture_judgement(_agent, _run_id, _role, prompt: str, **_kwargs) -> str:
    """A reviewer that can only pass the design check by comparing the two blocks."""
    design = re.search(r'<design_system>\n(.*?)\n</design_system>', prompt, re.DOTALL)
    brand = design.group(1) if design else ''
    prototype = _prototype_block(prompt)
    follows = all(token in brand and token in prototype for token in ('#FF5A00', 'Inter'))
    return json.dumps({'pass': follows, 'summary': 'judged',
                       'checklist': [{'item': DESIGN_CHECK, 'ok': follows, 'note': 'compared the CSS'}]})


def _start(html: str) -> tuple[dict, str]:
    node = Node(id='final_review', type='final_review', title='Final review', instructions='', role='reviewer',
                params={})
    ctx = NodeContext(agent={'agent_id': 'ag_1'}, run={'run_id': 'ar_1', 'context': {
        'project_id': PROJECT, 'documents': {'prototype': 'p1'}}}, node=node, envelope='', claims=CLAIMS)

    def load_text(_project_id, _document_id, _claims, *, design: bool = False):
        return 'prototype', artifacts.design_source(html) if design else artifacts.visible_text(html)

    with (
        patch('agents.context_blocks.company_context', return_value=''),
        patch('agents.context_blocks.design_system', return_value=DESIGN_SYSTEM),
        patch('agents.context_blocks.memories', return_value=''),
        patch('agents.artifacts.load_text', side_effect=load_text),
        patch('agents.llm.ask', side_effect=_fixture_judgement) as ask,
    ):
        result = final_review.start(ctx)
    return result, ask.call_args.args[3]


class TestTheDesignCheck:
    def test_the_prompt_carries_the_prototype_css_and_the_design_system(self):
        _, prompt = _start(BRANDED)
        prototype = _prototype_block(prompt)
        assert DESIGN_SYSTEM in prompt
        assert '<style>:root { --brand: #FF5A00; } body { font-family: Inter, sans-serif; }</style>' in prototype
        assert 'style="color: var(--brand)"' in prototype
        assert 'secret' not in prototype  # the scripts are left out

    def test_a_prototype_in_the_brand_colour_and_font_passes(self):
        result, _ = _start(BRANDED)
        assert result['outcome'] == 'pass'
        assert result['updates']['final_review']['objections'] == []

    @pytest.mark.parametrize('html', [OFF_BRAND, '<p>Pay now</p>'])
    def test_an_off_brand_prototype_fails_the_check(self, html):
        result, _ = _start(html)
        assert result['outcome'] == 'fail'
        assert result['updates']['final_review']['objections'] == [f'{DESIGN_CHECK} — compared the CSS']

    def test_its_visible_text_alone_could_never_pass(self):
        # what the reviewer read before 8.00.00
        text = artifacts.visible_text(BRANDED)
        assert '#FF5A00' not in text
        assert 'Inter' not in text
