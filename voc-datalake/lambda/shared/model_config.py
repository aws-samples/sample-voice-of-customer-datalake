"""
Runtime Bedrock model selection, per AI surface (issue #96).

Admins pick the active model for each AI *surface* (chat, document
generation, prototype builder, feedback enrichment, misc utility) from a
curated allowlist in Settings. Choices are stored in the aggregates table
and resolved here with a short per-container cache.

Resolution order for a surface ``S``::

    explicit model_id argument
    > per-surface override      (settings.surfaces[S])
    > legacy global override    (settings.model_id — applies to every surface)
    > the deployment's default  (SETTINGS#model_default, pinned at deploy: custom_resources/model_pin.py)
    > built-in default for S    (SURFACE_DEFAULTS[S])
    > BEDROCK_MODEL_ID

The picks (``SETTINGS#model``) and the deploy-time default (``SETTINGS#model_default``) are two rows, so the picks
can move into each workspace (docs/multi-workspace.md, "Per-workspace configuration") while the default stays the
deployment's. A deployment from before the split keeps its pin in ``settings.model_id``, where it still applies.

The per-surface design replaces the single global toggle: an admin can, for
example, keep enrichment on cheap Haiku while running chat on Sonnet 5.5 and
prototypes on Opus 5.5. The legacy global ``model_id`` is still honoured as a
fallback so a value written by the older single-model picker keeps working.

The allowlist is deliberately narrow: prompt templates in this project are
tuned for Claude, and every entry is covered by the model agreements the
BedrockAccessStack creates. Free-form model IDs are rejected server-side.

One surface picks from another family: ``web_reviews_search`` (a review page read from the Amazon Bedrock web
search index, plugins/web_reviews/ingestor/web_search_reader.py) runs an OpenAI GPT model on the ``bedrock-mantle``
Responses API, so its allowlist is ``WEB_SEARCH_MODELS`` alone (``surface_allowlist``): no other surface may pick a
GPT model, and it may pick no Claude one. It resolves to its own pick, else its built-in default; the pick for all
surfaces, the deployment's default and a model profile are Claude models and do not apply to it.

One surface keeps its own default (7.104.00, owner decision 9): ``product_extract``, the Product tab's extract
(shared/product_extract.py), resolves to its own pick, else its built-in default (Sonnet 5.5): the pick for all
surfaces and the deployment's default do not replace it silently, a model profile still does (an e2e run is on Haiku
5.5), and its capacity fallback is Sonnet 5 alone (``_OWN_DEFAULT_SURFACES``), never a Haiku. It picks a Claude model
only: its request asks for adaptive thinking, an effort (``supports_effort``) and a JSON schema, which a custom model
does not take.

The deployment's own models (``-c customModels``, 7.65.00, shared/custom_models.py) are a third family: up to four
Bedrock models, inference profiles or imported models, each offered only on the surfaces it declares, beside the
Claude allowlist (``surface_allowlist`` is the Claude allowlist plus the custom models of that surface). Only a
per-surface pick can name one: the pick for all surfaces, the deployment's default, the fallback chain and a model
profile stay Claude. Their capability flags shape each request (``omits_temperature``, ``takes_thinking_budget``,
``max_output_tokens``, ``model_for_documents``; the JSON instruction in shared/converse.py). The engineering harness,
the avatars and the embeddings pick no model here and stay fixed.

Lambdas without the AGGREGATES_TABLE environment variable, or without read
access to the table, silently use the surface default — the lookup must
never break an inference path.
"""
import os
import time
from collections.abc import Mapping
from collections.abc import Set as AbstractSet

from shared.aws import BEDROCK_MODEL_ID, get_dynamodb_resource
from shared.custom_models import custom_ids_for, custom_model
from shared.logging import logger
from shared.model_profile import E2E_PROFILE, active_profile
from shared.usage_meter import log_usage, remember_request

MODEL_SETTINGS_PK = "SETTINGS#model"
MODEL_SETTINGS_SK = "config"
#: The deployment's default model, pinned at deploy (custom_resources/model_pin.py): ``model_id``, below the picks.
MODEL_DEFAULT_KEY = {"pk": "SETTINGS#model_default", "sk": "config"}
#: Where _load_settings puts the deployment default's model id in the settings it returns (no stored attribute).
DEPLOYMENT_DEFAULT = "deployment_default"

