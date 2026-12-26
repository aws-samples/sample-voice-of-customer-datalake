"""(8.00.00) A model the agents' roles are granted that the deployment does not price, for the tests of the refusal.

Since 8.00.00 the caps price every model the AWS Price List read prices (``caps.DEFAULT_TOKEN_PRICES``, built from
shared/model_prices.py), so every granted model is priced by default and none is refused for want of a price. A test of
that refusal (``model_choice.not_enabled``: "isn't enabled in this deployment. An admin adds it with
-c engineeringModelPrices") takes one model out of the defaults first, as a future allowlisted model with no price read
yet would be."""
from __future__ import annotations

from types import MappingProxyType

import pytest

from engineering.runtime import caps

#: Opus 5: one of the agents' granted Claude models (``shared/model_config.py`` ``ALLOWED_MODEL_IDS``), taken out of
#: the defaults by ``unprice``.
UNPRICED = 'global.anthropic.claude-opus-5'


def unprice(monkeypatch: pytest.MonkeyPatch, model: str = UNPRICED) -> str:
    """The caps' defaults without ``model`` for this test (``caps.model_prices`` and ``TokenPrices()`` read them at
    each call), so the deployment grants it and does not price it; answers ``model``."""
    monkeypatch.setattr(caps, 'DEFAULT_TOKEN_PRICES', MappingProxyType(
        {name: price for name, price in caps.DEFAULT_TOKEN_PRICES.items() if name != model}))
    return model
