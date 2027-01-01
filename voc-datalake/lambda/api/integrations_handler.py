"""
Integrations API Lambda - Handles /integrations/*, /sources/*
Manages API credentials and data source schedules.

Two paths (docs/multi-workspace.md, "Request flow"; shared/workspace_request.py): a request that sends
``X-Workspace-Id`` acts in that workspace, resolved before any route runs (``_request.middleware``: 400 for an empty
header, the one 404 for a non-member and an unknown or deleting workspace; a platform admin enters as admin,
live-checked and audited; a write resolves the role from the table, never the 30 s cache). In a workspace:

* the admin routes need the caller's admin role THERE (``_request.require_request_admin``: a member admin or an entered platform
  admin; the deployment's ``admins`` group grants nothing, an editor or a viewer gets 403);
* credentials are read from and written to the workspace's own SSM parameter of the plugin (decision 19),
  ``{prefix}/{ws}/credentials/{source}``, and app connectors to its config row ``WS#{ws}#PLUGIN_CONFIG`` /
  ``{source}`` (shared/workspace_plugin_store.py: the names from the resolved workspace and the route's validated
  source only), seen by the routes as ``<plugin>_<key>`` as before; nothing saved yet reads as nothing configured, and
  credentials over the 4096 bytes of one parameter are refused (400); an app connector or a page naming a Radar brand its workspace's own brand list does not name is refused (400,
  ``ResolvedRoutes.check_radar_brand``, 7.339.00), and so is a
  ``configs`` key on the credentials route (``CONFIGS_HAVE_THEIR_OWN_ROUTES``: the lists are saved through the
  routes that check each entry);
* Run now invokes the plugin's ingestor with the RESOLVED workspace's id in ``workspace_id``
  (shared/workspace_routing.py ``workspace_payload``: never a body field), so the run reads that workspace's
  credentials and writes its own rows; its ``running`` row and ``GET /sources/status?run_status=`` are the
  workspace's ``WS#{ws}#SOURCE_RUN#{source}`` (shared/run_rows.py; ``&app_id=`` / ``&execution_id=`` filter that
  partition, so another workspace's id answers ``never_run``); ``s3_import`` is refused there (400);
* ``GET /sources/status`` reports the shared schedule rule, the workspace's own breaker and (since 8.00.00) each
  plugin's newest scheduled run there, ``scheduled_run`` (its ``WS#{ws}#SCHEDULED_RUN#`` row: status and errors), and
  ``POST /sources/{source}/reset`` clears the workspace's ``WS#{ws}#CIRCUIT#{source}`` row only (shared/plugin_circuit.py);
* ``PUT /sources/{source}/enable`` and ``/disable`` are refused (400): they turn the plugin's one EventBridge rule
  on and off, which serves every workspace; which plugins a workspace runs is its plugin settings' (``PLUGIN#`` rows
  in voc-workspaces, since 7.14.00), and Run now there answers 409 ``PLUGIN_NOT_ENABLED`` for a plugin it has not
  enabled (shared/workspace_plugin_settings.py).

* ``GET /integrations/web_reviews/methods`` (any member) lists the workspace's learned review-site methods and
  ``DELETE /integrations/web_reviews/methods/{domain}`` (its admins: "Re-check methods") clears one site's, both in its
  own ``WS#{ws}#WEB_REVIEWS#METHODS`` partition only (shared/web_review_methods.py), the clear audited in
  ``AUDIT#WS#{ws}`` (kind ``web_review_methods_cleared``) before it.

A request without the header acts deployment-wide, exactly as before (the methods in ``WEB_REVIEWS#METHODS``).
"""

import json
import os
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC
from functools import cache
from typing import Any, Final

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from shared import config_write_guard, deployment_freeze, write_audit
from shared.api import api_handler, create_api_resolver, get_caller_subject, is_admin
from shared.app_review_locale import with_review_locale
from shared.audit_rows import put_new_audit_row
from shared.aws import get_dynamodb_resource, get_secrets_client, get_ssm_client, put_secret_json
from shared.enabled_sources import default_source_ids
from shared.exceptions import (
    ApiError,
    ConfigurationError,
    ServiceError,
    ValidationError,
)
from shared.ids import timestamped_id
from shared.ingest_schemas import MAX_SOURCE_PLATFORM_LENGTH
from shared.ingest_tables import table_view
from shared.logging import logger, metrics, tracer
from shared.model_config import inference_scope
from shared.plugin_capabilities import connector_of, connector_plugins, scraper_configs_plugin
from shared.plugin_circuit import clear_circuit, closed_circuit, read_circuits
from shared.plugin_identity import PLUGIN_IDENTIFIER_RULES, S3_IMPORT_SOURCE, is_valid_plugin_identifier
from shared.radar_brands import radar_brand_setting
from shared.request_body import json_body_value, json_object_body
from shared.run_rows import (
    run_app_id_error,
    run_execution_id_error,
    run_status,
    scheduled_run_partition,
    source_run_partition,
)
from shared.scraper_limits import INVALID_CONFIGS, reserved_name_error, scraper_list_error
from shared.snapstart import api_route_warmer, botocore_model_warmer, register_snapshot_hooks
from shared.source_platforms import APP_REVIEW_SUFFIXES, app_source_platform
from shared.timestamps import now_iso
from shared.url_policy import scraper_url_error, validate_url
from shared.warm_init import warm_at_init
from shared.web_review_methods import clear_record, is_site_domain, methods_answer
from shared.web_review_targets import TargetError, check_method_offered, target_source_id, validated_target
from shared.workspace import audit_key, audit_sort_key, is_workspace_admin
from shared.workspace_plugin_store import CredentialsStore, StoreClients
from shared.workspace_request import DEPLOYMENT_ONLY, ResolvedRoutes
from shared.workspace_routing import workspace_payload
from shared.ws_repo import WorkspaceScope

secretsmanager = get_secrets_client()
ssm = get_ssm_client()
events_client = boto3.client("events")

SECRETS_ARN = os.environ.get("SECRETS_ARN", "")
# Always set by CDK (api-data-lambdas.ts). Only the no-prefix name derivation in
# _deploy_suffix() reads them; a prefixed deployment hands down the patterns below.
DEPLOY_ACCOUNT_ID = os.environ.get("DEPLOY_ACCOUNT_ID", "")
DEPLOY_REGION = os.environ.get("DEPLOY_REGION", "")
# Every accepted write gets its write audit row (installed after the resolver, below), in the request's workspace or the
# deployment's voc-aggregates (D4, G139, shared/write_audit.py), beside the config lists' updated_by stamps and history
# rows; never a credential.
audit_writes = write_audit.middleware(tables={'/': 'AGGREGATES_TABLE'})

# Name PATTERNS handed down by CDK, e.g.
# "stg-voc-ingestor-{source}-123456789012-us-east-1". Both routes below address
# a PER-PLUGIN resource, so a single fixed name will not do — but resolving the
# pattern is infrastructure's job (as with WEBSCRAPER_FUNCTION_NAME in
# scrapers_handler.py), not this handler's. Set only where the derivation below
# would be wrong, so this handler never needs to know a deployment prefix
# exists: prefer the pattern when given one, otherwise derive as before.
INGESTOR_FUNCTION_NAME_PATTERN = os.environ.get("INGESTOR_FUNCTION_NAME_PATTERN", "")
INGEST_SCHEDULE_RULE_NAME_PATTERN = os.environ.get("INGEST_SCHEDULE_RULE_NAME_PATTERN", "")

SOURCE_PLACEHOLDER = "{source}"

# Plugin secret DEFAULTS handed down by CDK as {plugin_id: {key: seeded_value}} —
# the same data ingestion-stack's createApiSecrets() used to seed the shared
# secret, just nested so the plugin id is recoverable.
#
# Two things this handler cannot otherwise know, both of which it needs:
#
#  1. WHICH SOURCES EXIST. Plugin manifests are read at CDK synth time, so an
#     enumerated list in Python is a copy that goes stale the moment a plugin is
#     added — the same reason the ingestor NAME is handed down above rather than
#     rebuilt here. This replaces the hardcoded list that shipped earlier.
#
#  2. WHICH STORED VALUES A HUMAN ACTUALLY ENTERED. This is the load-bearing
#     one. Every key is seeded at deploy time, and several defaults are NON-EMPTY
#     ('[]' for webscraper configs, 'imports/', 'most_recent', '500', '1440'), so
#     "the key holds a truthy value" is true for 4 of 5 sources on a fresh deploy
#     with nothing configured. A seeded default is not an absent value; only a
#     value that DIFFERS from its default tells you a human was here.
#
# Read inside _plugin_secret_defaults() rather than at module scope, so a test
# can set it and clear the cache. It is parsed once per execution context either
# way, which is what the cache is for.
PLUGIN_DEFAULTS_ENV_VAR = "PLUGIN_SECRET_DEFAULTS"
# {plugin_id: [config key, ...]} of the manifest fields marked `secret` (lib/plugin-loader.ts
# secretConfigKeysByPlugin): write-only, never returned by the credentials GET (BE-5).
WRITE_ONLY_FIELDS_ENV_VAR = "PLUGIN_SECRET_KEYS"

app = create_api_resolver()

#: The answer of the schedule routes in a workspace (the module docstring).
SCHEDULE_IS_THE_DEPLOYMENTS: Final = (
    "A source's schedule is the deployment's and serves every workspace: send this request without "
    "X-Workspace-Id. To let this workspace's runs go ahead again, use POST /sources/{source}/reset.")