# --- Curated allowlist -------------------------------------------------------
# MUST stay in lockstep with:
#   - lambda/stream/src/bedrock/model-override.ts        (streaming-chat lookup)
#   - lib/stacks/api-stack.ts::allowlistedModelArns       (IAM invoke grants)
#   - lib/stacks/processing-stack-consolidated.ts         (processor/aggregator/research grants)
# A model that is selectable but not invocable AccessDenies the whole surface,
# so the Python lockstep tests read the TS mirror and the CDK helper and assert
# all three agree (a model added to one place fails the build until all match).
#
# Field notes:
#   key               — stable id the frontend translates labels under.
#   id                — global cross-region inference profile ID (verified
#                       against the Bedrock model cards).
#   omit_temperature  — the model rejects the `temperature` inference param.
#                       converse() drops temperature automatically for these so
#                       any surface can point at them.
#   adaptive_thinking — the model runs adaptive thinking always-on and rejects
#                       an explicit `thinking.budget_tokens` with a 400 (true
#                       for Sonnet 5 / 5.5, Haiku 5.5 and Opus 4.7 and later). converse()
#                       and the streaming client skip the `thinking` field for
#                       these. Declared per-model rather than hand-listed in a
#                       separate set below: keeping both capability flags as
#                       data on the same row is what stops a newly added model
#                       from landing in one set and not the other.
#   supports_flex     — Bedrock serves the model on the Flex service tier
#                       (Converse `serviceTier: {type: 'flex'}`). Source: the
#                       "Service Tiers" table on each Bedrock model card
#                       (docs.aws.amazon.com/bedrock/latest/userguide/
#                       model-card-anthropic-<model>.html): every Claude model
#                       below lists Flex as NOT supported (checked 2026-10-06;
#                       Opus 5.5 / Haiku 5.5 refuse it when probed).
#                       converse() never puts Flex on the wire for a model
#                       without it — it sends 'default' instead — because a
#                       refused Flex request costs a failed round trip per call
#                       (Haiku 4.5 on the memory surface did exactly that).
#                       Unknown means False: set True only from the model card.
#   effort_levels     — the `output_config.effort` levels the model takes
#                       (7.104.00, read through supports_effort()): low…max on
#                       every 5.x model and Opus 4.8, no `xhigh` on Sonnet 4.6
#                       (it arrived with Opus 4.7), none on Haiku 4.5, which
#                       refuses the field. A caller sends an effort only where
#                       this allows it.
#   context_window    — input context window in tokens. Read by
#                       context_window_tokens() so callers that assemble large
#                       prompts can derive a character budget from the model
#                       actually resolved for their surface instead of assuming
#                       one (issue #231). A literal budget tuned for 200 K
#                       tokens overflows a smaller-window model as a hard
#                       Bedrock ValidationException.
#: Every effort level, lowest first (Claude's ``output_config.effort``).
_EVERY_EFFORT = ("low", "medium", "high", "xhigh", "max")
ALLOWED_MODELS = [
    {
        "key": "opus55",
        "id": "global.anthropic.claude-opus-5-5",
        "label": "Claude Opus 5.5",
        "description": "Deepest reasoning — default for prototypes and the agent conductor and reviewer",
        "omit_temperature": True,
        "adaptive_thinking": True,
        "supports_flex": False,
        "effort_levels": _EVERY_EFFORT,
        # Not verified on the model card yet: 200 K is the conservative choice
        # (an over-estimate would overflow the window as a hard 400).
        "context_window": 200_000,
    },
    {
        "key": "sonnet55",
        "id": "global.anthropic.claude-sonnet-5-5",
        "label": "Claude Sonnet 5.5",
        "description": "Newest Sonnet with a 1M-token context — default for the AI assistant, documents and utilities",
        "omit_temperature": True,
        "adaptive_thinking": True,
        "supports_flex": False,
        "effort_levels": _EVERY_EFFORT,
        # 1M per the Bedrock model card. The only consumer today is the
        # persona-generation budget on the 'documents' surface
        # (projects.persona_context_budget), which fills at most
        # CONTEXT_UTILISATION of the window — so pinning documents to this
        # model deliberately grows that corpus ~5x. The 200 K fallback for
        # unknown ids (min of the windows) is unchanged.
        "context_window": 1_000_000,
    },
    {
        "key": "sonnet5",
        "id": "global.anthropic.claude-sonnet-5",
        "label": "Claude Sonnet 5",
        "description": "Previous-generation Sonnet — strong analysis and generation",
        "omit_temperature": True,
        "adaptive_thinking": True,
        "supports_flex": False,
        "effort_levels": _EVERY_EFFORT,
        "context_window": 200_000,
    },
    {
        "key": "sonnet46",
        "id": "global.anthropic.claude-sonnet-4-6",
        "label": "Claude Sonnet 4.6",
        "description": "Previous-generation Sonnet (4.6) — strong quality, accepts temperature tuning",
        "omit_temperature": False,
        # Manual extended thinking is deprecated here but still accepted; only
        # Opus 4.7+ and Sonnet 5 hard-reject it.
        "adaptive_thinking": False,
        "supports_flex": False,
        "effort_levels": ("low", "medium", "high", "max"),
        "context_window": 200_000,
    },
    {
        "key": "opus5",
        "id": "global.anthropic.claude-opus-5",
        "label": "Claude Opus 5",
        "description": "Previous-generation Opus — also the automatic fallback when Opus 5.5 declines a request",
        "omit_temperature": True,
        "adaptive_thinking": True,
        "supports_flex": False,
        "effort_levels": _EVERY_EFFORT,
        "context_window": 200_000,
    },
    {
        "key": "opus48",
        "id": "global.anthropic.claude-opus-4-8",
        "label": "Claude Opus 4.8",
        "description": "Previous-generation Opus (4.8) — the automatic fallback when Opus 5 declines a request",
        "omit_temperature": True,
        "adaptive_thinking": True,
        "supports_flex": False,
        "effort_levels": _EVERY_EFFORT,
        "context_window": 200_000,
    },
    {
        "key": "haiku55",
        "id": "global.anthropic.claude-haiku-5-5",
        "label": "Claude Haiku 5.5",
        "description": "Fastest and cheapest — default for high-volume enrichment and memory",
        "omit_temperature": True,
        "adaptive_thinking": True,
        # Probed: Bedrock refuses the Flex tier for Haiku 5.5, so the memory
        # surface's Flex request is sent as 'default' (converse()).
        "supports_flex": False,
        "effort_levels": _EVERY_EFFORT,
        # Not verified on the model card yet: 200 K is the conservative choice.
        "context_window": 200_000,
    },
    {
        "key": "haiku45",
        "id": "global.anthropic.claude-haiku-4-5-20251001-v1:0",
        "label": "Claude Haiku 4.5",
        "description": "Previous-generation Haiku — fast and cheap, accepts temperature tuning",
        "omit_temperature": False,
        "adaptive_thinking": False,
        "supports_flex": False,
        "effort_levels": (),
        "context_window": 200_000,
    },
]
ALLOWED_MODEL_IDS = {m["id"] for m in ALLOWED_MODELS}

