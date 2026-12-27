---
inclusion: auto
name: bedrock-ai
description: Bedrock AI model standards, Claude model resolution, LLM inference, prompt design, and Anthropic model invocation.
---

# Bedrock AI Model Standards

## Model Resolution (per-surface picker)

Model ids are NOT hardcoded at call sites. Every AI surface resolves its
model through `lambda/shared/model_config.py` (TS mirror for the streaming
Lambda: `lambda/stream/src/bedrock/model-override.ts`):

```
active model profile (an e2e test user's request: Haiku 5.5 on every surface)
    > explicit model_id arg > per-surface admin pick > legacy global model_id
    > the deployment's default (SETTINGS#model_default, pinned at deploy by -c defaultModelId)
    > surface default (SURFACE_DEFAULTS) > BEDROCK_MODEL_ID env
```

Two surfaces keep their own default (`keeps_own_default`): `web_reviews_search` (its own pick, else its default; no
profile applies) and `product_extract` (its own pick, else its default; a profile still applies). The pick for all
surfaces and the deployment's default never reach them.

Admins pick models per surface in Settings → AI models (`GET/PUT /settings/model`; PUT is admin-gated server-side):
outside a workspace the deployment's picks in aggregates under `SETTINGS#model`; inside one (8.00.00) the workspace's
own, `WS#{ws}#SETTINGS#model`, which its admins set and every call attributed to it resolves, above the deployment's
floor (the deployment's pick for all surfaces, else the model pinned at deploy; `shared/model_config.py`
`deployment_floor`). The allowlist, `-c customModels` and the deploy pin stay the deployment's. A stored pick outside the surface's allowlist is
logged and ignored, so the next level answers.

**Model check** (`shared/model_check.py`, `shared/model_pick.py`; `GET/POST /settings/model/check`): a resolved model
that fails the deployment's check (no access, no tokens-per-minute quota) falls to the newest passing model of its
surface default's line, then the capacity fallback (`get_active_model_id`). While the check is enforced, a PUT of a
model that fails it is a 400. `-c modelCheckEnforce=false` turns enforcement off.

### Surface defaults

