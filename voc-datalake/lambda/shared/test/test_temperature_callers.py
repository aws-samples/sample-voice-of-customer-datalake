"""Why the callers that pass ``temperature`` keep it (8.00.00 review, shared/converse.py).

converse() drops ``temperature`` for every model that rejects it (Claude Haiku, Sonnet and Opus 5 / 5.5 and Opus 4.8:
``omit_temperature``), so on today's defaults the argument never reaches Bedrock. It is kept on every caller because
each surface's picker may still choose a model that takes it: Claude Sonnet 4.6 and Haiku 4.5 are on the allowlist of
every surface, and a deployment's custom model (shared/custom_models.py) with the ``temperature`` capability is offered
on every surface but the web search one. When neither holds for a surface any more, this test fails, and the
``temperature=`` arguments of that surface's callers can go."""
from shared.custom_models import CUSTOM_MODEL_SURFACES
from shared.model_config import ALLOWED_MODEL_IDS, omits_temperature

#: The surfaces whose callers pass an explicit temperature today (categorization, memory, forms, board requests,
#: product context, categories, projects' documents).
SURFACES_WITH_A_TEMPERATURE = ('enrichment', 'memory', 'utility', 'documents')


def test_an_allowlisted_model_still_takes_a_temperature():
    takes = sorted(model for model in ALLOWED_MODEL_IDS if not omits_temperature(model))
    assert takes == ['global.anthropic.claude-haiku-4-5-20251001-v1:0', 'global.anthropic.claude-sonnet-4-6']


def test_the_callers_surfaces_offer_custom_models():
    assert set(SURFACES_WITH_A_TEMPERATURE) <= set(CUSTOM_MODEL_SURFACES)