# --- The engineering agents' own models (7.607.00) ----------------------------
# A model only the engineering agents may run, as a Registry or run choice, never
# a card's default: never on a Settings AI surface (it is not in ALLOWED_MODELS),
# and granted only to the engineering runtime's agent roles
# (lib/utils/model-allowlist.ts AGENT_ONLY_MODEL_IDS, claude-model-grant.ts
# `agentModels`), only under the global inference scope: none has an eu.
# profile, so an eu deployment neither grants nor offers one (agent_model_ids).
# Fable 5.2: global and us profiles only (no eu, jp or au profile); it needs the
# account's 30-day data retention on Bedrock (a call without it is refused
# "data retention mode 'default' is not available for this model"), the
# account owner's setting.
AGENT_ONLY_MODELS = [
    {
        "key": "fable52",
        "id": "global.anthropic.claude-fable-5-2",
        "label": "Claude Fable 5.2",
        "description": "The frontier model, for the engineering agents' judgement seats (opt-in per role or run)",
        "omit_temperature": True,
        "adaptive_thinking": True,
        "supports_flex": False,
        "effort_levels": _EVERY_EFFORT,
        # Not verified on the model card: 200 K is the conservative choice.
        "context_window": 200_000,
    },
]
AGENT_ONLY_MODEL_IDS = frozenset(m["id"] for m in AGENT_ONLY_MODELS)


def agent_model_ids(scope: str) -> frozenset[str]:
    """The models the engineering agents' roles are granted under the inference ``scope`` (``inference_scope()``):
    the Claude allowlist, and under the global scope the agents-only models too (none has an eu. profile)."""
    return frozenset(ALLOWED_MODEL_IDS) | (AGENT_ONLY_MODEL_IDS if scope == "global" else frozenset())

# Every capability set derives from the rows above so a model can never be
# added to one and forgotten in another (the agents-only rows' too: a capability
# is the model's, whichever surfaces may run it).
_EVERY_ROW = [*ALLOWED_MODELS, *AGENT_ONLY_MODELS]
_OMIT_TEMPERATURE_IDS = {m["id"] for m in _EVERY_ROW if m["omit_temperature"]}
_ADAPTIVE_THINKING_IDS = {m["id"] for m in _EVERY_ROW if m["adaptive_thinking"]}
_FLEX_IDS = {m["id"] for m in _EVERY_ROW if m["supports_flex"]}
_EFFORT_LEVELS = {m["id"]: frozenset(m["effort_levels"]) for m in _EVERY_ROW}
_CONTEXT_WINDOWS = {m["id"]: m["context_window"] for m in _EVERY_ROW}
_LABELS = {m["id"]: m["label"] for m in _EVERY_ROW}


def model_label(model_id: str) -> str | None:
    """The display label of an allowlisted or custom ``model_id`` (e.g. "Claude Sonnet 5.5"), None for any other
    id: a stored provenance stamp may name a model that has since left the allowlist."""
    custom = custom_model(model_id)
    return custom.label if custom is not None else _LABELS.get(model_id)

# Window assumed for a model ID that is not in the allowlist — i.e. a legacy
# BEDROCK_MODEL_ID value, or an override written before an allowlist change.
# The smallest window any allowlisted model has, so an unknown model is assumed
# no roomier than the narrowest known one rather than the widest.
FALLBACK_CONTEXT_WINDOW_TOKENS = min(_CONTEXT_WINDOWS.values())

# Short aliases for the surface-default table below.
_OPUS55 = "global.anthropic.claude-opus-5-5"
_SONNET55 = "global.anthropic.claude-sonnet-5-5"
_SONNET5 = "global.anthropic.claude-sonnet-5"
_SONNET46 = "global.anthropic.claude-sonnet-4-6"
_HAIKU55 = "global.anthropic.claude-haiku-5-5"
_HAIKU45 = "global.anthropic.claude-haiku-4-5-20251001-v1:0"
_GPT56LUNA = "openai.gpt-5.6-luna"

