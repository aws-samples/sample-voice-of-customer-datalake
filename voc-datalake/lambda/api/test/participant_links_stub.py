"""An empty voc-participants for the project-delete suites that predate 7.558.00.

A project's delete requires voc-participants before its fence and removes the project's links there (7.558.00,
api/projects.py ``delete_project``). A suite that deletes projects but tests something else imports
``no_participant_links`` (an autouse fixture: imported into the module, it applies to each of its tests), so the delete
finds a table holding no link and never reaches DynamoDB for it. A test that needs links patches
``projects.get_participants_table`` itself (test_project_delete_participant_links.py; a nested patch wins).
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest


class NoParticipantLinks:
    """voc-participants with no project link: every Query answers no row, and nothing is written."""

    def query(self, **_request: Any) -> dict[str, list]:
        return {'Items': []}


@pytest.fixture(autouse=True)
def no_participant_links() -> Iterator[None]:
    with patch('projects.get_participants_table', return_value=NoParticipantLinks()):
        yield