#: The credentials route's answer, in a workspace, to a `configs` value (the module docstring).
CONFIGS_HAVE_THEIR_OWN_ROUTES: Final = (
    'In a workspace, scraper and app connector lists are saved through their own routes, which check every entry: '
    'use POST /scrapers for scrapers and POST /integrations/{source}/apps for app connectors and review pages, not '
    'the configs key of PUT /integrations/{source}/credentials.')

# The request's workspace, the one implementation the scrapers API shares (shared/workspace_request.py
# ResolvedRoutes): its resolver middleware, installed here before every route, the admin gate and the request's
# stored credentials (this module's shared secret and clients, read at each call).
_request = ResolvedRoutes(app)
_request.clients = lambda: StoreClients(SECRETS_ARN, secretsmanager, ssm, put_secret_json, _aggregates)
app.use(middlewares=[_request.middleware])
app.use(middlewares=[audit_writes])

# ---------------------------------------------------------------------------
# Credential key validation
#
# We validate the *form* of each key rather than an enumerated per-source
# list, because this Lambda cannot see plugin manifests directly (they are
# resolved at CDK synth time, not at runtime).  The manifest-derived allowlist
# that used to be described here as a follow-up now exists for the `source`
# parameter — see `_validate_source_is_a_known_plugin` — because form validation
# alone left a real cross-plugin credential write open.
#
# That allowlist applies to EVERY route taking a `<source>` path parameter, via
# `_validate_source_parameter`. It was first wired into the two credentials routes
# only, which left five routes turning the same request-supplied value into a
# Secrets Manager key, an ingestor function name or an EventBridge rule name with
# no check at all — an asymmetry that read as deliberate scoping but was just
# where the trail of one reported bug ended.
#
# The character class itself lives in `shared/plugin_identity.py`, NOT here: the
# READ side (`plugins/_shared/plugin_secrets.py`) has to validate the same shape
# on the plugin identity it turns into a namespace prefix, and since issue #251 a
# namespace miss there is a hard failure rather than a silent widening. Two
# copies of the rule is how a value this path accepts becomes one that path
# refuses. `shared/` is the only directory both bundles carry.
#
# The rules that stay here, because they bound a REQUEST rather than validate a
# value — there is no read side to share them with:
#   • At most MAX_CREDENTIAL_KEYS_PER_REQUEST keys per write request.
#   • At most MAX_SOURCES_PER_STATUS_REQUEST distinct sources per status request.
MAX_CREDENTIAL_KEYS_PER_REQUEST = 20

# `GET /sources/status?sources=a,b,c` issues one `describe_rule` per element, so
# unlike every other read in this handler its AWS call count is chosen by the
# caller. A write is not the only thing with a request to bound: a read that fans
# out per list element has one too, and this is the only such read here.
#
# Sized well above the realistic plugin count (five manifests today, and the
# route's own default list is three) so it bounds abuse rather than use — the UI
# asks for at most one source at a time (`api.getSourcesStatus([plugin.id])`).
# Applied AFTER de-duplication, because the bound that matters is the number of
# rules actually described, not the length of a string the caller typed.
MAX_SOURCES_PER_STATUS_REQUEST = 50


def _validate_credential_key(key: object) -> None:
    """Raise ValidationError if *key* does not conform to the allowed form.

    The key preview in the error message is truncated to avoid reflecting
    unbounded caller input back in the response.
    """
    if not is_valid_plugin_identifier(key):
        preview = repr(key[:40]) if isinstance(key, str) else repr(key)
        raise ValidationError(
            f"Invalid credential key {preview}: keys {PLUGIN_IDENTIFIER_RULES}."
        )


#: The plugin whose settings are a list of scrapers (``capabilities.scraperConfigs``, shared/plugin_capabilities.py:
#: never its id, TENETS.md tenet 5); '' without one.
WEBSCRAPER_SOURCE: Final = scraper_configs_plugin() or ''
#: The credentials key the webscraper ingestor reads its scraper list from (``webscraper_configs``), and the app
#: plugins their connector lists (``<source>_configs``, ``_get_app_configs_key``).
WEBSCRAPER_CONFIGS_KEY = 'configs'


def _validate_webscraper_configs(source: str, body: dict) -> None:
    """Refuse a ``webscraper`` ``configs`` value that is too large or whose scrapers would fetch a
    blocked URL.

    ``POST /scrapers`` bounds what it stores (``shared.scraper_limits``) and checks every URL
    (``shared.url_policy.scraper_url_error``, #244); this route writes the same
    ``webscraper_configs`` value, so it applies the list bounds first (cheap, so the per-URL DNS
    checks run over a bounded list) and then the URL policy. The ingestor still re-checks each URL
    at fetch time. An empty value is skipped below, like any other key. ``source`` has already
    passed ``_validate_source_parameter`` (lowercase only).
    """
    raw = body.get(WEBSCRAPER_CONFIGS_KEY) if WEBSCRAPER_SOURCE and source == WEBSCRAPER_SOURCE else None
    if not raw:
        return
    try:
        configs = json.loads(raw)
    except ValueError as exc:
        raise ValidationError(INVALID_CONFIGS) from exc
    error = scraper_list_error(raw, configs)
    if error:
        raise ValidationError(error)
    for config in configs:
        error = scraper_url_error(config, validate_url)
        if error:
            raise ValidationError(error)


def _refuse_reserved_scraper_names(source: str, body: dict, secrets: dict) -> None:
    """400 when a scraper of a ``webscraper`` ``configs`` value takes a reserved source id as a new name, with
    ``POST /scrapers``'s words (``shared.scraper_limits.reserved_name_error``): a name stays only when the stored
    scraper with the same id (``secrets``' ``webscraper_configs``, as read) already had it. Runs after
    ``_validate_webscraper_configs``, so the value is a bounded list of scrapers. A config with no id, and any config
    over a stored value that cannot be read, keeps no name (the safe side)."""
    raw = body.get(WEBSCRAPER_CONFIGS_KEY) if WEBSCRAPER_SOURCE and source == WEBSCRAPER_SOURCE else None
    if not raw:
        return
    try:
        stored_configs = json.loads(secrets.get(f'{WEBSCRAPER_SOURCE}_{WEBSCRAPER_CONFIGS_KEY}') or '[]')
    except (TypeError, ValueError):
        stored_configs = []
    if not isinstance(stored_configs, list):
        stored_configs = []
    for config in json.loads(raw):
        scraper_id = config.get('id')
        stored = None if scraper_id is None else config_write_guard.find_existing(
            stored_configs, lambda c, scraper_id=scraper_id: c.get('id') == scraper_id)
        error = reserved_name_error(config, stored)
        if error:
            raise ValidationError(error)


def _validate_source(source: object) -> None:
    """Raise ValidationError if *source* does not conform to the allowed form.

    'source' is used as a namespace prefix (f"{source}_"), so it must satisfy
    the same character-class rules as credential keys.  The error message uses
    'source identifier' rather than 'credential key' so it is clear which
    input parameter is invalid when debugging a 400.
    """
    if not is_valid_plugin_identifier(source):
        preview = repr(source[:40]) if isinstance(source, str) else repr(source)
        raise ValidationError(
            f"Invalid source identifier {preview}: source {PLUGIN_IDENTIFIER_RULES}."
        )


def _validate_source_is_a_known_plugin(source: str) -> None:
    """Raise ValidationError unless *source* is a plugin CDK told us about.

    The form check above cannot close the namespace-collision gap, because the
    colliding value is WELL-FORMED. `source` becomes a key prefix, so
    `source='app_reviews'` + key `'ios_app_id'` writes `app_reviews_ios_app_id`
    — which `app_reviews_ios`'s Lambda then reads as its own `app_id`. Since
    issue #251 the prefix scan in `plugins/_shared/plugin_secrets.py` is the
    ENTIRE isolation boundary between plugins (all ingestion Lambdas share one
    IAM role), so a write that lands inside another plugin's namespace is a
    cross-plugin credential injection, not a display quirk. `plugin-loader.ts`
    refuses a manifest id that is a prefix of another's, but that guard is over
    *manifest ids* and cannot see a `source` invented in a request.

    So the namespace a write may address is restricted to the plugin ids
    themselves. `PLUGIN_SECRET_DEFAULTS` is the manifest-derived list this
    handler is already handed for exactly this reason — no new plumbing, and it
    cannot drift from the manifests CDK read.

    Fails OPEN when that variable is absent or malformed: `_plugin_secret_defaults`
    already degrades to `{}` rather than 500ing the Settings page, and turning
    that degradation into "no source may be configured at all" would let one bad
    environment variable break credential management entirely. The form check
    still applies in that case, which is the state this route shipped in.

    Applied through `_validate_source_parameter` on every route that turns
    `<source>` into a secret key, a Lambda function name or an EventBridge rule
    name — not just the two credentials routes it was first written for.
    """
    known = _plugin_secret_defaults()
    if not known:
        logger.warning(
            "PLUGIN_SECRET_DEFAULTS unavailable; accepting any well-formed source"
        )
        return
    if source not in known:
        # Names the rejected source but NOT the known ones: an error caused by a
        # wrong source must not become a directory of the right ones, which is the
        # same discipline `filter_plugin_secrets` applies on the read side.
        raise ValidationError(
            f"Unknown source identifier {source[:40]!r}: it is not a configured plugin."
        )