# --- Capacity fallback -------------------------------------------------------
# Bedrock can grant access to a model and still give the account ZERO capacity
# for it (a new account cannot even request quota until it has some history), so
# "subscribed" is not "runnable". When the resolved model cannot serve right now,
# converse() and the streaming assistant walk this order. Opus is deliberately
# absent: it is reached only as a surface's configured model or built-in default,
# never as a stand-in for a cheaper one.
#
# MUST stay in lockstep with MODEL_FALLBACK_ORDER in
# lambda/stream/src/bedrock/model-fallback.ts (test_model_fallback_lockstep.py).
MODEL_FALLBACK_ORDER = (_SONNET55, _SONNET5, _SONNET46, _HAIKU55, _HAIKU45)

# --- Model profiles (shared/model_profile.py, 5.63.00) ------------------------
# While a profile is in force (an e2e test user's request, or a job such a request
# started) EVERY surface resolves to the profile's model, an explicit model id
# included, and the capacity fallback stays on the profile's own models.
# MUST stay in lockstep with PROFILE_MODELS in lambda/stream/src/bedrock/model-profile.ts.
PROFILE_MODELS = {E2E_PROFILE: _HAIKU55}
PROFILE_FALLBACKS = {E2E_PROFILE: (_HAIKU55, _HAIKU45)}


def profile_model_id() -> str | None:
    """The model every surface uses under the active profile, or None (no profile)."""
    profile = active_profile()
    return PROFILE_MODELS.get(profile) if profile else None


def apply_model_profile(model_id: str) -> str:
    """``model_id``, or the active profile's model when a profile is in force."""
    return profile_model_id() or model_id

# --- Surfaces ----------------------------------------------------------------
# Every independently selectable AI surface with its built-in default (the
# "Automatic" behaviour when the admin hasn't pinned a model). The default is
# chosen for the surface's workload: cheap Haiku on the high-volume enrichment
# path, deep Opus on the prototype builder, flagship Sonnet everywhere else.
#
# "default" is an internal fallback bucket for any converse() caller that
# doesn't name a surface; it is NOT exposed in the picker.
SURFACE_DEFAULTS = {
    "default": _SONNET55,
    # The unified AI assistant (floating bubble + /chat page, streamed over
    # /chat/stream). Mirrored by the stream Lambda's BEDROCK_MODEL_ID env.
    "chat": _SONNET55,
    "documents": _SONNET55,
    "prototype": _OPUS55,
    "enrichment": _HAIKU55,
    "utility": _SONNET55,
    # Memory extraction from finished sessions / imports. High volume and not
    # interactive, so it runs on Haiku and asks for the Flex tier
    # (SURFACE_SERVICE_TIERS below) — sent only to a model that supports it, so
    # on Haiku 5.5 (no Flex) the request goes out as 'default'.
    "memory": _HAIKU55,
    # Autonomous agents (crews). The conductor and the final reviewer decide and
    # verify, so they get the deepest model; the crewmates doing the work and
    # the persona panel run on the flagship Sonnet.
    "agent_orchestrator": _OPUS55,
    "agent_worker": _SONNET55,
    "agent_reviewer": _OPUS55,
    "agent_persona": _SONNET55,
    # The Product tab's extract of a product description from its sources (7.104.00, shared/product_extract.py): its
    # own entry in the picker, resolved to its own pick or this default only (_OWN_DEFAULT_SURFACES).
    "product_extract": _SONNET55,
    # A review page read from the Amazon Bedrock web search index: an OpenAI GPT model (WEB_SEARCH_MODELS below).
    "web_reviews_search": _GPT56LUNA,
}
DEFAULT_SURFACE = "default"

# Surfaces exposed in the Settings picker, in display order. Each carries a
# short description key the frontend translates under `aiModel.surfaces.<key>`.
# The last is offered only while a deployed plugin reads with it (web_search_offered()).
PICKER_SURFACES = (
    "chat", "documents", "product_extract", "prototype", "enrichment", "utility",
    "memory", "agent_orchestrator", "agent_worker", "agent_reviewer", "agent_persona",
    "web_reviews_search",
)

