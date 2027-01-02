"""Test fixtures for persona generator job."""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Import shared fixtures
from jobs.conftest import *  # noqa: F403 — every shared job fixture

# api/projects.py imports its sibling modules by bare name, as api/test/conftest.py arranges for the api tests, so a
# test here that imports it (test_persona_generation_workspace.py) needs lambda/api on the path even when it runs
# alone. Appended, so nothing of lambda/ is shadowed.
_API_DIR = str(Path(__file__).resolve().parents[3] / 'api')
if _API_DIR not in sys.path:
    sys.path.append(_API_DIR)


@pytest.fixture
def mock_generate_personas():
    """Mock the generate_personas function where it's used in the handler.

    The handler module is imported HERE, before either patch is entered, and that
    ordering is load-bearing. ``patch`` resolves its target by importing the named
    module: with ``api.projects.generate_personas`` already patched, first-importing
    ``jobs.persona_generator.handler`` runs its ``from api.projects import
    generate_personas`` against the live patch, so the handler binds the mock. The
    second patcher then records the MOCK as the attribute's original value and
    faithfully restores it on teardown — leaving ``generate_personas`` permanently
    stubbed for every later test in the session, with no failure to point at the
    cause. That is what happened: every test in test_handler.py after the first
    user of this fixture ran against a stale mock.

    ``create=True`` is also gone. The attribute does exist, and the flag only
    served to suppress the AttributeError that would have named this mistake.
    """
    import jobs.persona_generator.handler  # noqa: F401  (bind the real function first)

    mock = MagicMock(return_value={
        'success': True,
        'personas': [
            {'persona_id': 'persona_1', 'name': 'Test Persona 1'},
            {'persona_id': 'persona_2', 'name': 'Test Persona 2'},
        ],
        'metadata': {'feedback_count': 50}
    })
    with patch('api.projects.generate_personas', mock), \
         patch('jobs.persona_generator.handler.generate_personas', mock):
        yield mock


@pytest.fixture(autouse=True)
def no_company_knowledge():
    """No test reads company context or memories from a real table: the persona
    grounding answers empty unless a test sets a return value."""
    import jobs.persona_generator.handler  # noqa: F401  (bind the real function first)
    from shared.grounding import Grounding
    with patch('jobs.persona_generator.handler.persona_grounding', return_value=Grounding()) as grounding:
        yield grounding


@pytest.fixture
def persona_generation_event(sample_job_event):
    """Sample persona generation job event."""
    return {
        **sample_job_event,
        'filters': {
            'sources': ['app_store', 'play_store'],
            'categories': ['usability'],
            'sentiments': ['negative', 'neutral'],
            'days': 30,
            'persona_count': 3,
            'custom_instructions': '',
        }
    }