def _validate_source_parameter(source: str) -> None:
    """Both source checks, for every route that takes a `<source>` path parameter.

    ONE helper rather than two calls per route, because the asymmetry this closed
    was exactly that: the two checks were wired into the credentials routes and
    into nothing else, while five other routes turned the same request-supplied
    `<source>` into a resource name. Every one of them addresses something derived
    from it — a Secrets Manager key (`_get_app_configs_key`), an ingestor function
    name (`_build_ingestor_function_name`) or an EventBridge rule name
    (`_build_rule_name`) — so there is no route on which "is this a real plugin?"
    is the wrong question, and a single call site per route is one thing to
    remember rather than two.

    Order matters: the form check first, so a value that is not even a plausible
    identifier is reported as malformed rather than as unknown.
    """
    _validate_source(source)
    _validate_source_is_a_known_plugin(source)


def _is_addressable_source(source: str) -> bool:
    """The same rule as `_validate_source_parameter`, as a predicate.

    Calls it rather than restating the rule, because a second copy of "is this a
    real plugin?" is how the read side comes to accept a value the write side
    refuses — the drift that put the character class in `shared/plugin_identity.py`
    in the first place.

    Needed because ONE route cannot raise. `GET /sources/status?sources=a,b,c`
    answers about several sources at once, so raising on the first unknown name
    would fail the whole response rather than that one entry — and its own default
    list (`shared.enabled_sources.default_source_ids`) ends with `manual_import`, which
    is a deliberate non-plugin: it is a legitimate `source_platform` (manual
    imports are written with it by `manual_import_handler`) with no manifest, so it is
    absent from `PLUGIN_SECRET_DEFAULTS` and a raising guard would answer 400 to
    the argument-less request `SourceCard.tsx` issues on every Settings render —
    for admins too.

    Skipping the EventBridge call for a source this rejects is OUTPUT-IDENTICAL
    for every input the UI sends. A schedule rule is only ever created per plugin
    (`scheduleRuleName` in `lib/stacks/ingestion-stack.ts` is built from
    `plugin.id`), so for every value rejected here `describe_rule` could only have
    raised `ResourceNotFoundException`, which the route already answers with
    `{'enabled': False, 'exists': False}` — exactly what the default request
    returns for `manual_import`. What changes is that an arbitrary
    value stops reaching EventBridge and stops having a rule name reflected back.

    Inherits the fail-open on an unavailable `PLUGIN_SECRET_DEFAULTS`, because
    `_validate_source_is_a_known_plugin` returns early in that state.

    THE `manual_import` ASYMMETRY — the one statement of it; the other sites
    (the `?run_status=` branch of `get_sources_status`, its tests) point here.
    The two branches of `GET /sources/status` answer `manual_import` differently,
    deliberately, because they report different things:

    * `?sources=` (this predicate) reports SCHEDULE state, where "no rule
      exists" is a real answer: `{'enabled': False, 'exists': False}`.
    * `?run_status=` RAISES (400 "not a configured plugin"): it reports a run
      record, and only `run_source` and `BaseIngestor` write a `SOURCE_RUN#`
      partition. `manual_import` has no ingestor and `run_source` validates
      against the same allowlist, so no current path writes
      `SOURCE_RUN#manual_import`; a 400 naming the reason beats a 200
      'never_run' about a source with nothing to report.

    This holds in the CONFIGURED state only, and such a row is not impossible
    (`_get_source_run_status` reports whatever it finds): neither guard is
    retroactive, so a deployment upgraded from a build whose `run_source` had no
    admin gate or validation may hold a stale row; and with
    `PLUGIN_SECRET_DEFAULTS` unavailable the fail-open admits `manual_import` on
    BOTH branches, so the disagreement disappears. Pinned in both directions by
    `TestTheQueryStringSourceRouteIsValidated`.
    """
    try:
        _validate_source_parameter(source)
    except ValidationError:
        return False
    return True


# Stored strings that carry no configuration, whatever key they sit under.
# '[]' and '{}' matter because save_app_config() below writes `<source>_configs`
# at RUNTIME for the multi-instance app plugins, so no manifest declares those
# keys and there is no seeded default to compare them against — an untouched one
# holds '[]', which is truthy.
_EMPTY_STORED_VALUES = frozenset({'', '[]', '{}'})


def _is_configured_value(value: object, seeded_default: str | None) -> bool:
    """True when *value* holds configuration a human entered.

    Two independent reasons a stored value means "nothing is set up here", and
    neither subsumes the other:

      1. It still equals the default CDK seeded for that key. Needed for the
         non-empty defaults ('imports/', 'most_recent', '500', '1440') that a
         content check cannot distinguish from a real choice.
      2. It is empty or an empty JSON container. Needed for keys with NO declared
         default — the runtime-written `<source>_configs` arrays — where there is
         nothing to compare against.
    """
    # Trusts the annotation rather than re-checking isinstance: the only producer
    # is _plugin_secret_defaults(), which keeps str -> str pairs and drops the rest,
    # and .get() supplies the None for a key with no declared default.
    default = seeded_default.strip() if seeded_default is not None else None

    if not isinstance(value, str):
        # The secret is parsed JSON, so a value need not be a string: a hand-edited
        # console entry can store a real array, object, number or null. Emptiness is
        # judged on the object (so 0, [], {} and None are all unset), then the
        # default comparison is made on its text — an int 1440 beside the seeded
        # '1440' is the same unconfigured state as the string, and skipping the
        # comparison for non-strings would report it as configured.
        return bool(value) and str(value) != default
    stripped = value.strip()
    if stripped in _EMPTY_STORED_VALUES:
        return False
    return stripped != default


@cache
def _plugin_secret_defaults() -> dict[str, dict[str, str]]:
    """Parse PLUGIN_SECRET_DEFAULTS into {plugin_id: {key: seeded_default}}.

    Fails SOFT to an empty mapping: a malformed or absent variable must not turn
    the Settings page into a 500. The visible consequence is that
    /integrations/status reports no sources, which reads as "nothing is set up"
    — wrong, but inert, and it is the same thing the route returned before any
    source list existed.  A hard failure here would take out the enable/disable
    and run routes in the same Lambda, which do not use this at all.

    Entries that are not a str -> str mapping are dropped individually rather
    than voiding the whole variable, so one bad plugin cannot hide the others.
    """
    raw = os.environ.get(PLUGIN_DEFAULTS_ENV_VAR, "")
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
    except ValueError:
        logger.warning("PLUGIN_SECRET_DEFAULTS is not valid JSON; reporting no sources")
        return {}
    if not isinstance(parsed, dict):
        logger.warning("PLUGIN_SECRET_DEFAULTS is not a JSON object; reporting no sources")
        return {}

    defaults: dict[str, dict[str, str]] = {}
    for source, keys in parsed.items():
        if not isinstance(source, str) or not isinstance(keys, dict):
            logger.warning(f"Ignoring malformed PLUGIN_SECRET_DEFAULTS entry for {source!r}")
            continue
        defaults[source] = {
            key: value for key, value in keys.items()
            if isinstance(key, str) and isinstance(value, str)
        }
    return defaults


@cache
def _write_only_fields() -> dict[str, frozenset[str]] | None:
    """Parse PLUGIN_SECRET_KEYS into {plugin_id: {config keys the manifest marks secret}}.

    The credentials GET never returns these values (BE-5). CDK always writes the
    variable; an absent or malformed one is None, and the GET then answers 500
    (a visible deployment fault) rather than risk returning a secret.
    """
    try:
        parsed = json.loads(os.environ.get(WRITE_ONLY_FIELDS_ENV_VAR, ""))
    except ValueError:
        parsed = None
    if not isinstance(parsed, dict):
        logger.error("PLUGIN_SECRET_KEYS is absent or not a JSON object; the credentials GET returns no values")
        return None
    return {
        source: frozenset(key for key in keys if isinstance(key, str))
        for source, keys in parsed.items()
        if isinstance(source, str) and isinstance(keys, list)
    }


def _deploy_suffix() -> str:
    """`-<account>-<region>`, exactly what CDK's uniqueName() appends with no prefix."""
    return f"-{DEPLOY_ACCOUNT_ID}-{DEPLOY_REGION}" if DEPLOY_ACCOUNT_ID and DEPLOY_REGION else ""


def _build_rule_name(source: str) -> str:
    """Build the EventBridge rule name for a source's schedule."""
    if INGEST_SCHEDULE_RULE_NAME_PATTERN:
        return INGEST_SCHEDULE_RULE_NAME_PATTERN.replace(SOURCE_PLACEHOLDER, source)
    return f"voc-ingest-{source}-schedule{_deploy_suffix()}"


def _build_ingestor_function_name(source: str) -> str:
    """Build the ingestor Lambda function name for a source."""
    if INGESTOR_FUNCTION_NAME_PATTERN:
        return INGESTOR_FUNCTION_NAME_PATTERN.replace(SOURCE_PLACEHOLDER, source)
    return f"voc-ingestor-{source}{_deploy_suffix()}"


