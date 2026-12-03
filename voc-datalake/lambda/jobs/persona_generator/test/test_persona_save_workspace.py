"""A workspace's persona save checks the workspace's own project is still writable (api/projects.py ``_save_personas``
-> shared/persona_save.py ``save_persona_items``), one test of its own on the release that brought it (7.237.00's
Open).

The save writes each persona at its own key (the workspace's) in one transaction with the project's writable check;
``workspace`` decides whose META that check reads. With it turned to ``None`` the deployment's META of the same project
id answers, so a workspace project that is gone still takes personas. Without avatars nothing checks the project
before the save. The world is test_persona_generation_workspace.py's (moto's projects table holding the project's
partition in the workspace and the deployment's, each with a persona of its own).
"""
from __future__ import annotations

from jobs.persona_generator.test.test_persona_generation_workspace import NEW_NAMES, WS, _generate, _pk, _stores
from shared import persona_save


def test_a_workspaces_save_refuses_when_the_workspaces_project_is_gone_whatever_the_deployments_holds():
    with _stores() as stores:
        stores.projects.delete_item(Key={'pk': _pk(WS), 'sk': 'META'})
        deployment_before = stores.partition(None)
        result = _generate(WS, generate_avatars=False)
        assert result == {'success': False, 'error': f'Persona generation failed: {persona_save.PROJECT_GONE_MESSAGE}'}
        # The line that pins the rule: the result alone is the same either way (the count's own check refuses too).
        assert [name for name in NEW_NAMES if name in stores.personas(WS)] == []
        assert stores.partition(None) == deployment_before