| Surface | Default |
|---|---|
| AI assistant (surface key `chat`: floating assistant + `/chat` page, streamed over `/chat/stream`) | Claude Sonnet 5.5 |
| Document generation (`documents`: PRD, PR/FAQ, personas, research) | Claude Sonnet 5.5 |
| Product extract (`product_extract`: the Product tab's description from its sources) | Claude Sonnet 5.5; capacity fallback Sonnet 5 only, and a refusal is asked again once on Sonnet 5 (`REFUSAL_FALLBACKS`) |
| Prototype builder (`prototype`) | Claude Opus 5.5 |
| Feedback enrichment (`enrichment`, processor) | Claude Haiku 5.5 |
| Utilities (`utility`: category suggestions, selector detection) | Claude Sonnet 5.5 |
| Memory extraction (`memory`; asks for Flex, sent as default because Haiku 5.5 has no Flex) | Claude Haiku 5.5 |
| Agent conductor / final reviewer (`agent_orchestrator`, `agent_reviewer`) | Claude Opus 5.5 |
| Agent workers / persona panel (`agent_worker`, `agent_persona`) | Claude Sonnet 5.5 |
| Web search review reads (`web_reviews_search`, offered only while a plugin reads with it) | OpenAI GPT-5.6 Luna |

Capacity fallback for the Claude surfaces (`MODEL_FALLBACK_ORDER`, mirrored in
`lambda/stream/src/bedrock/model-fallback.ts`): Sonnet 5.5, Sonnet 5, Sonnet 4.6, Haiku 5.5, Haiku 4.5. Opus is never a
stand-in; it runs only as a surface's pick or default.

### Allowlist

Copied from `lambda/shared/model_config.py` (`ALLOWED_MODELS`). That file and
`lib/utils/model-allowlist.ts` are the source of truth, and lockstep tests
(`shared/test/test_model_config.py`, `lib/utils/model-allowlist.test.ts`) pin them to each other. Seven ids are
unsuffixed; only Haiku 4.5 carries a dated suffix:

```
global.anthropic.claude-opus-5-5
global.anthropic.claude-sonnet-5-5
global.anthropic.claude-sonnet-5
global.anthropic.claude-sonnet-4-6
global.anthropic.claude-opus-5
global.anthropic.claude-opus-4-8
global.anthropic.claude-haiku-5-5
global.anthropic.claude-haiku-4-5-20251001-v1:0
```

Opus 5 and Opus 4.8 are picker options AND Bedrock's own safety-fallback targets: Opus 5.5 re-runs a request its
classifiers decline on Opus 5, and Opus 5 on Opus 4.8, so both need their agreements and grants or the fallback
becomes an AccessDenied.

Outside this allowlist:
- **Agents-only models** (`AGENT_ONLY_MODELS` / `AGENT_ONLY_MODEL_IDS`): Claude Fable 5.2
  (`global.anthropic.claude-fable-5-2`), a Registry or run choice of the engineering agents only, never a Settings
  surface. It is granted only to the engineering runtime's agent roles (`grantClaudeModels(…, { agentModels })`),
  never under `-c inferenceScope=eu` (it has no `eu.` profile), and it needs the account's Bedrock data retention
  (`lib/stacks/engineering-fable-retention.ts`). As a role's or a run's choice it runs on the native harness for a
  native role, and (8.00.00, the owner's "allow it" of 2026-12-26) for a role on Kiro on the exact Fable model the Kiro
  key's listing names, refused while it names none (`model_choice.listed_fable`, the matching "Use Fable for the
  judgement seats" uses too, `lambda/engineering/judgement_fable.py`). A call through Kiro goes under
  Kiro's terms, outside the account's Bedrock data retention mode; a native role calls Bedrock directly.
- **Web search GPT models** (`WEB_SEARCH_MODELS`, `lib/utils/web-search-models.ts`): only `web_reviews_search` may pick
  them. They run on the bedrock-mantle Responses API (`lambda/shared/mantle_responses.py`), always in us-east-1
  (`WEB_SEARCH_REGION`) whatever the app region, and never under the `eu.` mapping. A mantle 404 "does not exist" moves
  the read to the next model of `WEB_SEARCH_FALLBACK_ORDER`.
- **Custom models** (`-c customModels`, `shared/custom_models.py`): offered only on the surfaces they declare, and only
  as a per-surface pick.

## Capability-aware invocation

`shared/converse.py` and the streaming client drop unsupported fields per
resolved model, driven by per-model data flags in `ALLOWED_MODELS`
(`omit_temperature`, `adaptive_thinking`) rather than hand-maintained sets. Sonnet 5 / 5.5, Haiku 5.5 and every Opus
generation reject `temperature` and reject an explicit thinking budget (adaptive thinking is always on; a manual
`thinking.budget_tokens` is a 400 on Opus 4.7 and later). Never pass those fields unconditionally: resolve the model
first, then let the shared helpers shape the request.

**Effort.** Each allowlist row's `effort_levels` lists the `output_config.effort` levels the model takes
(low…max on every 5.x model and Opus 4.8; no `xhigh` on Sonnet 4.6; none on Haiku 4.5, which refuses the field),
read through `supports_effort(model_id, level)`. Send an effort only where it allows that level, with adaptive
thinking (`thinking: {type: adaptive}`) beside it: Bedrock caps the effort at `high` without thinking. Both go in
Converse's `additionalModelRequestFields` (the engineering harness sends `output_config.effort` that way too,
`lambda/engineering/runtime/harness/effort.py`); `[BEDROCK] Effective params` names what went on the wire.

**Streaming from Python.** A call whose answer can outlive one 840 s read (`BEDROCK_READ_TIMEOUT_SECONDS`, a max-effort
extract) streams with ConverseStream (`shared/product_extract_model.py`): its role needs
`grantClaudeModels(role, 'stream')` (`bedrock:InvokeModelWithResponseStream`), a heartbeat thread keeps the job's
progress fresh and closes the stream at the job's own deadline, and the stream's usage is logged with
`usage_meter.log_stream_usage` (operation `ConverseStream`): the botocore usage hook meters Converse and InvokeModel
only. A refusal is a `stopReason` of `refusal` (Claude's own; botocore's enum does not list it) or
`content_filtered`; ask for `additionalModelResponseFieldPaths: ['/stop_details']` to read its category where Bedrock
forwards it. Bedrock has no server-side `fallbacks`: the caller asks again itself (`model_config.refusal_fallback`).

## Usage Pattern

Prefer the shared helpers (`shared/converse.py`) over raw client calls.
When a raw call is unavoidable, resolve the model first and use the shared client, which maps `global.` ids to the
deployment's inference scope (`-c inferenceScope=eu` → `eu.`) and logs usage (`scope_bedrock_client`):

```python
from shared.aws import get_bedrock_client
from shared.model_config import get_active_model_id

model_id = get_active_model_id(surface='utility', call=True)  # call=True: counts a model-check fall for this call
response = get_bedrock_client().converse(modelId=model_id, ...)
```

A surface name `SURFACE_DEFAULTS` does not know is warned about and never gets a surface pick
(`warn_unknown_surface`; `shared/test/test_model_surfaces_named.py` checks literal names).

## IAM Permissions

Grant Claude models with `grantClaudeModels` (`lib/utils/claude-model-grant.ts`), never a single hardcoded model id.
It attaches the stack's shared customer-managed policies, built from `lib/utils/model-allowlist.ts`
(`allowlistedModelArns()`) in AWS's three-part cross-Region shape (profile, regional models, global model) for every
allowlisted model and every `-c customModels` model. A model that is selectable but not invocable AccessDenies its
surface:

```typescript
import { grantClaudeModels } from '../utils/claude-model-grant';

grantClaudeModels(role, 'invoke');  // Converse: bedrock:InvokeModel
grantClaudeModels(role, 'stream');  // ConverseStream: adds bedrock:InvokeModelWithResponseStream
```

The grants sit in managed policies (`MODELS_PER_POLICY` models each), not in the role's inline policy, so the inline
policies stay under 70% of the 10,240-character inline quota and each managed policy under 70% of the 6,144-character
managed quota (`lib/stacks/api-stack-mcp.test.ts`).

## Why Global Inference Profiles?

- Cross-region availability and failover
- Consistent model version across all regions
- Simplified IAM resource ARN management

An EU deployment (`-c inferenceScope=eu`, docs/eu-deployment.md) keeps the canonical `global.` ids in code and
settings and maps them to `eu.` profiles at call time.
