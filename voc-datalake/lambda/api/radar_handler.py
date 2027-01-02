"""
Radar API Lambda (voc-radar-api) - Handles /radar and /radar/{proxy+} (docs/radar.md).

Other brands, kept apart from our own feedback: everything here reads the ``voc-radar`` table,
plus our aggregates for the "us" side of a comparison (only the categories the caller may see)
and the source profiles. Every signed-in user may read; the brand list, the scan settings, the
Exa key and "Scan now" are admin-only.

Inside a workspace (``X-Workspace-Id``; docs/multi-workspace.md, decision 13) every route acts on that workspace's
Radar: resolved first, before anything else (fresh for a write, from the warm cache for a read), its brand list,
settings, reviews, releases, last scan and version (shared/radar_keys.py, shared/radar_store.py), its source profiles
and its own numbers for the comparison. Its admins change the brand list and settings and start a scan (the
deployment's ``admins`` group grants nothing there), its admins its own Exa key too (shared/radar_exa_routes.py:
the workspace's credentials parameter). A request that names no workspace keeps the deployment's Radar, as before.

Routes:
    GET  /radar                                 brands (with 90-day totals), last scan, settings
    GET  /radar/all?days=                       every brand side by side + one release feed (shared/radar_all.py)
    GET  /radar/brands        PUT /radar/brands (admin)
                                                the effective brands {key, label, domains, origin, sources,
                                                fed_by} /
                                                replace the brand list (shared/radar_brands.py)
    GET  /radar/brands/<brand>?days=            totals, sentiment trend, love / hate themes
    GET  /radar/brands/<brand>/releases?days=   releases timeline with citations
    GET  /radar/brands/<brand>/compare?days=    per category: them against us
    GET  /radar/brands/<brand>/page?days=       the page's one read: {detail, releases (365 d), compare}
    GET  /radar/brands/<brand>/reviews?days=&category=&subcategory=&sentiment=&day=&cursor=&limit=
                                                the reviews themselves, newest first, paged (shared/radar_reviews.py)
    GET  /radar/brands/<brand>/reviews/<feedback_id>
                                                one review with its enrichment (the review modal)
    GET  /radar/settings      PUT /radar/settings (admin)      settings + exa_configured
    PUT / DELETE /radar/settings/exa-key (admin)              the Exa key (shared/radar_exa_routes.py)
    POST /radar/scan (admin) -> 202, starts voc-radar-scan (the last scan is in GET /radar)

A brand is visible only when the caller may see EVERY source tracking it (a restricted Radar
source hides its brand from users without a grant); an invisible or unknown brand is a 404.
"""

import json
import os
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any, Final

from aws_lambda_powertools.event_handler import Response, content_types

from shared import category_access, radar_exa_routes, write_audit
from shared.api import api_handler, create_api_resolver, get_raw_categories_config, validate_int
from shared.aws import get_dynamodb_resource, invoke_lambda_async
from shared.category_access import CategoryScope
from shared.category_gate import scope_in
from shared.data_version import VersionRead, bump_radar_version
from shared.exceptions import ConfigurationError, NotFoundError, ServiceError, ValidationError
from shared.logging import logger, tracer
from shared.model_profile import payload_fields
from shared.plugin_configs import read_all_configs
from shared.project_gate import caller_from_event
from shared.radar_all import all_brands_view
from shared.radar_brand_guard import guard_brand_list
from shared.radar_brands import (
    RadarBrand,
    brand_key,
    brand_view,
    effective_brands,
    load_brand_list,
    sources_naming,
    validate_brand_list,
)
from shared.radar_exa_routes import FAILED_WORKSPACE, settings_view
from shared.radar_keys import radar_settings_key, scan_key
from shared.radar_ours import visible_own_sources
from shared.radar_releases import list_releases
from shared.radar_reviews import review_detail_view, reviews_page, stored_review
from shared.radar_settings import validate_settings
from shared.radar_views import (
    compare,
    configured_category_names,
    counted_totals,
    ours_visible,
    themes,
    window,
)
from shared.request_body import json_body_value
from shared.request_workspace import (
    request_workspace,
    require_settings_admin,
    route_scope,
    route_workspace,
)
from shared.response_cache import memoized_route, request_versions
from shared.scoped_keys import named_in
from shared.source_profiles import load_source_profiles
from shared.tables import cached_table as _table
from shared.tables import get_aggregates_table
from shared.timestamps import now_iso
from shared.warm_init import warm_at_init
from shared.workspace_config import get_scoped_item
from shared.ws_repo import WorkspaceScope, ws_table