# --- The web search surface: OpenAI GPT models on bedrock-mantle --------------
# A web_reviews target whose method is `bedrock_web_search` is read by one of these on the Responses API of the
# `bedrock-mantle` endpoint (offered in us-west-2 on 2026-11-15; the names are GetFoundationModel's). Nothing else
# may pick them: they are not Claude, take no Converse request and are granted only as
# `bedrock-mantle:CreateInference` on the account's default project. MUST stay in lockstep with
# lib/utils/web-search-models.ts (the agreements the deploy accepts for them), which
# lib/stacks/ingestion-web-search.test.ts compares with the ids below. In the order of the capacity fallback.
WEB_SEARCH_SURFACE = "web_reviews_search"
# The descriptions follow the Marketplace offers' rate cards (ListFoundationModelAgreementOffers, us-west-2, 2026-11-15).
WEB_SEARCH_MODELS = [
    {"key": "gpt56luna", "id": "openai.gpt-5.6-luna", "label": "OpenAI GPT-5.6 Luna",
     "description": "Lowest price per token of the family — the default for review pages read from the Bedrock web "
                    "search index"},
    {"key": "gpt56terra", "id": "openai.gpt-5.6-terra", "label": "OpenAI GPT-5.6 Terra",
     "description": "GPT-5.6 at about ten times Luna's price per token"},
    {"key": "gpt56sol", "id": "openai.gpt-5.6-sol", "label": "OpenAI GPT-5.6 Sol",
     "description": "The highest-priced GPT-5.6"},
    {"key": "gpt55", "id": "openai.gpt-5.5", "label": "OpenAI GPT-5.5",
     "description": "Previous-generation GPT"},
    {"key": "gpt54", "id": "openai.gpt-5.4", "label": "OpenAI GPT-5.4",
     "description": "Older-generation GPT"},
]
WEB_SEARCH_MODEL_IDS = frozenset(m["id"] for m in WEB_SEARCH_MODELS)
#: When the web search surface's model cannot serve (throttled, no capacity), the read steps down this order.
WEB_SEARCH_FALLBACK_ORDER = tuple(m["id"] for m in WEB_SEARCH_MODELS)
#: Set ('true') on the settings Lambda when an enabled plugin reads with the web search surface
#: (`infrastructure.ingestor.webSearch`, lib/stacks/api-data-lambdas.ts): only then is it offered in the picker.
WEB_SEARCH_OFFERED_ENV = "WEB_SEARCH_MODELS_OFFERED"
# A surface with its own model family: its allowlist and its capacity fallback order. Every other surface picks a
# Claude model (ALLOWED_MODEL_IDS) and falls back along MODEL_FALLBACK_ORDER.
_OWN_FAMILY_SURFACES: dict[str, tuple[frozenset[str], tuple[str, ...]]] = {
    WEB_SEARCH_SURFACE: (WEB_SEARCH_MODEL_IDS, WEB_SEARCH_FALLBACK_ORDER),
}

#: The Product tab's extract (7.104.00, owner decision 9): a Claude surface that resolves to its own pick, else its
#: built-in default, and never to the pick for all surfaces or the deployment's default; a model profile still applies.
PRODUCT_EXTRACT_SURFACE = "product_extract"
#: Such a surface's capacity fallback order (its default first): Sonnet 5.5, then Sonnet 5 only, never a Haiku. Its
#: allowlist is the Claude one alone: its request takes adaptive thinking, an effort and a JSON schema.
_OWN_DEFAULT_SURFACES: dict[str, tuple[str, ...]] = {
    PRODUCT_EXTRACT_SURFACE: (_SONNET55, _SONNET5),
}
#: The model a declined request is asked again on, once, per surface (7.104.00, owner decision 11): Bedrock has no
#: server-side fallbacks, so the caller asks again itself. Only the product extract does.
REFUSAL_FALLBACKS: dict[str, str] = {PRODUCT_EXTRACT_SURFACE: _SONNET5}


def surface_allowlist(surface: str) -> AbstractSet[str]:
    """The model ids ``surface`` may pick: the web search surface's GPT models, else the Claude allowlist plus the
    deployment's custom models that declare ``surface`` (shared/custom_models.py)."""
    family = _OWN_FAMILY_SURFACES.get(surface)
    if family is not None:
        return family[0]
    if surface in _OWN_DEFAULT_SURFACES:
        return ALLOWED_MODEL_IDS
    custom = custom_ids_for(surface)
    return ALLOWED_MODEL_IDS | custom if custom else ALLOWED_MODEL_IDS


def keeps_own_default(surface: str) -> bool:
    """Whether ``surface`` on Automatic keeps its own default when the pick for all surfaces or the deployment's default
    is set (GET /settings/model ``own_default``, the settings page's "Automatic → …"): the web search surface (its own
    family) and the product extract (``_OWN_DEFAULT_SURFACES``); every other surface runs the pin.
    ``get_active_model_id`` resolves by the same rule."""
    return surface in _OWN_FAMILY_SURFACES or surface in _OWN_DEFAULT_SURFACES


def web_search_offered() -> bool:
    """Whether the picker offers the web search surface (WEB_SEARCH_OFFERED_ENV is 'true')."""
    return os.environ.get(WEB_SEARCH_OFFERED_ENV, "") == "true"


def offered_picker_surfaces() -> tuple[str, ...]:
    """PICKER_SURFACES as this deployment offers them: without the web search surface unless it is offered."""
    if web_search_offered():
        return PICKER_SURFACES
    return tuple(surface for surface in PICKER_SURFACES if surface != WEB_SEARCH_SURFACE)

# Bedrock service tiers converse() may request (Converse `serviceTier.type`).
# 'priority' and 'reserved' exist in the API but need capacity this platform
# does not buy, so they are not offered.
SERVICE_TIERS = ("flex", "default")

# Per-surface default tier when the caller does not pass one. Only
# non-interactive surfaces belong here: Flex may queue behind Standard under
# load. Flex support is per model (``supports_flex`` on the allowlist rows):
# converse() sends 'default' instead of Flex for a model without it, and if
# Bedrock still refuses Flex it falls back to 'default' — and says so
# (FlexFallback metric + resolved_tier), never silently.
SURFACE_SERVICE_TIERS = {
    "memory": "flex",
}


# --- Inference scope (docs/eu-deployment.md) ---------------------------------
# Stored, allowlisted and compared ids stay CANONICAL (`global.…`). Only the id
# put on the wire changes: an EU deployment (`-c inferenceScope=eu`) sets
# BEDROCK_INFERENCE_SCOPE=eu on every Lambda and is granted ONLY the `eu.`
# profiles, so every Bedrock call must go through invocation_model_id().
# Mirrored by lib/utils/model-allowlist.ts::scopedModelId and the stream
# Lambda's invocationModelId (model-override.ts).
INFERENCE_SCOPE_ENV = "BEDROCK_INFERENCE_SCOPE"
GLOBAL_PROFILE_PREFIX = "global."
_SCOPE_PREFIXES = {"eu": "eu."}


