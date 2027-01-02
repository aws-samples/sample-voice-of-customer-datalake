"""The context window a prompt budget reads in tests (shared/prompt_budget.py ``surface_prompt_budget``).

Without it the budget resolves the live model from the settings table: a real GetItem, refused with the tests' fake
credentials (and logged as a settings-lookup failure). A conftest that imports ``pinned_prompt_window`` pins it for
its tests (autouse); a test that sizes a smaller window patches it again through the fixture's mock.
"""
from __future__ import annotations

from collections.abc import Iterator
from unittest.mock import MagicMock, patch

import pytest

#: The window of the models the budgeted surfaces default to (Sonnet 5.5 and Opus 5.5: shared/model_config.py).
TEST_PROMPT_WINDOW_TOKENS = 1_000_000


@pytest.fixture(autouse=True)
def pinned_prompt_window() -> Iterator[MagicMock]:
    with patch('shared.prompt_budget.surface_context_window_tokens',
               return_value=TEST_PROMPT_WINDOW_TOKENS) as window:
        yield window