RADAR_TABLE = os.environ.get('RADAR_TABLE', '')
RADAR_SCAN_FUNCTION = os.environ.get('RADAR_SCAN_FUNCTION', '')
DEFAULT_DAYS: Final = 90
MAX_DAYS: Final = 365
DEFAULT_RELEASE_DAYS: Final = 365
MAX_RELEASES: Final = 50
BRAND_NOT_FOUND: Final = 'Radar brand not found'
# The scan outcome the page shows (never `requested_by`).
_SCAN_TEXT_FIELDS: Final = ('status', 'mode', 'reason', 'started_at', 'finished_at')
_SCAN_COUNT_FIELDS: Final = ('brands', 'queries', 'added', 'merged')

app = create_api_resolver()


def workspace_middleware(app, next_middleware):
    """Every route acts in the workspace the request names: resolved first (fresh for a write, so a removed member
    or a demoted admin changes nothing there; a read from the warm cache), kept for the route in the request's
    context. None for a request that names none: the deployment's Radar."""
    context = request_workspace(app.current_event.raw_event, FAILED_WORKSPACE,
                                fresh=app.current_event.http_method != 'GET')
    app.append_context(workspace=context)
    return next_middleware(app)


app.use(middlewares=[workspace_middleware])
# Every accepted write gets its write audit row, in the request's workspace or the deployment's voc-aggregates
# (D4, G139, shared/write_audit.py), beside the brand list's updated_by stamp; never a search key.
audit_writes = write_audit.middleware(tables={'/': 'AGGREGATES_TABLE'})
app.use(middlewares=[audit_writes])
app.include_router(radar_exa_routes.app)


def _workspace() -> WorkspaceScope | None:
    return route_scope(app)


def get_radar_table() -> Any:
    """The voc-radar table resource, or 500 when the deployment did not configure it."""
    if not RADAR_TABLE:
        raise ConfigurationError('Radar table not configured')
    return _table(get_dynamodb_resource(), RADAR_TABLE)


def _radar_table_now() -> Any:
    """``get_radar_table`` looked up at call time (a test patching it reaches the router too)."""
    return get_radar_table()


radar_exa_routes.bind_radar_table(_radar_table_now)


def _aggregates() -> Any:
    if (table := get_aggregates_table()) is None:
        raise ConfigurationError('Aggregates table not configured')
    return table


def _scope() -> CategoryScope:
    """The caller's scope, resolved once per request (the resolver context is cleared after each one)."""
    scope = app.context.get('category_scope')
    if not isinstance(scope, CategoryScope):
        # Inside a workspace, its categories and restricted sources, where its admin role (never the deployment's
        # `admins` group) sees everything (shared/category_gate.py ``scope_in``).
        scope = scope_in(caller_from_event(app.current_event.raw_event), _aggregates(), route_workspace(app))
        app.append_context(category_scope=scope)
    return scope


def _versions() -> VersionRead:
    """Data + config (ours, for the comparison and the brands' profiles) + Radar versions: one BatchGetItem."""
    return request_versions(app, _aggregates(), get_radar_table(), scope=_workspace())


# Opt-in warm-container memo for the read routes (shared/response_cache.py, docs/caching.md), keyed per workspace.
_memoized = memoized_route(app, scope=_scope, versions=_versions, workspace=_workspace)


def _profiles() -> list[dict[str, Any]]:
    workspace = _workspace()
    try:
        return load_source_profiles(_aggregates()) if workspace is None else load_source_profiles(_aggregates(),
                                                                                                  workspace)
    except ValueError as exc:
        raise ServiceError('The source settings are invalid. Ask an admin to save them again.') from exc


def _visible_brands(scope: CategoryScope, brands: list[RadarBrand] | None = None) -> list[RadarBrand]:
    """The effective brands (the brand list, then legacy profile brands) the caller may see.

    A listed brand no profile names has no sources, so every signed-in user sees it.
    ``brands`` is the effective list when the caller already read it (read here otherwise).
    """
    return [brand for brand in (_effective_brands() if brands is None else brands)
            if all(category_access.admits_source(scope, source) for source in brand.sources)]