def inference_scope(env: Mapping[str, str] | None = None) -> str:
    """'eu' or 'global' (default; an unknown value is treated as global and logged), read from ``env`` (7.614.00:
    the caller's environment, the engineering agents' settings and refusals; the process's by default)."""
    scope = (os.environ if env is None else env).get(INFERENCE_SCOPE_ENV, "").strip().lower()
    if scope and scope != "global" and scope not in _SCOPE_PREFIXES:
        logger.warning(f"Unknown {INFERENCE_SCOPE_ENV} '{scope[:20]}'; using global")
    return scope if scope in _SCOPE_PREFIXES else "global"


def invocation_model_id(model_id: str) -> str:
    """The id to send to Bedrock for a canonical ``model_id`` under the scope in force.

    ``global.x`` -> ``eu.x`` when BEDROCK_INFERENCE_SCOPE=eu; anything else
    (global scope, a non-``global.`` id such as an in-region foundation model, an
    already-scoped id) is returned unchanged, so the mapping is idempotent.
    """
    prefix = _SCOPE_PREFIXES.get(inference_scope())
    if prefix is None or not model_id.startswith(GLOBAL_PROFILE_PREFIX):
        return model_id
    return prefix + model_id[len(GLOBAL_PROFILE_PREFIX):]


def _scope_model_id_param(params: dict[str, object], context: object = None, **_kwargs: object) -> None:
    """botocore ``provide-client-params`` hook (fires before validation): map ``modelId`` in place, then keep the id
    as sent (and the tier asked for) in the call's request context for the usage line (shared/usage_meter.py)."""
    model_id = params.get("modelId")
    if isinstance(model_id, str):
        params["modelId"] = invocation_model_id(model_id)
    remember_request(params, context)


def scope_bedrock_client[ClientT](client: ClientT) -> ClientT:
    """Make every call on a ``bedrock-runtime`` client send the scoped model id, and log its usage.

    Covers the raw ``converse`` / ``invoke_model`` call sites that bypass
    shared/converse.py (image input, invoke bodies). Idempotent with
    invocation_model_id, so a caller that already maps is unaffected. The
    ``after-call`` hook logs one ``bedrock_usage`` line per successful model
    call (shared/usage_meter.py, docs/multi-workspace.md "Cost per workspace").
    """
    events = getattr(getattr(client, "meta", None), "events", None)
    if events is not None:
        events.register("provide-client-params.bedrock-runtime", _scope_model_id_param,
                        unique_id="voc-inference-scope")
        events.register("after-call.bedrock-runtime", log_usage, unique_id="voc-bedrock-usage")
    return client


def surface_service_tier(surface: str) -> str | None:
    """Default Bedrock service tier for a surface, or None (= don't send one)."""
    return SURFACE_SERVICE_TIERS.get(surface)


def surface_default(surface: str) -> str:
    """Built-in default model ID for a surface. Never raises."""
    return SURFACE_DEFAULTS.get(surface, BEDROCK_MODEL_ID)


def fallback_chain(primary: str, surface: str = DEFAULT_SURFACE) -> tuple[str, ...]:
    """Models to try, in order, when ``primary`` cannot serve for ``surface``.

    ``primary`` (the resolved or explicitly passed model) first, then the
    surface's built-in default when it is allowlisted, then MODEL_FALLBACK_ORDER
    — de-duplicated, order kept. Only ``primary`` may be outside the allowlist (a
    legacy BEDROCK_MODEL_ID): every fallback is a model the stacks grant.

    A surface with its own family (the web search surface) walks its own order
    instead (WEB_SEARCH_FALLBACK_ORDER), and a model profile does not apply to it.
    A surface with its own default (the product extract) walks its own order
    (``_OWN_DEFAULT_SURFACES``) unless a model profile is in force.
    """
    family = _OWN_FAMILY_SURFACES.get(surface)
    profile = active_profile()
    profile_chain = PROFILE_FALLBACKS.get(profile) if profile and family is None else None
    allowlist = surface_allowlist(surface)
    if family is not None:
        candidates = [primary, surface_default(surface), *family[1]]
    elif profile_chain is not None:
        candidates = [apply_model_profile(primary), *profile_chain]
    elif surface in _OWN_DEFAULT_SURFACES:
        candidates = [primary, surface_default(surface), *_OWN_DEFAULT_SURFACES[surface]]
    else:
        candidates = [primary, surface_default(surface), *MODEL_FALLBACK_ORDER]
    chain: list[str] = []
    for index, model in enumerate(candidates):
        allowed = index == 0 or model in allowlist
        if allowed and model and model not in chain:
            chain.append(model)
    return tuple(chain)


def refusal_fallback(surface: str, model_id: str) -> str | None:
    """The model ``surface`` asks again after ``model_id`` declined (under a model profile, the profile's), or None:
    the surface has none, or it is the model that declined."""
    fallback = REFUSAL_FALLBACKS.get(surface)
    if fallback is None:
        return None
    fallback = apply_model_profile(fallback)
    return None if fallback == model_id else fallback


