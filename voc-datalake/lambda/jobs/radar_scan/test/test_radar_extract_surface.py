"""The Radar release extract runs on the model an administrator picked for the utility surface.

It asked for ``'utilities'``, a surface ``shared.model_config`` does not know, so the pick never reached it: the call
fell through to the legacy global pick, the pinned default, else ``BEDROCK_MODEL_ID`` (none of the first two is stored
here). The surface each call asks for is resolved here as converse() resolves it.
"""
from __future__ import annotations

from datetime import date
from typing import Any
from unittest.mock import MagicMock, patch

from jobs.radar_scan import extract
from shared import model_config

ADMIN_PICK = model_config._HAIKU55


def _resolved_model_of_the_call() -> str:
    """The model the extract's one converse call would run on, with the admin's pick for ``utility`` stored."""
    resolved: list[str] = []

    def answer(**kwargs: Any) -> str:
        resolved.append(model_config.get_active_model_id(kwargs['surface']))
        return '{"releases": []}'

    ctx = extract.ExtractContext('acme', 'Acme', ('acme.example',), date(2026, 12, 1), extract.Budget(0), MagicMock())
    with patch.object(model_config, '_load_settings', return_value={'surfaces': {'utility': ADMIN_PICK}}), \
            patch.object(model_config, 'profile_model_id', return_value=None), \
            patch.object(extract, 'converse', side_effect=answer):
        extract.extract_candidates([{'title': 'T', 'url': 'https://acme.example/news', 'text': 'x'}], ctx)
    assert len(resolved) == 1
    return resolved[0]


def test_the_release_extract_runs_on_the_admins_utility_pick():
    # (the pick is told apart from both models the old name could fall through to)
    assert model_config.SURFACE_DEFAULTS['utility'] != ADMIN_PICK
    assert model_config.BEDROCK_MODEL_ID != ADMIN_PICK
    assert _resolved_model_of_the_call() == ADMIN_PICK