def _effective_brands() -> list[RadarBrand]:
    try:
        workspace = _workspace()
        listed = load_brand_list(get_radar_table(), workspace=workspace)
    except ValueError as exc:
        raise ServiceError('The Radar brand list is invalid. Ask an admin to save it again.') from exc
    return effective_brands(listed, _profiles())


def _brand(scope: CategoryScope, key: str, brands: list[RadarBrand] | None = None) -> RadarBrand:
    for brand in _visible_brands(scope, brands):
        if brand.key == key:
            return brand
    raise NotFoundError(BRAND_NOT_FOUND)


def _days(default: int = DEFAULT_DAYS) -> int:
    params = app.current_event.query_string_parameters or {}
    return validate_int(params.get('days'), default=default, min_val=1, max_val=MAX_DAYS)


def _last_scan(table: Any) -> dict[str, Any] | None:
    workspace = _workspace()
    if not (item := get_scoped_item(table, scan_key('LAST', workspace=workspace), workspace)):
        return None
    view: dict[str, Any] = {key: str(item[key]) for key in _SCAN_TEXT_FIELDS if key in item}
    view.update({key: int(item[key]) for key in _SCAN_COUNT_FIELDS if key in item})
    return view


def _with_fed_by(body: dict[str, Any]) -> dict[str, Any]:
    """``body`` with each brand's ``fed_by`` (G228): the scope's saved scrapers, app connectors and review pages that
    name it, each "name (plugin)" (shared/radar_brands.py ``sources_naming``), read fresh with one Query of the
    workspace's config rows, outside the memo (a source's save moves no version the memo keys on). None outside a
    workspace, by design: the deployment's sources live in the shared secret, which this API never reads (tenet 6).
    A new dict: a memoized body is never changed in place."""
    workspace = _workspace()
    configs = None if workspace is None else read_all_configs(ws_table(workspace, _aggregates()))
    brands = [{**brand, 'fed_by': None if configs is None else sources_naming(configs, {str(brand['key'])})}
              for brand in body['brands']]
    return {**body, 'brands': brands}


@app.get('/radar')
@tracer.capture_method
def overview():
    """Every brand the caller may see (``fed_by`` included), its 90-day totals, the last scan and the settings."""
    return _with_fed_by(_overview())


@_memoized
def _overview() -> dict[str, Any]:
    table = get_radar_table()
    days = window(DEFAULT_DAYS, datetime.now(UTC).date())
    scope = _scope()
    brands = [{**brand_view(brand), **counted_totals(table, brand.key, *days, scope, with_trend=False,
                                                     workspace=_workspace())}
              for brand in _visible_brands(scope)]
    return {'brands': brands, 'last_scan': _last_scan(table), 'settings': settings_view(table, workspace=_workspace())}


@app.get('/radar/all')
@tracer.capture_method
@_memoized
def all_brands():
    """The "All brands" view: every visible brand's totals and latest release over ``days``, one release feed."""
    scope = _scope()
    return all_brands_view(get_radar_table(), _visible_brands(scope), scope, _days(), datetime.now(UTC).date(),
                           workspace=_workspace())


def _admin_body(validate: Callable[[object], Any]) -> Any:
    """Admin only (the workspace's admins inside one): the request body through ``validate`` (its ValueError is
    the 400)."""
    require_settings_admin(app.current_event.raw_event, route_workspace(app))
    try:
        return validate(json_body_value(app))
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc


def _put_signed(item: dict[str, Any]) -> None:
    """Write one settings row with who saved it and when (through the workspace's view inside one)."""
    caller = caller_from_event(app.current_event.raw_event)
    signed = {**item, 'updated_at': now_iso(), 'updated_by': caller.username or caller.subject}
    workspace = _workspace()
    if workspace is None:
        get_radar_table().put_item(Item=signed)
    else:
        ws_table(workspace, get_radar_table()).put_item(signed)


def _bump() -> None:
    """The Radar version changed: the deployment's, or the workspace's own counter."""
    bump_radar_version(get_radar_table(), _workspace())


@app.get('/radar/brands')
@tracer.capture_method
def list_brands():
    """The effective brands the caller may see: the brand list, then legacy profile brands (``origin``), each with
    the sources that feed it (``fed_by``)."""
    return _with_fed_by(_listed_brands())