def omits_temperature(model_id: str) -> bool:
    """True when the model rejects the `temperature` inference parameter (a custom model without ``temperature``)."""
    custom = custom_model(model_id)
    return not custom.temperature if custom is not None else model_id in _OMIT_TEMPERATURE_IDS


def uses_adaptive_thinking(model_id: str) -> bool:
    """True when the model runs adaptive thinking always-on and rejects an
    explicit extended-thinking budget (skip the `thinking` request field)."""
    return model_id in _ADAPTIVE_THINKING_IDS


def supports_effort(model_id: str, level: str) -> bool:
    """True when the model takes ``output_config.effort`` at ``level`` (its ``effort_levels``). Never a custom model
    or an unknown id: a refused effort costs a failed request, a missing one only the model's own default."""
    return level in _EFFORT_LEVELS.get(model_id, frozenset())


def takes_thinking_budget(model_id: str) -> bool:
    """True when a request may carry an explicit ``thinking`` budget: not an adaptive-thinking Claude, and never a
    custom model (Anthropic's field; another model refuses it)."""
    return not uses_adaptive_thinking(model_id) and custom_model(model_id) is None


def max_output_tokens(model_id: str) -> int | None:
    """A custom model's ``maxOutputTokens`` (``maxTokens`` is capped to it), None for any other model."""
    custom = custom_model(model_id)
    return custom.max_output_tokens if custom is not None else None


def model_for_documents(model_id: str, surface: str, *, visual: bool = False) -> str:
    """The model a request with document or image blocks goes to: ``model_id``, unless it is a custom model that
    reads none, then the surface's built-in default (a Claude model), logged. ``visual``: the request reads a PDF's
    pages as images (its document block asks for ``citations``, as a scanned PDF's transcription does), which only a
    Claude model does: a custom model, even one that reads documents, would get the text layer alone, and a scanned
    page has none, so that request goes to the default too."""
    custom = custom_model(model_id)
    if custom is None or (custom.documents and not visual):
        return model_id
    fallback = surface_default(surface)
    what = "a PDF's pages as images" if custom.documents else 'documents or images'
    logger.info(f"Custom model '{custom.key}' reads no {what}; this request uses {fallback}")
    return fallback


def anthropic_model(model_id: str, surface: str) -> str:
    """The model for a caller whose request body is Anthropic's own (``invoke_model`` with ``anthropic_version``):
    ``model_id`` unless it is a custom model, then the surface's built-in default (a Claude model), logged."""
    custom = custom_model(model_id)
    if custom is None:
        return model_id
    fallback = surface_default(surface)
    logger.info(f"Custom model '{custom.key}' takes no Anthropic request body; this call uses {fallback}")
    return fallback


def supports_flex(model_id: str) -> bool:
    """True when Bedrock serves the model on the Flex service tier.

    Unknown ids (a legacy BEDROCK_MODEL_ID, an explicit override) are False:
    a Flex request the model refuses costs a failed round trip, while sending
    'default' to a model that could have run Flex only forgoes a discount.
    """
    return model_id in _FLEX_IDS


#: Rough Bedrock tokenisation for English prose: converts a window quoted in tokens into characters and back (the
#: documents' feedback budget, shared/feedback.py; a continuation's room, shared/converse.py). An estimate, never a count.
CHARS_PER_TOKEN = 4


def context_window_tokens(model_id: str) -> int:
    """Input context window, in tokens, for a model ID. Never raises.

    A custom model's is its registry's ``contextWindow``. Unknown IDs get FALLBACK_CONTEXT_WINDOW_TOKENS — the
    narrowest allowlisted window — so a caller sizing a prompt against an unrecognised model
    under-fills rather than overflowing it.
    """
    custom = custom_model(model_id)
    if custom is not None:
        return custom.context_window
    return _CONTEXT_WINDOWS.get(model_id, FALLBACK_CONTEXT_WINDOW_TOKENS)


def surface_context_window_tokens(surface: str) -> int:
    """Context window of the model currently resolved for ``surface``.

    Wraps get_active_model_id so a prompt-assembling caller gets a budget that
    follows the admin's runtime model choice. Falls back to the narrowest
    allowlisted window if resolution fails for any reason — sizing a prompt
    must never be the thing that breaks an inference path.
    """
    try:
        return context_window_tokens(get_active_model_id(surface))
    except Exception as e:  # noqa: BLE001 - budget sizing must never raise
        logger.warning(f"Could not resolve model for surface '{surface}': {e}")
        return FALLBACK_CONTEXT_WINDOW_TOKENS


# --- Per-container cache -----------------------------------------------------
# Cache the settings (surfaces map + legacy global, and the deployment's default
# from its own row) so hot Lambdas don't read DynamoDB on every inference. Failures cache for a shorter window
# so a throttling blip doesn't pin inference to defaults for the full minute.
_CACHE_TTL_SECONDS = 60
_ERROR_CACHE_TTL_SECONDS = 10
_cache: dict = {"value": None, "expires": 0.0}


def clear_model_cache() -> None:
    """Reset the container cache (used by tests and after saving settings)."""
    _cache["value"] = None
    _cache["expires"] = 0.0