@app.get("/integrations/status")
@tracer.capture_method
def get_integration_status():
    """Get status of all integrations.

    Requires admin access — the response contains names of configured
    credential keys, which reveals what integrations are active. In a workspace:
    its admins, from the workspace's own parameters.
    """
    _request.require_request_admin()

    store = _request.credentials()

    try:
        secrets = store.read()

        # Report status for every source CDK told us about.  For each one, scan
        # the shared secret for keys named "{source}_*" — a prefix scan rather
        # than an iteration over declared keys, so a key written via PUT
        # /integrations/<source>/credentials shows up without a manifest change.
        #
        # A key counts as configured only when it holds a value that DIFFERS
        # from the default CDK seeded.  Every key exists from the moment the
        # stack deploys, and several defaults are non-empty, so mere presence
        # (or truthiness) reports a source as connected before anyone has
        # touched it — see the PLUGIN_SECRET_DEFAULTS comment at the top.
        #
        # The strip of the namespace prefix means the frontend sees bare field
        # names ('configs', 'app_id') rather than prefixed ones
        # ('webscraper_configs', 'app_reviews_ios_app_id').
        status = {}
        for source, seeded in _plugin_secret_defaults().items():
            prefix = f"{source}_"
            # CAVEAT: plain prefix match, so if one plugin id were ever a
            # prefix of another ('app_reviews' alongside 'app_reviews_ios') the
            # shorter one would also list the longer one's keys. No current id
            # pair does this, and `loadPlugins` now refuses such a manifest pair at
            # synth time. Iterating `seeded` by declared key instead would remove
            # the caveat here too, at the cost of the write-through property above.
            # This loop is over ids CDK supplied, so it cannot be reached by a
            # request-supplied source — that entrance is closed separately, in
            # _validate_source_is_a_known_plugin.
            configured_keys = sorted(
                key[len(prefix):]
                for key, value in secrets.items()
                if key.startswith(prefix)
                and len(key) > len(prefix)
                and _is_configured_value(value, seeded.get(key[len(prefix):]))
            )
            status[source] = {
                'configured': len(configured_keys) > 0,
                'credentials_set': configured_keys,
            }
    except ApiError:
        raise
    except Exception as e:
        # The error TYPE only, no traceback: an SSM or Secrets Manager error's text names the parameter, the account
        # and the role (here and on every credentials route below).
        logger.warning('Failed to get integration status', extra={'error_type': type(e).__name__})
        raise ServiceError('Failed to retrieve integration status') from e
    else:
        return status


@app.get("/integrations/<source>/credentials")
@tracer.capture_method
def get_credentials(source: str):
    """Get saved configuration values for an integration so the Settings UI
    can pre-populate form fields (e.g. app_name, sort_by, frequency).

    This is NOT returning sensitive API keys: a key the plugin manifest marks
    `secret` (the GitHub token, the webhook HMAC secret) is never returned once
    saved (BE-5, `PLUGIN_SECRET_KEYS`); the write path keeps an omitted key
    unchanged. The other values stored in Secrets Manager are non-secret
    configuration like app names, package names, and tuning parameters. Secrets
    Manager is reused as the storage backend because the existing plugin
    infrastructure already reads config from there via BaseIngestor._load_secrets().

    The caller must specify which keys to retrieve via the `keys` query
    parameter (comma-separated). Only matching keys are returned.

    Requires admin access — credential management is an administrative operation
    (in a workspace: its admins, from its own secret).
    """
    _request.require_request_admin()

    # Validate source before building the namespace prefix.  Without this
    # a caller sending source='foo_bar' + key='baz' would reach the same
    # secret key as source='foo' + key='bar_baz' (namespace collision) — and the
    # form check alone is not sufficient, because the colliding value is
    # well-formed: source='app_reviews' + key='ios_app_id' addresses
    # app_reviews_ios's namespace.
    _validate_source_parameter(source)

    store = _request.credentials(source)

    params = app.current_event.query_string_parameters or {}
    keys_param = params.get('keys', '')
    if not keys_param:
        raise ValidationError('Missing required query parameter: keys')

    requested_keys = [k.strip() for k in keys_param.split(',') if k.strip()]

    # Validate every requested key before touching the secret — mirrors the
    # all-or-nothing validation on the write path.
    for key in requested_keys:
        _validate_credential_key(key)

    # Which keys are write-only, before the secret is read at all: unknown means a 500, never values.
    write_only_by_source = _write_only_fields()
    if write_only_by_source is None:
        raise ConfigurationError('Plugin secret keys not configured')
    write_only = write_only_by_source.get(source, frozenset())

    try:
        secrets = store.read()

        prefix = f"{source}_"
        result = {}
        for key in requested_keys:
            prefixed_key = f"{prefix}{key}"
            # Only look up the namespaced key; no unprefixed fallback.
            # An unprefixed fallback would allow any caller to read keys
            # belonging to other features (e.g. webscraper_api_key written
            # by the scrapers handler as a top-level secret key).
            if key not in write_only and secrets.get(prefixed_key):
                result[key] = secrets[prefixed_key]
    except ApiError:
        raise
    except Exception as e:
        logger.warning(f'Failed to get credentials for {source}', extra={'error_type': type(e).__name__})
        raise ServiceError('Failed to retrieve credentials') from e
    else:
        return result


@app.put("/integrations/<source>/credentials")
@tracer.capture_method
def update_credentials(source: str):
    """Update credentials for an integration.

    Requires admin access — credential management is an administrative operation.

    Each key in the request body must conform to the allowed form (lowercase
    letters, digits, and underscores only; 1-64 characters; no leading/trailing
    underscores).  Unrecognised or malformed keys are rejected with a 400 error
    before any write is attempted.

    At most MAX_CREDENTIAL_KEYS_PER_REQUEST keys may be written per request.

    The webscraper's ``configs`` (the list ``POST /scrapers`` edits) is held to that route's list bounds and URL
    policy before the secret is read, and, once it is read, to its reserved names: no scraper takes ``csv_upload`` or
    ``json_upload`` as a new name (``_refuse_reserved_scraper_names``).

    NOTE: Credential deletion is not currently supported.  Sending null or an
    empty string for a key silently skips it, leaving the stored value unchanged.

    In a workspace: its admins, into the workspace's own parameter (``{prefix}/{ws}/credentials/{source}``, named
    from the resolved workspace only), which that workspace's runs read; 400 when it would pass 4096 bytes.
    """
    _request.require_request_admin()

    # The write is the dangerous direction: without the allowlist half of this,
    # a caller could inject a value into another plugin's namespace
    # (source='app_reviews' + key 'ios_app_id' → app_reviews_ios_app_id) and that
    # plugin's next run would use it as its own credential.
    _validate_source_parameter(source)

    store = _request.credentials(source)

    body = json_body_value(app)

    # Reject non-dict bodies (list, string, null) before any further processing.
    if not isinstance(body, dict):
        raise ValidationError('Request body must be a JSON object.')

    # Validate key count before touching the secret.
    if len(body) > MAX_CREDENTIAL_KEYS_PER_REQUEST:
        raise ValidationError(
            f"Too many keys in request: {len(body)} exceeds the limit of "
            f"{MAX_CREDENTIAL_KEYS_PER_REQUEST}."
        )

    # Validate every key and value before writing anything — fail fast,
    # all-or-nothing.  Size is NOT checked per value: the bound that matters is
    # the serialized total, enforced once in put_secret_json (see its docstring
    # for why a per-value cap is wrong in both directions).
    for key, value in body.items():
        _validate_credential_key(key)
        if value is not None and not isinstance(value, str):
            raise ValidationError(
                f"Value for key {key[:40]!r} must be a string."
            )
    # In a workspace a `configs` list (`<source>_configs`: the webscraper's scrapers, an app plugin's connectors) is
    # saved only through its own route, which checks each entry (a Radar brand among them would send every message
    # of the workspace's runs to the DLQ): refused here whatever its value.
    if _request.context() is not None and WEBSCRAPER_CONFIGS_KEY in body:
        raise ValidationError(CONFIGS_HAVE_THEIR_OWN_ROUTES)
    _validate_webscraper_configs(source, body)

    try:
        secrets = store.read()
        _refuse_reserved_scraper_names(source, body, secrets)

        prefix = f"{source}_"
        for key, value in body.items():
            # Falsy values (null/empty string) are skipped — sending null or ""
            # does NOT delete the key.  Credential deletion is not currently
            # supported via this endpoint.
            if value:
                secrets[f"{prefix}{key}"] = value

        store.write(secrets)
    except ApiError:
        raise
    except Exception as e:
        logger.warning('Failed to update credentials', extra={'error_type': type(e).__name__})
        raise ServiceError('Failed to update credentials') from e
    else:
        return {'success': True, 'message': f'Credentials updated for {source}'}


# ============================================
# App Config CRUD (multi-instance plugins)
# ============================================

#: The multi-instance plugins: those whose manifest declares ``capabilities.connectors`` (shared/plugin_capabilities.py).
APP_CONFIG_PLUGINS: Final = frozenset(connector_plugins())


def _is_review_page(source: str) -> bool:
    """Whether ``source``'s connectors are review pages (``connectors.kind``), checked and minted as targets."""
    connectors = connector_of(source)
    return connectors is not None and connectors.kind == 'review_page'


def _validated_app_config(source: str, app_config: dict) -> dict:
    """The config as stored. A web_reviews target is checked in full (https, public host, bounds —
    `shared.web_review_targets`); an app-review connector's optional review locale (`lang`, `country`) is checked
    and its Radar brand too.

    A client's `source_id` is dropped: the route mints it (`_with_source_id`). A method this deployment cannot run
    (Bedrock web search under the EU inference scope) is a 400."""
    if _is_review_page(source):
        try:
            cleaned = validated_target({k: v for k, v in app_config.items() if k != 'source_id'})
            check_method_offered(cleaned['method'], inference_scope())
        except TargetError as error:
            raise ValidationError(str(error)) from error
        return cleaned
    return _with_radar_brand(_with_locale(app_config))


def _with_locale(app_config: dict) -> dict:
    """An app-review connector with its optional review locale (`lang`, `country`) checked: kept when set, dropped
    when blank, a 400 when malformed (shared/app_review_locale.py)."""
    try:
        return with_review_locale(app_config)
    except ValueError as error:
        raise ValidationError(str(error)) from error