@_memoized
def _listed_brands() -> dict[str, Any]:
    return {'brands': [brand_view(brand) for brand in _visible_brands(_scope())]}


@app.put('/radar/brands')
@tracer.capture_method
def put_brands():
    """Admin: replace the brand list (Administration -> Sources -> Radar). Stored reviews are never deleted. In a
    workspace a brand its saved sources still name cannot be dropped, and a source being saved to name a brand this
    save drops cannot slip past it (shared/radar_brand_guard.py, 8.00.00): the guard is written first, the list
    second."""
    brands = _admin_body(validate_brand_list)
    if (workspace := _workspace()) is not None:
        guard_brand_list(ws_table(workspace, _aggregates()), {brand_key(entry['label']) for entry in brands},
                         _listed_keys(workspace))
    _put_signed({**radar_settings_key('brands', workspace=workspace), 'brands': brands})
    _bump()
    logger.info('Radar brand list saved', extra={'brands': len(brands)})
    return {'success': True, **list_brands()}


def _listed_keys(workspace: WorkspaceScope) -> set[str]:
    """The brand keys the workspace's stored list holds (none when it is malformed: a save repairs it)."""
    try:
        return {brand_key(entry['label']) for entry in load_brand_list(get_radar_table(), workspace=workspace)}
    except ValueError:
        return set()


def _detail_body(scope: CategoryScope, brand: RadarBrand, days: int) -> dict[str, Any]:
    table = get_radar_table()
    start, end = window(days, datetime.now(UTC).date())
    return {
        'brand': brand_view(brand), 'days': days,
        **counted_totals(table, brand.key, start, end, scope, with_trend=True, workspace=_workspace()),
        **themes(table, brand.key, start, end, scope, workspace=_workspace()),
    }


def _releases_body(brand: RadarBrand, days: int) -> dict[str, Any]:
    start, _ = window(days, datetime.now(UTC).date())
    return {'brand': brand_view(brand), 'days': days,
            'releases': list_releases(get_radar_table(), brand.key, start, MAX_RELEASES, brand.citation_match,
                                      workspace=_workspace())}


def _compare_body(scope: CategoryScope, brands: list[RadarBrand], brand: RadarBrand, days: int) -> dict[str, Any]:
    """``brands``: the effective list (its sources tell whether "ours" may include a Radar source)."""
    start, end = window(days, datetime.now(UTC).date())
    aggregates = _aggregates()
    workspace = _workspace()
    raw = get_raw_categories_config(aggregates, workspace=workspace)
    categories = configured_category_names(raw)
    radar_sources = [source for each in brands for source in each.sources]
    # A caller whose source rule hides one of our sources: "ours" over the sources it may see (8.00.00, G226).
    sources = None if ours_visible(scope, radar_sources) else visible_own_sources(
        aggregates, scope, radar_sources, start, end, workspace=workspace)
    return {'brand': brand_view(brand), 'days': days,
            **compare(get_radar_table(), aggregates, brand.key, categories, start, end, scope,
                      ours_available=True, workspace=workspace, ours_sources=sources)}


@app.get('/radar/brands/<brand_key>')
@tracer.capture_method
@_memoized
def brand_detail(brand_key: str):
    """One brand's totals, daily sentiment trend and love / hate themes over ``days``."""
    scope = _scope()
    return _detail_body(scope, _brand(scope, brand_key), _days())


@app.get('/radar/brands/<brand_key>/releases')
@tracer.capture_method
@_memoized
def brand_releases(brand_key: str):
    """The brand's releases filed in the last ``days`` (365 by default), newest first, with citations."""
    return _releases_body(_brand(_scope(), brand_key), _days(DEFAULT_RELEASE_DAYS))


@app.get('/radar/brands/<brand_key>/compare')
@tracer.capture_method
@_memoized
def brand_compare(brand_key: str):
    """Per category (our taxonomy), the brand's sentiment and volume against ours."""
    scope = _scope()
    # ONE read of the brand list and the source profiles serves both the lookup and the sources.
    brands = _effective_brands()
    return _compare_body(scope, brands, _brand(scope, brand_key, brands), _days())


