"""A workspace's persona gets no avatar until 3h-S6 serves workspace avatars (voc-lead, 2026-12-02 10:25).

``projects.generate_persona_avatar`` is the one entry every caller goes through (the persona import's worker, the
persona generator, a regeneration). In a workspace it asks for no image and writes nothing (no ``ws/{ws}/avatars/``
object, which nothing would serve and which would still be billed), logs why, and answers no avatar, so the persona
shows the no-avatar fallback. The deployment's avatar is generated as before. 3h-S6 lifts the skip.
"""
from __future__ import annotations

from typing import Final
from unittest.mock import MagicMock, patch

import projects
from shared.ws_repo import WorkspaceScope

WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
PERSONA: Final = {'persona_id': 'pe1', 'name': 'Pat', 'tagline': 'Pays in one tap'}
MADE: Final = {'avatar_url': 'https://cdn.example/avatars/pe1.jpeg', 'avatar_prompt': 'a portrait'}


def test_a_workspaces_persona_asks_for_no_image_and_writes_nothing():
    generator = MagicMock(return_value=dict(MADE))
    with patch.object(projects, '_generate_persona_avatar', generator), patch.object(projects, 'logger') as log:
        answer = projects.generate_persona_avatar(dict(PERSONA), 'bucket', project_id='p1',
                                                  workspace=WorkspaceScope(WS))
    generator.assert_not_called()
    assert answer == {}
    log.info.assert_called_once_with('avatar skipped: workspace avatars are served from 3h-S6',
                                     extra={'workspace_id': WS, 'persona_id': 'pe1'})


def test_the_deployments_persona_gets_its_avatar_as_before():
    generator = MagicMock(return_value=dict(MADE))
    with patch.object(projects, '_generate_persona_avatar', generator):
        answer = projects.generate_persona_avatar(dict(PERSONA), 'bucket', project_id='p1', workspace=None)
    generator.assert_called_once_with(PERSONA, 'bucket', 'p1', workspace=None)
    assert answer == MADE