def _check_app_review_name(source: str, app_config: dict) -> None:
    """An app-review connector's name must be text its reviews can be stored under (shared/source_platforms.py): with
    a `#`, too long once its `_iOS` / `_Android` is added, or not text, the import would refuse every review (or stop
    the plugin's other apps); of invisible characters only, they would land under a bare suffix. So the save is a
    400 instead."""
    if source in APP_REVIEW_SUFFIXES and app_source_platform(source, app_config) is None:
        raise ValidationError(
            f'Reviews cannot be imported under that app_name: use visible text with no "#", at most '
            f'{MAX_SOURCE_PLATFORM_LENGTH - len(APP_REVIEW_SUFFIXES[source])} characters once normalised.')


def _with_radar_brand(app_config: dict) -> dict:
    """An app-review connector with its optional `radar_brand` (a Radar brand key, docs/radar.md)
    checked: kept when set, dropped when blank, a 400 when malformed."""
    try:
        radar_brand = radar_brand_setting(app_config.get('radar_brand'))
    except ValueError as error:
        raise ValidationError(str(error)) from error
    rest = {k: v for k, v in app_config.items() if k != 'radar_brand'}
    return {**rest, 'radar_brand': radar_brand} if radar_brand else rest


def _with_source_id(source: str, app_config: dict, stored: dict | None) -> dict:
    """A web_reviews target with its source label: minted on create, the stored one on update
    (a rename does not move its reviews), minted from the stored values for a target saved before
    `source_id` existed. Other connectors are returned unchanged."""
    if not _is_review_page(source):
        return app_config
    return {**app_config, 'source_id': target_source_id(app_config if stored is None else stored)}


def _app_configs_in_store(store: CredentialsStore, source: str) -> tuple[dict, str, list]:
    """The request's stored settings as read (the shared secret, or the workspace's parameters of `source`), the
    key `source`'s app configs live under, and those configs.

    The read half of every app-config route's read-modify-write; the write half is
    `store.write` of the same `secrets` dict.
    """
    secrets = store.read()
    configs_key = _get_app_configs_key(source)
    configs = json.loads(secrets.get(configs_key, '[]'))
    return secrets, configs_key, configs


def _get_app_configs_key(source: str) -> str:
    """Get the stored key for a plugin's app configs array."""
    return f"{source}_configs"


@app.get("/integrations/<source>/apps")
@tracer.capture_method
def list_app_configs(source: str):
    """List all app configurations for a multi-instance plugin.

    NOT admin-gated, unlike the two write routes below. The Scrapers page renders
    this list for every authenticated user, and an app config holds a public app
    store id and a display name — not a credential. The write routes are the ones
    that reach the shared secret with caller-supplied content. In a workspace: any
    member, from the workspace's own config row of `source` (no credentials parameter is read).
    """
    # Both source checks even though APP_CONFIG_PLUGINS is narrower and runs
    # below: `source` reaches `_get_app_configs_key` and becomes a Secrets Manager
    # key, so it goes through the same validation as every other route that does
    # that. The two are not redundant in the direction that matters — a value can
    # be a real plugin id and still not support app configs.
    _validate_source_parameter(source)
    if source not in APP_CONFIG_PLUGINS:
        raise ValidationError(f'Source {source} does not support multiple app configs')
    store = _request.credentials_or_none(source)
    if store is None:
        return {'apps': []}

    try:
        # The list alone: a member-open read never reaches a credentials parameter in a workspace.
        configs = json.loads(store.read_lists().get(_get_app_configs_key(source), '[]'))
    except ApiError:
        raise
    except (ClientError, BotoCoreError, ValueError, TypeError, AttributeError) as e:
        # An AWS failure, or a secret whose JSON is not the {key: str} shape.
        logger.warning(f'Could not read app configs for {source}', extra={'error_type': type(e).__name__})
        return {'apps': []}
    else:
        # Each with its computed `etag`, the version a save's `base_etag` names.
        return {'apps': [config_write_guard.with_etag(c) for c in configs]}


@app.post("/integrations/<source>/apps")
@tracer.capture_method
def save_app_config(source: str):
    """Save (create or update) an app configuration for a multi-instance plugin.

    Admin-gated, matching PUT /integrations/<source>/credentials: this route calls
    `put_secret_json` on the SAME shared API-credentials secret, with content the
    caller supplied. Gating the credentials route while leaving this one open made
    the boundary depend on which key a write happened to land under, and a
    `users`-group caller could write `<source>_configs` on it — measured, 200.
    In a workspace: its admins, into the workspace's own config row of `source` (400 past the shared secret's own
    64 KiB, shared/plugin_configs.py).
    """
    _request.require_request_admin()
    _validate_source_parameter(source)
    if source not in APP_CONFIG_PLUGINS:
        raise ValidationError(f'Source {source} does not support multiple app configs')
    store = _request.credentials(source)

    body = json_object_body(app)
    # The write rules (shared/config_write_guard.py): `mode` required (a 400 without it), `base_etag` optional.
    mode = config_write_guard.write_mode(body)
    base = config_write_guard.base_etag(body)
    app_config = body.get('app')
    if not app_config:
        raise ValidationError('No app config provided')
    if not isinstance(app_config, dict):  # a string, list or number would raise below (a 500)
        raise ValidationError('app must be an object')
    app_config = config_write_guard.without_etag(app_config)

    # Validate required fields
    if not app_config.get('id'):
        import uuid
        app_config['id'] = str(uuid.uuid4())[:8]
    name = app_config.get('app_name')
    # A name of spaces too: an app-review plugin strips it, so its reviews would import as plain `_iOS` / `_Android`.
    if not name or (isinstance(name, str) and not name.strip()):
        raise ValidationError('app_name is required')
    _check_app_review_name(source, app_config)
    app_config = _validated_app_config(source, app_config)
    # In a workspace only a brand of its own brand list (its Radar stores the reviews; any other key is dead-lettered).
    _request.check_radar_brand(app_config.get('radar_brand'))

    try:
        secrets, configs_key, configs = _app_configs_in_store(store, source)

        existing_idx = next((i for i, c in enumerate(configs) if c.get('id') == app_config['id']), None)
        stored = configs[existing_idx] if existing_idx is not None else None
        _check_app_write(source, configs, app_config, stored if isinstance(stored, dict) else None, mode, base)
        app_config = _with_source_id(source, app_config, stored if isinstance(stored, dict) else None)
        if existing_idx is None:
            configs.append(app_config)
        else:
            configs[existing_idx] = app_config

        secrets[configs_key] = json.dumps(configs)
        store.write(secrets)
    except ApiError:
        raise
    except Exception as e:
        logger.warning(f'Failed to save app config for {source}', extra={'error_type': type(e).__name__})
        raise ServiceError('Failed to save app configuration') from e
    else:
        # `source_platform`: the source its reviews are stored under, a plan step's output (shared/source_platforms.py).
        return {'success': True, 'app': app_config, 'source_platform': app_source_platform(source, app_config)}


#: The field that names the same app / page twice, per connector (its manifest's ``connectors.identityField``; the
#: stream's ``connectorIdField``, which the web app's cards use).
APP_IDENTITY_FIELD: Final = {plugin: connectors.identity_field for plugin in APP_CONFIG_PLUGINS
                              if (connectors := connector_of(plugin)) is not None}


def _same_text(a: object, b: object) -> bool:
    return isinstance(a, str) and isinstance(b, str) and bool(a.strip()) and a.strip().lower() == b.strip().lower()


def _app_described(source: str, record: Mapping[str, Any]) -> str:
    """How a refusal names a connector's record: the review page or app connector, its name and its page / app
    (``The review page "Trustpilot - Acme" (https://…)``)."""
    kind = 'The review page' if _is_review_page(source) else 'The app connector'
    named = f'{kind} "{record.get("app_name") or ""}"'
    field = APP_IDENTITY_FIELD.get(source)
    identity = record.get(field) if field is not None else None
    return f'{named} ({identity.strip()})' if isinstance(identity, str) and identity.strip() else named


def _check_app_write(source: str, configs: list, app_config: dict, stored: Mapping[str, Any] | None,
                     mode: str, base: str | None) -> None:
    """The write rules for an app connector: a create also refuses the same app under a new id.

    A refusal names the record it is about: the one stored when there is one (a create of a page the workspace has
    under another name used to name the NEW name, as if that existed), else the one sent."""
    if mode == config_write_guard.MODE_CREATE and stored is None:
        name = app_config.get('app_name')
        field = APP_IDENTITY_FIELD.get(source)
        stored = config_write_guard.find_existing(configs, lambda c: _same_text(c.get('app_name'), name) or (
            field is not None and _same_text(c.get(field), app_config.get(field))))
    what = _app_described(source, app_config if stored is None else stored)
    config_write_guard.check_write(stored, mode=mode, base=base, what=what)


@app.delete("/integrations/<source>/apps/<app_id>")
@tracer.capture_method
def delete_app_config(source: str, app_id: str):
    """Delete an app configuration from a multi-instance plugin.

    Admin-gated for the same reason as the POST above — it writes the shared
    secret — and additionally because it is destructive: it rewrites
    `<source>_configs` with one entry removed, which stops that app being
    ingested. In a workspace: its admins, in the workspace's own config row of `source`.
    """
    _request.require_request_admin()
    _validate_source_parameter(source)
    if source not in APP_CONFIG_PLUGINS:
        raise ValidationError(f'Source {source} does not support multiple app configs')
    store = _request.credentials(source)

    try:
        secrets, configs_key, configs = _app_configs_in_store(store, source)
        remaining = [c for c in configs if c.get('id') != app_id]
        if len(remaining) == len(configs):
            # Nothing to remove (no such app, or no list saved at all): nothing is written, so a workspace without a
            # list never gets an empty one, nor the shared secret a new version of the same list.
            return {'success': True}
        secrets[configs_key] = json.dumps(remaining)
        store.write(secrets)
    except ApiError:
        raise
    except Exception as e:
        logger.warning(f'Failed to delete app config for {source}', extra={'error_type': type(e).__name__})
        raise ServiceError('Failed to delete app configuration') from e
    else:
        return {'success': True}