@app.get('/radar/brands/<brand_key>/page')
@tracer.capture_method
@_memoized
def brand_page(brand_key: str):
    """The Radar page's ONE read for a brand: ``{detail, releases, compare}`` over ``days``.

    The page asked for the three views at once, so a cold function took a second cold start for
    the request a busy environment could not take (docs/caching.md, "First load"). Releases keep
    their own 365-day window, as ``/releases`` without ``days``.
    """
    scope = _scope()
    brands = _effective_brands()
    brand = _brand(scope, brand_key, brands)
    days = _days()
    return {'detail': _detail_body(scope, brand, days), 'releases': _releases_body(brand, DEFAULT_RELEASE_DAYS),
            'compare': _compare_body(scope, brands, brand, days)}


@app.get('/radar/brands/<brand_key>/reviews')
@tracer.capture_method
@_memoized
def brand_reviews(brand_key: str):
    """The brand's reviews, newest first, filtered (category, subcategory, sentiment, day) and paged."""
    scope = _scope()
    brand = _brand(scope, brand_key)
    params = app.current_event.query_string_parameters or {}
    try:
        page = reviews_page(get_radar_table(), brand.key, scope, params, window(_days(), datetime.now(UTC).date()),
                            workspace=_workspace())
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    return {'brand': brand_view(brand), **page}


@app.get('/radar/brands/<brand_key>/reviews/<feedback_id>')
@tracer.capture_method
def brand_review(brand_key: str, feedback_id: str):
    """One review of the brand, with its enrichment (the review modal); 404 when absent or out of scope."""
    scope = _scope()
    brand = _brand(scope, brand_key)
    item = stored_review(get_radar_table(), brand.key, feedback_id, workspace=_workspace())
    if item is None or not category_access.admits_item(scope, item):
        raise NotFoundError('Radar review not found')
    return {'brand': {'key': brand.key, 'label': brand.label}, 'review': review_detail_view(item)}


@app.get('/radar/settings')
@tracer.capture_method
def get_settings():
    return {'settings': settings_view(get_radar_table(), workspace=_workspace())}


@app.put('/radar/settings')
@tracer.capture_method
def put_settings():
    """Admin: cadence, max_brands, query_cap (Settings -> Radar)."""
    settings = _admin_body(validate_settings)
    _put_signed({**radar_settings_key('config', workspace=_workspace()), **settings})
    _bump()
    return {'success': True, 'settings': settings}


def _scan_brand_from_body(body: object, brands: list[RadarBrand]) -> str | None:
    """The one brand ``{brand}`` asks to scan (404 when not visible), or None for every brand."""
    if body is None:
        return None
    if not isinstance(body, dict):
        raise ValidationError('Request body must be a JSON object')
    if (key := body.get('brand')) is None:
        return None
    if not isinstance(key, str):
        raise ValidationError('brand must be a Radar brand key')
    if not any(brand.key == key for brand in brands):
        raise NotFoundError(BRAND_NOT_FOUND)
    return key


@app.post('/radar/scan')
@tracer.capture_method
def start_scan():
    """Admin: "Scan now" for every brand (or ``{brand}``), ignoring the cadence; 202 while it runs. Inside a
    workspace its admins', and the scan is the workspace's (the event names it)."""
    require_settings_admin(app.current_event.raw_event, route_workspace(app))
    if not RADAR_SCAN_FUNCTION:
        raise ConfigurationError('Radar scan worker not configured')
    caller = caller_from_event(app.current_event.raw_event)
    brands = _visible_brands(_scope())
    brand = _scan_brand_from_body(json_body_value(app), brands)
    if not brands:
        raise ValidationError('No Radar brand yet: add the brands to track in Administration → Sources → Radar first')
    # The event names the request's workspace (shared/scoped_keys.py ``named_in``, from its resolved scope).
    payload = {'mode': 'manual', 'requested_by': caller.subject, **payload_fields(), **({'brand': brand} if brand else {})}
    invoke_lambda_async(RADAR_SCAN_FUNCTION, named_in(payload, _workspace()))
    logger.info('Radar scan started', extra={'brand': brand or '*'})
    return Response(status_code=202, content_type=content_types.APPLICATION_JSON,
                    body=json.dumps({'success': True, 'status': 'started', 'brand': brand}))


# Build the AWS clients during INIT, not on the first request (shared/warm_init.py).
warm_at_init(get_dynamodb_resource)


@api_handler
def lambda_handler(event: dict, context: Any) -> dict:
    """Main Lambda handler."""
    return app.resolve(event, context)
