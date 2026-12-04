"""A workspace's persona gets its avatar: the skip of 7.227.00 (voc-lead, 2026-12-02 10:25) is lifted by 3h-S6.

``projects.generate_persona_avatar`` is the one entry every caller goes through (the persona import's worker, the
persona generator, a regeneration). Until 3h-S6 it asked for no image in a workspace, nothing serving a workspace's
avatar; now the ``/ws/{one id}/avatars/*`` behaviour serves it signed (lib/stacks/core-cdn.ts), so a workspace's
persona is generated with that workspace's scope (its image under ``ws/{ws}/avatars/``, shared/avatar.py
``avatar_prefix``), as the deployment's is under ``avatars/``.
"""
from __future__ import annotations

from typing import Final
from unittest.mock import MagicMock, patch

import projects
from shared.ws_repo import WorkspaceScope

WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
PERSONA: Final = {'persona_id': 'pe1', 'name': 'Pat', 'tagline': 'Pays in one tap'}
MADE: Final = {'avatar_url': f's3://bucket/ws/{WS}/avatars/pe1/abc.jpeg', 'avatar_prompt': 'a portrait'}


def test_a_workspaces_persona_is_generated_in_its_workspace():
    generator = MagicMock(return_value=dict(MADE))
    with patch.object(projects, '_generate_persona_avatar', generator):
        answer = projects.generate_persona_avatar(dict(PERSONA), 'bucket', project_id='p1',
                                                  workspace=WorkspaceScope(WS))
    generator.assert_called_once_with(PERSONA, 'bucket', 'p1', workspace=WorkspaceScope(WS))
    assert answer == MADE


def test_the_deployments_persona_gets_its_avatar_as_before():
    generator = MagicMock(return_value=dict(MADE))
    with patch.object(projects, '_generate_persona_avatar', generator):
        answer = projects.generate_persona_avatar(dict(PERSONA), 'bucket', project_id='p1', workspace=None)
    generator.assert_called_once_with(PERSONA, 'bucket', 'p1', workspace=None)
    assert answer == MADE