def _run_app_id() -> str | None:
    """The one app a Run now names (the body's ``app_id``), or None to run every app config.

    The body is optional: a missing or malformed one (not JSON, or not an object) runs every app config —
    deliberately not a 400. An ``app_id`` that is not an app's name (``run_app_id_error``) is a 400: a run the
    ingestor could not match would run nothing, or every page."""
    try:
        body = json_object_body(app)
    except ValidationError:
        return None
    app_id = body.get("app_id")
    if not app_id:
        return None
    error = run_app_id_error(app_id)
    if error:
        raise ValidationError(error)
    return app_id


def _run_not_recorded(source: str) -> str:
    """The 500 a Run now answers when its run row could not be written: nothing was invoked."""
    return f"The {source} run could not be recorded, so it was not started. Try again."


@app.post("/sources/<source>/run")
@tracer.capture_method
def run_source(source: str):
    """Manually trigger a data source ingestor Lambda.

    Optionally accepts a JSON body with `app_id` to run a single app
    config instead of all configs for the source: the app, package or review
    page the ingestor runs (`shared.run_rows.run_app_id_error`; malformed is a
    400, before anything is written or invoked). The run row keeps it, so
    `GET /sources/status?run_status=<source>&app_id=<app_id>` answers that
    app's run, never another page's of the same plugin.

    Admin-gated: this invokes a Lambda that fetches from a third-party API and
    writes to the data lake, so every call costs money and consumes whatever rate
    limit that API grants. Ungated, a `users`-group caller could invoke it in a
    loop — measured, 200 with a real `lambda:Invoke` and a `SOURCE_RUN#` row
    written. `enable_source`/`disable_source` are gated for the mirror reason:
    disabling a schedule silently stops ingestion.

    `source` is also validated, which it was not: it is interpolated straight into
    `_build_ingestor_function_name`, so an arbitrary value both named a function
    to invoke and wrote a `SOURCE_RUN#<source>` partition that nothing ever reads
    or expires.

    The ``running`` row is written before the ingestor is invoked, and a row that cannot be written (no aggregates
    table, or the write fails) is a 500 (``_run_not_recorded``) with nothing invoked: an answer of success always
    names a run ``GET /sources/status?run_status=<source>&execution_id=<id>`` finds.

    In a workspace: its admins. The ingestor runs in the workspace (its credentials, watermarks, breaker, raw
    objects and queued messages are the workspace's; plugins/_shared/base_ingestor.py ``run_in_workspace``): the
    payload's ``workspace_id`` is the RESOLVED workspace (``workspace_payload``), never a body field, and the
    ``running`` row is ``WS#{ws}#SOURCE_RUN#{source}``, the one the run moves. A workspace runs only a plugin it
    enabled (its ``PLUGIN#{source}`` / ``WS#{ws}`` row, shared/workspace_plugin_settings.py): otherwise the route
    answers 409 ``PLUGIN_NOT_ENABLED`` after the source is validated and ``s3_import`` refused, before anything is
    read or written. A run whose workspace holds none of the plugin's credentials (no parameter saved for it) ends ``error``
    on its run row,
    naming ``WorkspaceCredentialsNotSet``, and is not counted against the workspace's breaker (plugins/_shared/
    base_ingestor.py). ``s3_import`` is refused there (400 ``DEPLOYMENT_ONLY``: it is no workspace plugin, and a
    workspace's S3 import runs from its upload or its reprocess, through the S3 import API), before anything is
    written or invoked. A deployment source profile that names a Radar
    brand does not claim a workspace's messages (lambda/processor/handler.py ``_radar_result``): they are the
    workspace's own feedback.
    """
    from datetime import datetime

    _request.require_request_admin()
    context, scope = _request.context(), _request.scope()
    _validate_source_parameter(source)
    if context is not None:
        if source == S3_IMPORT_SOURCE:
            raise ValidationError(DEPLOYMENT_ONLY)
        # A workspace runs only the plugins its admins enabled there (409 otherwise, nothing read or written).
        _request.require_plugin_enabled(source)

    function_name = _build_ingestor_function_name(source)

    execution_id = timestamped_id(f'run_{source}', datetime.now(UTC))
    fields: dict = {"execution_id": execution_id}
    app_id = _run_app_id()
    if app_id:
        fields["app_id"] = app_id
    payload = workspace_payload(fields, context)

    # The run's row first (with the app it runs, which the status route filters on): a run nobody can find is
    # never started, so a row that cannot be written (no table, or the write fails) is a 500 and nothing is invoked.
    table = _aggregates()
    if not table:
        logger.error("No aggregates table: the run could not be recorded", extra={"source": source})
        raise ServiceError(_run_not_recorded(source))
    try:
        table_view(scope, table).put_item({
            'pk': source_run_partition(scope, source), 'sk': execution_id,
            'status': 'running', 'items_found': 0,
            'started_at': now_iso(),
            **({'app_id': app_id} if app_id else {}),
        })
    except (ClientError, BotoCoreError) as e:
        logger.exception(f"Failed to create run status: {e}")
        raise ServiceError(_run_not_recorded(source)) from e

    lambda_client = boto3.client("lambda")
    try:
        response = lambda_client.invoke(
            FunctionName=function_name,
            InvocationType="Event",
            Payload=json.dumps(payload).encode(),
        )
    except lambda_client.exceptions.ResourceNotFoundException as e:
        raise ServiceError(f"Ingestor Lambda not found for source: {source}") from e
    except ClientError as e:
        # The role may invoke only the ingestors this deployment created, so a known
        # plugin without one here (disabled, or webhook-only) is refused by IAM rather
        # than reported missing by Lambda: the same answer for the caller.
        if e.response.get("Error", {}).get("Code") == "AccessDeniedException":
            # Logged, unlike a plain miss: an ENABLED plugin refused here means the
            # grant drifted from the ingestion stack (or an SCP/boundary blocks it).
            logger.warning(
                "Ingestor invoke denied; answering as not found",
                extra={"source": source, "function_name": function_name},
            )
            raise ServiceError(f"Ingestor Lambda not found for source: {source}") from e
        logger.exception(f"Failed to trigger source {source}: {e}")
        raise ServiceError(f"Failed to trigger {source} ingestor") from e
    except Exception as e:
        logger.exception(f"Failed to trigger source {source}: {e}")
        raise ServiceError(f"Failed to trigger {source} ingestor") from e
    status_code = response.get("StatusCode", 0)
    if status_code != 202:
        raise ServiceError(f"Lambda invoke returned status {status_code}")
    return {"success": True, "message": f"Triggered {source} ingestor", "source": source, "execution_id": execution_id}


def _get_source_run_status(source: str, app_id: str | None = None, execution_id: str | None = None):
    """Get the latest run status for a data source plugin (in a workspace: its ``WS#{ws}#SOURCE_RUN#`` rows), or
    of one app's runs (``app_id``, as ``run_source`` stored it) or one run (``execution_id``): the same answer shape,
    ``never_run`` when the request's partition holds no such run (another workspace's id included)."""
    scope = _request.scope()
    try:
        return run_status(_aggregates(), source_run_partition(scope, source), {'source': source}, _run_extra, scope,
                          app_id=app_id, execution_id=execution_id)
    except (ClientError, BotoCoreError) as e:
        logger.warning(f"Failed to get source run status: {e}")
        return {'source': source, 'status': 'unknown'}


def _aggregates() -> Any:
    """voc-aggregates (None when the Lambda has none): Run now's run row, the run status, the learned methods; each
    caller sees it through the request's scope (``table_view``)."""
    from shared.tables import get_aggregates_table

    return get_aggregates_table()


def _run_extra(run: Mapping[str, Any]) -> dict[str, Any]:
    """What a run's status adds to its fields: its errors, and a web_reviews run's ``reads`` (how each page was read:
    plugins/web_reviews/ingestor/cascade.py ``read_row``) when it has them."""
    return {'errors': run.get('errors', []), **({'reads': run['reads']} if isinstance(run.get('reads'), list) else {})}


#: The run filters of ``GET /sources/status?run_status=<source>`` (one app's runs, one run).
RUN_FILTER_PARAMS: Final = ('app_id', 'execution_id')
RUN_FILTERS_NEED_A_SOURCE: Final = "app_id and execution_id filter one source's runs: name it with run_status."


def _run_filters(source: str, params: Mapping[str, str]) -> tuple[str | None, str | None]:
    """The request's ``app_id`` and ``execution_id`` (an empty value is none), each validated (400 otherwise)."""
    app_id = params.get('app_id') or None
    execution_id = params.get('execution_id') or None
    if app_id is not None and (error := run_app_id_error(app_id)):
        raise ValidationError(error)
    if execution_id is not None and (error := run_execution_id_error(source, execution_id)):
        raise ValidationError(error)
    return app_id, execution_id