def _read_row(table_name: str, key: dict) -> tuple[object, bool]:
    """One item of the aggregates table and whether the read worked; a failure is logged, never raised."""
    try:
        return get_dynamodb_resource().Table(table_name).get_item(Key=key).get("Item"), True
    except Exception as e:  # noqa: BLE001 — model lookup must never break inference
        logger.warning(f"Model settings lookup failed; using defaults: {e}")
        return None, False


def _load_settings() -> dict:
    """Return the cached model settings, or {} when absent/unreadable.

    Shape: ``{'surfaces': {surface: model_id}, 'model_id': <legacy global>,
    'deployment_default': <model id>}`` (the last from SETTINGS#model_default,
    never stored under that name). Never raises: a missing table env or a
    missing item leaves its part out, and each row's read failure is absorbed
    on its own (what the other row answered is kept, cached for the 10 s error
    window), so callers fall back to surface defaults.
    """
    table_name = os.environ.get("AGGREGATES_TABLE", "")
    if not table_name:
        return {}
    now = time.time()
    if _cache["value"] is not None and now < _cache["expires"]:
        return _cache["value"]
    # Each row read on its own: a failed read of one keeps what the other answered (for the error window), the same
    # way the streaming-chat lookup does (lambda/stream/src/bedrock/model-override.ts).
    item, picks_read = _read_row(table_name, {"pk": MODEL_SETTINGS_PK, "sk": MODEL_SETTINGS_SK})
    value: dict = dict(item) if isinstance(item, dict) else {}
    pinned, default_read = _read_row(table_name, MODEL_DEFAULT_KEY)
    if isinstance(pinned, dict) and pinned.get("model_id"):
        value[DEPLOYMENT_DEFAULT] = pinned["model_id"]
    ttl = _CACHE_TTL_SECONDS if picks_read and default_read else _ERROR_CACHE_TTL_SECONDS
    _cache["value"] = value
    _cache["expires"] = now + ttl
    return value


def _allowlisted(model_id, allowlist: AbstractSet[str] = ALLOWED_MODEL_IDS) -> str | None:
    """Return model_id when it is a valid string of ``allowlist`` (the Claude allowlist by default), else None.

    A configured value outside the allowlist (tampered/stale DB row) is
    logged and ignored so it can never reach Bedrock.
    """
    if isinstance(model_id, str) and model_id in allowlist:
        return model_id
    if model_id:
        # A removed custom model, a tampered row: logged, and the next level of the resolution answers (the surface
        # default last).
        logger.warning(f"Configured model '{str(model_id)[:80]}' not in allowlist; ignoring")
    return None


def _own_family_model(surface: str, allowlist: AbstractSet[str]) -> str:
    """A surface with its own family or default: its own pick when it is in ``allowlist``, else its built-in default."""
    surfaces = _load_settings().get("surfaces")
    picked = _allowlisted(surfaces.get(surface), allowlist) if isinstance(surfaces, dict) else None
    return picked or surface_default(surface)


_WARNED_SURFACES: set[str] = set()


def warn_unknown_surface(surface: str) -> None:
    """Log once per process a surface name ``SURFACE_DEFAULTS`` does not know: no administrator's pick for a surface
    can reach it, so it falls through to the legacy global pick, the pinned default, else ``BEDROCK_MODEL_ID``. Never
    raises (a label must not fail a call). The source check (shared/test/test_model_surfaces_named.py) catches the
    literal ones before they ship; this catches a computed one."""
    if surface in SURFACE_DEFAULTS or surface in _WARNED_SURFACES:
        return
    _WARNED_SURFACES.add(surface)
    logger.warning('Unknown AI surface: no surface pick reaches it; it falls through to the global pick, the pinned '
                   'default, else BEDROCK_MODEL_ID', extra={'surface': str(surface)[:64]})


def get_active_model_id(surface: str = DEFAULT_SURFACE) -> str:
    """Resolve the Bedrock model ID to use for a given AI surface.

    Never raises. Precedence: active model profile (every surface) >
    per-surface override > legacy global override > the deployment's default >
    built-in surface default > BEDROCK_MODEL_ID. The web search surface reads
    only its own pick, then its default (the rest are Claude models); the product
    extract its own pick, then its default, under the active profile's model.
    A surface name it does not know is warned about once per process (``warn_unknown_surface``).
    """
    warn_unknown_surface(surface)
    family = _OWN_FAMILY_SURFACES.get(surface)
    if family is not None:
        return _own_family_model(surface, family[0])
    forced = profile_model_id()
    if forced:
        return forced
    if surface in _OWN_DEFAULT_SURFACES:
        return _own_family_model(surface, ALLOWED_MODEL_IDS)
    settings = _load_settings()
    surfaces = settings.get("surfaces")
    if isinstance(surfaces, dict):
        # The surface's own allowlist: a custom model is picked per surface only, among those that declare it.
        per_surface = _allowlisted(surfaces.get(surface), surface_allowlist(surface))
        if per_surface:
            return per_surface
    legacy_global = _allowlisted(settings.get("model_id"))
    if legacy_global:
        return legacy_global
    pinned = _allowlisted(settings.get(DEPLOYMENT_DEFAULT))
    if pinned:
        return pinned
    return surface_default(surface)
