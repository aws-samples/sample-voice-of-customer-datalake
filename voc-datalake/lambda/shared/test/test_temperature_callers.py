"""Why the callers that pass ``temperature`` keep it (8.00.00 review, shared/converse.py).

converse() drops ``temperature`` for every model that rejects it (Claude Haiku, Sonnet and Opus 5 / 5.5 and Opus 4.8:
``omit_temperature``), so on today's defaults the argument never reaches Bedrock. It is kept on every caller because
each surface's picker may still choose a model that takes it: Claude Sonnet 4.6 and Haiku 4.5 are on the allowlist of
every surface whose callers pass one (custom models are gone since 8.00.00, so these two are the only reason). When a
surface no longer offers either, this test fails, and the ``temperature=`` arguments of that surface's callers can go."""
from shared.model_config import ALLOWED_MODEL_IDS, omits_temperature, surface_allowlist

#: The surfaces whose callers pass an explicit temperature today (categorization, memory, forms, board requests,
#: product context, categories, projects' documents).
SURFACES_WITH_A_TEMPERATURE = ('enrichment', 'memory', 'utility', 'documents')
#: The allowlisted models that take a temperature.
TAKES_A_TEMPERATURE = ['global.anthropic.claude-haiku-4-5-20251001-v1:0', 'global.anthropic.claude-sonnet-4-6']


def test_an_allowlisted_model_still_takes_a_temperature():
    assert sorted(model for model in ALLOWED_MODEL_IDS if not omits_temperature(model)) == TAKES_A_TEMPERATURE


def test_each_callers_surface_offers_a_model_that_takes_one():
    offered = {surface: sorted(set(TAKES_A_TEMPERATURE) & set(surface_allowlist(surface)))
               for surface in SURFACES_WITH_A_TEMPERATURE}
    assert offered == dict.fromkeys(SURFACES_WITH_A_TEMPERATURE, TAKES_A_TEMPERATURE)