# Concurrent DescribeRule calls one GET /sources/status makes. Each worker opens its own TLS connection,
# and after an idle gap every handshake is new: 8 workers cost ~80 ms of CPU for the default 8 sources, 2
# workers ~40 ms (6.04.03 measurement; the function was 75 % CPU p95 at one vCPU). In the region a call takes
# ~10 ms, so 2 keep the answer near 50 ms. The cap also keeps a 50-source request (the per-request maximum)
# from bursting EventBridge's per-account DescribeRule rate.
MAX_PARALLEL_RULE_DESCRIBES = 2


def _schedule_status(source: str) -> dict:
    """One source's schedule state, from its EventBridge rule.

    Deliberate per-item boundary: any failure degrades this source's entry only;
    the batch still answers.

    "Not scheduled" has two answers: ResourceNotFound, and AccessDenied — the
    role may describe only the schedule rules the ingestion stack created (by
    exact name), so a source without a rule is denied rather than not found.
    """
    rule_name = _build_rule_name(source)
    try:
        response = events_client.describe_rule(Name=rule_name)
    except events_client.exceptions.ResourceNotFoundException:
        return {'enabled': False, 'exists': False}
    except ClientError as e:
        if e.response.get('Error', {}).get('Code') == 'AccessDeniedException':
            return {'enabled': False, 'exists': False}
        logger.exception(f"Failed to get status for source {source}")
        return {'enabled': False, 'error': 'Failed to retrieve status'}
    except Exception:
        logger.exception(f"Failed to get status for source {source}")
        return {'enabled': False, 'error': 'Failed to retrieve status'}
    return {
        'enabled': response.get('State') == 'ENABLED',
        'schedule': response.get('ScheduleExpression'),
        'rule_name': rule_name,
        'exists': True,
    }


@app.get("/sources/status")
@tracer.capture_method
def get_sources_status():
    """Get status of all data source schedules, or run status for a specific source.

    The only route taking a source from the QUERY STRING rather than a `<source>`
    path parameter, which is why it is outside the path-parameter guard the other
    seven share and validates its sources here instead (`reset` is the eighth). Both branches derive a
    resource from the value — `_build_rule_name` for an EventBridge rule this
    `describe_rule`s, and a `SOURCE_RUN#` partition key for `_get_source_run_status`
    — so "is this a real plugin?" is as much the question here as on
    `enable`/`disable`, of which this is the read-side mirror.

    `?run_status=<source>` also takes `app_id` (that app's newest run, as `run_source`
    stored it) and `execution_id` (that run; with `app_id` too, only when it is that
    app's), each validated (400): the same answer, `never_run` when the request's run
    partition holds no such run, another workspace's id included. Either filter
    without `run_status` is a 400.

    The two branches answer it differently because only one of them can raise; see
    `_is_addressable_source`. Open to any authenticated user, deliberately and as
    before: `SourceCard.tsx` and `PluginConfigModal.tsx` both read it for ordinary
    users, and gating it needs the same read/write reasoning applied to
    `list_app_configs`. Validating it closes the arbitrary-rule-enumeration half.

    Validation bounds WHICH rules may be described; it does not bound how MANY
    times, so the batch branch also de-duplicates and caps its list — see
    `MAX_SOURCES_PER_STATUS_REQUEST`. This is the only read in the handler whose
    AWS call count is chosen by the caller.
    """
    params = app.current_event.query_string_parameters or {}

    # If source param provided, return run status for that source
    run_status_source = params.get('run_status')
    if run_status_source:
        # RAISES, unlike the batch branch below: a 400 names the problem rather than a
        # 'never_run' status. Why `manual_import` gets 400 here and a schedule answer
        # there (and the two states this stops short of): see `_is_addressable_source`.
        # Pinned in both directions by TestTheQueryStringSourceRouteIsValidated.
        _validate_source_parameter(run_status_source)
        return _get_source_run_status(run_status_source, *_run_filters(run_status_source, params))
    if any(params.get(name) for name in RUN_FILTER_PARAMS):
        raise ValidationError(RUN_FILTERS_NEED_A_SOURCE)

    sources_param = params.get('sources', '')

    # Use requested sources or fall back to defaults
    if sources_param:
        # `dict.fromkeys` rather than `set`: it de-duplicates while KEEPING first
        # appearance order, and the response is a dict the caller reads by name,
        # so the order is part of what a JSON consumer sees.
        #
        # Unobservable to any caller, and that is the point — `status` is keyed by
        # source name, so a repeat overwrote the same entry and could not change
        # the response, while still costing one `describe_rule` each.
        # `?sources=` with one valid name repeated 500 times measured 200 / 500
        # calls / 1 key in the body. `DescribeRule` is throttled per account, so
        # those 499 spare calls came out of a budget the rest of the stack shares.
        sources = list(dict.fromkeys(
            s.strip() for s in sources_param.split(',') if s.strip()
        ))
    else:
        # The deployment's enabled plugins plus `manual_import` (issue #256).
        sources = default_source_ids()

    # Raises, unlike the per-source check below: this is a malformed REQUEST, not
    # an unaddressable source, so there is no per-entry answer to report and no
    # partial response worth returning.
    if len(sources) > MAX_SOURCES_PER_STATUS_REQUEST:
        raise ValidationError(
            f"Too many sources in request: {len(sources)} exceeds the limit of "
            f"{MAX_SOURCES_PER_STATUS_REQUEST}."
        )

    # One DescribeRule per source, in parallel (E2E F10: the loop was serial, so
    # the response waited for every call in turn). boto3 clients are thread-safe;
    # `map` keeps the request order, which the response dict preserves.
    addressable = [source for source in sources if _is_addressable_source(source)]
    with ThreadPoolExecutor(max_workers=max(1, min(len(addressable), MAX_PARALLEL_RULE_DESCRIBES))) as pool:
        described = dict(zip(addressable, pool.map(_schedule_status, addressable), strict=True))  # pragma: no mutate  map over the same list is always equal-length
    # No rule can exist for a source that is not a plugin, so that entry is the
    # answer `describe_rule` would have given — see `_is_addressable_source` for
    # why that makes it output-identical, and why it must not raise.
    # In a workspace the schedule is still the deployment's one rule (shared by every workspace) and the circuit
    # the workspace's own; the breaker's error text only for its admins.
    circuits = _circuit_states(addressable, include_error=_caller_is_admin())
    # In a workspace, each plugin's newest scheduled run there too (8.00.00): its admins read no system log.
    scheduled = _scheduled_runs(addressable)
    status = {
        source: {
            **described.get(source, {'enabled': False, 'exists': False}),
            'circuit': circuits.get(source, closed_circuit()),
            **({'scheduled_run': scheduled[source]} if source in scheduled else {}),
        }
        for source in sources
    }

    return {'sources': status}


def _scheduled_runs(sources: list[str]) -> dict[str, dict]:
    """In a workspace, each source's newest scheduled run there (``WS#{ws}#SCHEDULED_RUN#{source}``, shared/run_rows.py
    ``scheduled_run_partition``; the row a fanned-out tick's run writes, plugins/_shared/base_ingestor.py
    ``_record_scheduled_run``): ``{status, started_at, completed_at, items_found, errors}`` (``reads`` for web_reviews),
    ``{status: never_run}`` without one (the rows are kept a day). The errors are what a manual run's row carries
    (exception types, one short line per app or page, never an exception's text), for every member as those are.
    Empty without a workspace: the deployment's rows are the migration's, and its admins read the system logs.
    Load: one Query (``Limit`` 1) per source the request names; a failed read degrades that source's entry to
    ``{status: unknown}``, the rest still answer."""
    scope = _request.scope()
    if scope is None:
        return {}
    table = _aggregates()
    if not table:
        return {}
    return {source: _scheduled_run(table, scope, source) for source in sources}


def _scheduled_run(table: Any, scope: WorkspaceScope, source: str) -> dict[str, Any]:
    """One source's newest scheduled run in ``scope`` (``_scheduled_runs``); its row's sort key is no run id."""
    try:
        run = run_status(table, scheduled_run_partition(scope, source), {}, _run_extra, scope)
    except (ClientError, BotoCoreError) as e:
        logger.warning(f"Failed to read the scheduled run of {source}: {type(e).__name__}")
        return {'status': 'unknown'}
    return {field: value for field, value in run.items() if field != 'execution_id'}


# ---------------------------------------------------------------------------
# The web_reviews plugin's learned methods (docs/web-reviews.md, "Learning which method works")
# ---------------------------------------------------------------------------

#: The audit kind of a cleared site record (``AUDIT#WS#{ws}``).
WEB_REVIEW_METHODS_CLEARED: Final = 'web_review_methods_cleared'


def _web_reviews_only(source: str) -> None:
    """A validated ``<source>`` (``_validate_source_parameter``) whose connectors are not review pages (web reviews) has
    no learned methods (400)."""
    if not _is_review_page(source):
        raise ValidationError(f'Source {source} has no learned reading methods')


def _methods_view() -> tuple[Any, Any]:
    """The request's scope and voc-aggregates seen through it (a ``ServiceError`` when the Lambda has no table)."""
    table = _aggregates()
    if table is None:
        raise ConfigurationError('The learned methods are not configured')
    scope = _request.scope()
    return scope, table_view(scope, table)


@app.get("/integrations/<source>/methods")
@tracer.capture_method
def list_review_methods(source: str):
    """The learned reading method of each review site, in the request's workspace (deployment-wide without
    X-Workspace-Id): any member, like the run status. A record names a site and how it was read, no review."""
    _validate_source_parameter(source)
    _web_reviews_only(source)
    scope, view = _methods_view()
    try:
        return methods_answer(view, scope)
    except (ClientError, BotoCoreError) as e:
        logger.warning('Could not read the learned methods', extra={'error_type': type(e).__name__})
        raise ServiceError('Failed to read the learned methods') from e


def _record_methods_cleared(scope: Any, domain: str) -> None:
    """The ``AUDIT#WS#{ws}`` row of a cleared site record, written before the clear (a new row, never an overwrite)."""
    from shared.tables import configured_table, get_workspaces_table

    at = now_iso()
    put_new_audit_row(configured_table(get_workspaces_table(), 'Workspaces'), {
        'pk': audit_key(scope.ws), 'sk': audit_sort_key(at), 'kind': WEB_REVIEW_METHODS_CLEARED,
        'actor': get_caller_subject(app.current_event.raw_event), 'domain': domain, 'at': at})


@app.delete("/integrations/<source>/methods/<domain>")
@tracer.capture_method
def clear_review_method(source: str, domain: str):
    """"Re-check methods": forget what the request's workspace learned of one review site, so its next run tries the
    whole cascade again. Its admins in a workspace (the deployment's admins without X-Workspace-Id); only the
    workspace's own record is reached. In a workspace the clear is audited first (kind ``web_review_methods_cleared``,
    the actor's sub, the site): a row that cannot be written clears nothing."""
    _request.require_request_admin()
    _validate_source_parameter(source)
    _web_reviews_only(source)
    site = domain.strip().lower()
    if not is_site_domain(site):
        raise ValidationError('domain must be a site\'s host name, such as g2.com')
    scope, view = _methods_view()
    try:
        if scope is not None:
            _record_methods_cleared(scope, site)
        cleared = clear_record(view, scope, site)
    except (ClientError, BotoCoreError) as e:
        logger.warning('Could not clear the learned methods', extra={'error_type': type(e).__name__})
        raise ServiceError('Failed to clear the learned methods') from e
    logger.info('Cleared the learned methods of a review site', extra={'cleared': cleared})
    return {'success': True, 'domain': site, 'cleared': cleared}


def _caller_is_admin() -> bool:
    """An admin on the request's path: the deployment's ``admins`` group, or the workspace's admin role."""
    context = _request.context()
    return is_admin(app.current_event.raw_event) if context is None else is_workspace_admin(context)


def refuse_in_workspace() -> None:
    """400 for a request in a workspace (``SCHEDULE_IS_THE_DEPLOYMENTS``): the schedule routes act on the plugin's
    one EventBridge rule, which serves every workspace, so only a deployment-wide request may turn it on or off."""
    if _request.context() is not None:
        raise ValidationError(SCHEDULE_IS_THE_DEPLOYMENTS)


#: The answer of enable and disable for a plugin with no schedule rule (``s3_import``, ``synthetic_reviews``: their
#: manifests declare no ``schedule``, so the ingestion stack creates none).
NO_SCHEDULE: Final = 'This plugin has no schedule: it runs when started (Run now, or an upload for the S3 import).'


def require_schedule(source: str) -> None:
    """400 ``NO_SCHEDULE`` when ``source`` has no schedule rule, before EnableRule or DisableRule is called (which
    answered AccessDenied, a 500, for a rule that does not exist).

    The handler is not told which manifests declare a schedule, so it asks the one place that knows what exists,
    exactly as ``GET /sources/status`` does (``_schedule_status``): the role may describe only the rules the
    ingestion stack created, so a plugin without one is ``exists: False``. A describe that fails otherwise (a
    throttle) is no answer: the toggle goes ahead and reports its own failure, as before."""
    if _schedule_status(source).get('exists') is False:
        raise ValidationError(NO_SCHEDULE)


CIRCUIT_STATE_UNAVAILABLE = 'Failed to retrieve circuit state'


def _circuit_states(sources: list[str], *, include_error: bool) -> dict[str, dict]:
    """Each source's breaker state (`shared/plugin_circuit.py`), one batch read.

    The same per-item boundary as `_schedule_status`: a failed read degrades the
    `circuit` entries (closed, plus `error`) and the schedule half still answers.
    Only ADDRESSABLE sources are read: a query-string value that is not a plugin
    has no breaker, and must not become a DynamoDB key. In a workspace: its own rows only.
    """
    scope = _request.scope()
    try:
        return read_circuits(sources, include_error=include_error, scope=scope)
    except Exception:
        logger.exception("Failed to read circuit breaker state")
        return {source: {**closed_circuit(), 'error': CIRCUIT_STATE_UNAVAILABLE} for source in sources}


def _clear_tripped_circuit(source: str) -> None:
    """Delete *source*'s TRIPPED row (in a workspace: its own), or raise a ServiceError naming what failed."""
    scope = _request.scope()
    try:
        clear_circuit(source, scope)
    except Exception as e:
        logger.exception(f"Failed to reset the circuit breaker for {source}: {e}")
        metrics.add_metric(name="CircuitResetFailed", unit="Count", value=1)
        raise ServiceError('Failed to reset the data source circuit breaker') from e


@app.put("/sources/<source>/enable")
@tracer.capture_method
def enable_source(source: str):
    """Enable a data source schedule.

    Admin-gated and validated — see `run_source`. `source` reaches
    `_build_rule_name`, so an arbitrary value named an EventBridge rule to
    enable. Refused in a workspace (400, `refuse_in_workspace`): use reset there.
    A plugin without a schedule is a 400 (`require_schedule`), before anything is
    cleared or toggled. After the deployment's move into default (the route split,
    7.566.00) it turns the schedule on and leaves the deployment's moved breaker row,
    answering `circuit_reset: false`; while the move cannot be told, a retryable 503.
    """
    _request.require_request_admin()
    refuse_in_workspace()
    _validate_source_parameter(source)
    require_schedule(source)

    # The TRIPPED row first: re-enabling only the schedule left every run skipped
    # at `is_open` until someone deleted the row by hand (pending §8). Both steps
    # are idempotent, so a failure of either is safe to retry. After the move the deployment's breaker row is in the
    # old keys, its family moved into default: it is left, only the shared schedule rule is turned on, and the answer
    # says the breaker was not reset (default's is reset with POST /sources/<source>/reset in default). While the move
    # cannot be told, the retryable 503, before anything is done (shared/deployment_freeze_routes.py).
    moved = deployment_freeze.deployment_moved(reason='write')
    if moved is None:
        raise deployment_freeze.DeploymentMoving
    if not moved:
        _clear_tripped_circuit(source)
    rule_name = _build_rule_name(source)
    try:
        events_client.enable_rule(Name=rule_name)
    except Exception as e:
        logger.exception(f"Failed to enable source {source}: {e}")
        raise ServiceError('Failed to enable data source') from e
    if moved:
        return {'success': True, 'source': source, 'enabled': True, 'circuit_reset': False}
    return {'success': True, 'source': source, 'enabled': True, 'circuit': closed_circuit()}


@app.post("/sources/<source>/reset")
@tracer.capture_method
def reset_source(source: str):
    """Close a tripped circuit breaker WITHOUT turning the schedule back on.

    For an admin who fixed the cause and wants the next manual or scheduled run
    to go ahead, but not necessarily the schedule. Admin-gated and validated like
    `enable_source`: `source` names a DynamoDB key. Answers the source's state
    afterwards — the schedule as `GET /sources/status` reports it, circuit closed.

    In a workspace: its admins, and the workspace's own TRIPPED row only
    (`WS#{ws}#CIRCUIT#{source}`); the deployment's breaker and every other
    workspace's stay as they are, and the shared schedule rule is only described.
    """
    _request.require_request_admin()
    _validate_source_parameter(source)

    _clear_tripped_circuit(source)
    return {'success': True, 'source': source, **_schedule_status(source), 'circuit': closed_circuit()}


@app.put("/sources/<source>/disable")
@tracer.capture_method
def disable_source(source: str):
    """Disable a data source schedule.

    Admin-gated and validated — see `run_source`. This is the direction that
    silently stops ingestion, so leaving it open was a denial-of-data any
    authenticated user could cause. Refused in a workspace (400, `refuse_in_workspace`):
    the rule serves every workspace. A plugin without a schedule is a 400
    (`require_schedule`).
    """
    _request.require_request_admin()
    refuse_in_workspace()
    _validate_source_parameter(source)
    require_schedule(source)

    rule_name = _build_rule_name(source)
    try:
        events_client.disable_rule(Name=rule_name)
    except Exception as e:
        logger.exception(f"Failed to disable source {source}: {e}")
        raise ServiceError('Failed to disable data source') from e
    return {'success': True, 'source': source, 'enabled': False}



# SnapStart (lib/utils/snapstart.ts): the Secrets Manager and EventBridge clients
# are already built at import. Before the snapshot, also parse the plugin defaults,
# the DynamoDB and Lambda model files (the run-status / run routes build that Table
# and client lazily: ~250 ms of model parsing that landed on the first such call
# after every restore) and every route's request model (3.00.00 capacity: the first
# call after a restore ran at 83-93 % CPU). Pure computation: no client, no
# credential, no AWS call. Reseed after restore.
register_snapshot_hooks(_plugin_secret_defaults, botocore_model_warmer('dynamodb', 'lambda'), api_route_warmer(app))
# A `$LATEST` environment (an unqualified invoke: assistant, MCP, agents) is not restored from the
# snapshot; it builds its clients during its own INIT instead (shared/warm_init.py).
warm_at_init(get_dynamodb_resource)


@api_handler
def lambda_handler(event: dict, context: Any) -> dict:
    return app.resolve(event, context)
