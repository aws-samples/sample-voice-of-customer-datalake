"""Source profiles: per-source data-protection and default-tagging policy.

A profile is keyed by the item's ``source_platform`` (a plugin id, ``feedback_form``,
``manual_import`` or an admin-defined import source such as ``support_tickets``), or by that name's key in the id
format when the name is outside it (a scraper's ``Shop Reviews`` binds to ``shop_reviews``, shared/source_keys.py,
8.00.00), and says how that source's feedback is handled: whether PII is kept, redacted or
reduced to derived fields only, how long items are retained, whether the source
is restricted to explicitly granted users, and the dimension values and tags
every item from it starts with. Stored shape (``pk SETTINGS#sources``, ``sk
config`` in the aggregates table)::

    {sources: [{id, label, pii, retention_days, retention_legal_basis, restricted,
                dimension_defaults: {key: value}, tags: [str],
                pii_llm?,                            # true: the model's name and address pass (8.01.00, G122)
                radar_brand?, radar_domains?}],     # Radar sources only (shared.radar_brands)
     default_pii?,                                   # what a source without a profile gets (7.122.00)
     updated_at, updated_by}

A workspace's profiles are ``WS#{ws}#SETTINGS#sources`` (shared/workspace_config.py), read for its items and
requests only; a workspace that saved none has none, never the deployment's: its sources take the defaults below
except that their PII is REDACTED (``WORKSPACE_DEFAULT_PII``, privacy by default). Its profiles set
no retention window and no Radar brand (``workspace_profiles_problem``): voc-retention applies the platform's
windows to every item, a workspace's included (so a workspace's own window would delete nothing), and a profile's
Radar brand is the legacy route: a workspace's scrapers, connectors, review pages and uploads name one of its own
brands instead (7.339.00), the brand list being the source of truth.

**The windows (7.133.00).** ``retention_days`` and ``retention_legal_basis`` live in the platform's retention
defaults, ``PLATFORM#retention`` (shared/retention_defaults.py), not in any profile: ``cached_source_profile_strict``
gives every scope's source, the deployment's and each workspace's, the platform's window for that source, and the
deployment's save writes none (``window_fields_problem``; until the upgrade step strips them a save keeps the stored
ones for the older code, ``carried_windows``). A profile from before the step may still hold the two fields: the
stored row is still validated with them, but no reader takes a window from a profile.

A source without a profile gets ``profile_for``'s defaults: kept forever, not restricted, no defaults, and the
scope's stored ``default_pii`` (7.122.00; a new deployment's row is seeded with ``redact``,
lambda/custom_resources/source_policy_default.py). Absent, it is the scope's legacy default: the deployment's
``allow`` (every deployment made before 7.122.00), a workspace's ``redact``. ``email_intake``, the public inbox, is
never less private than ``redact``. A profile created by a save without ``pii`` starts at the stored default, else
``redact``; a stored one sent without ``pii`` keeps its policy. Validation normalises (every field is present in the
output) and raises ValueError with a client-safe message.

``cached_source_profile_strict`` reads the whole list once per container per
``_CACHE_TTL_SECONDS`` and FAILS CLOSED: every ingestion path uses it, so a
failed read raises ``SourceProfilesUnavailable``
(a 503 ``ServiceUnavailableError``) and the SQS / webhook / HTTP caller retries
instead of ingesting a redact or summary-only source under the allow default.
"""

from __future__ import annotations

import os
import time
from collections.abc import Collection, Mapping
from types import MappingProxyType
from typing import Any, Final, NamedTuple

from shared.app_feedback_tag import RESERVED_MESSAGE, names_app_feedback
from shared.aws import get_dynamodb_resource
from shared.dimension_config import (
    allowed_values,
    as_object,
    bounded_list,
    bounded_text,
    strict_bool,
    validate_tags,
)
from shared.exceptions import ServiceUnavailableError
from shared.legal_basis import required_legal_basis
from shared.logging import logger
from shared.radar_brands import radar_profile_fields
from shared.retention_defaults import (
    WINDOW_FIELDS,
    WINDOW_UNKNOWN,
    cached_state,
    cached_windows_or_none,
    clear_retention_defaults_cache,
    retention_days_of,
    with_platform_window,
)
from shared.source_keys import SOURCE_ID_RE, source_key
from shared.workspace_config import get_config_item
from shared.ws_repo import WorkspaceScope

__all__ = [
    'ID_FORMAT_MESSAGE',
    'NO_SOURCE_SETTINGS',
    'PII_ALLOW',
    'PII_POLICIES',
    'PII_REDACT',
    'PII_SUMMARY_ONLY',
    'SOURCES_SETTINGS_KEY',
    'SOURCE_ID_RE',
    'SourceProfilesUnavailable',
    'SourceSettings',
    'cached_source_profile_strict',
    'clear_source_profiles_cache',
    'default_pii_of',
    'load_source_profiles',
    'load_source_settings',
    'profile_for',
    'reserved_source_use',
    'stored_default_pii',
    'stored_profiles',
    'validate_source_profiles',
    'window_fields_problem',
    'workspace_profiles_problem',
]

SOURCES_SETTINGS_KEY: Final = {'pk': 'SETTINGS#sources', 'sk': 'config'}
#: A workspace's profiles are ``WS#{ws}#SETTINGS#sources`` (shared/workspace_config.py).
SOURCES_KIND: Final = 'sources'

PII_ALLOW: Final = 'allow'
PII_REDACT: Final = 'redact'
PII_SUMMARY_ONLY: Final = 'summary_only'
# A summary-only source keeps derived fields only: these hold (or may quote) the customer's own words or
# identity, so they are never stored for it (the processor drops them; a kept Silver version strips them too).
SUMMARY_ONLY_DROPPED_FIELDS: Final = ('normalized_text', 'direct_customer_quote', 'author', 'title', 'metadata')
#: Ordered from the least to the most private: ``profile_for`` takes the stricter of two by this order.
PII_POLICIES: Final = (PII_ALLOW, PII_REDACT, PII_SUMMARY_ONLY)

MAX_SOURCE_PROFILES: Final = 50
MAX_LABEL_CHARS: Final = 64
# The days' range is shared/retention_defaults.py's, the one rule (``retention_days_of``); SOURCE_ID_RE is
# shared/source_keys.py's, the one source id format.
#: The ids no profile is saved under (7.109.00): ``raw/csv_upload/`` and ``raw/json_upload/`` (a workspace's too) hold
#: whole-file uploads (shared/retention.py ``whole_upload_key``), so a source of either id would archive its items'
#: own copies beside the whole files. A profile stored under one before still loads, and a save that keeps it still
#: saves: only a new one is refused (``validate_source_profiles``' ``stored_ids``). ``manual_import`` and
#: ``feedback_form`` stay sources: their per-item copies are told apart from their whole files by the item.
RESERVED_SOURCE_IDS: Final = frozenset({'csv_upload', 'json_upload'})
#: The ids no source takes because the platform's own jobs (an erasure, retention, a workspace delete) file their
#: records under them as a source, ``AUDIT#tombstone#<id>`` (7.327.00's follow-up for ``asks``, 7.338.00's for the
#: rest). Each is its writer's literal. In voc-aggregates, where a source of that id would keep its items' tombstones
#: in the same partition: ``asks`` (jobs/retention/participants.py ``ASKS_SOURCE``, the asks an erasure by email
#: cleared a sender from); ``memory`` (jobs/workspace_delete/sweeps.py ``STORE_MEMORY``, a workspace delete's
#: memories); ``workspace_projects`` and ``deployment_projects`` (jobs/retention/project_people.py, a project row's or
#: a pin's de-identification); ``workspace_members`` (jobs/retention/members.py, a membership's); ``prioritization``
#: (jobs/retention/board_ballots.py, a ballots erasure's); ``unknown`` (shared/retention.py ``UNKNOWN_SOURCE``, an
#: item that names no source). In another table, so no source's tombstone meets them, but reserved so that one
#: ``AUDIT#tombstone#<id>`` name never stands for two things across the tables: ``participant`` (voc-participants,
#: shared/participants_erasure.py, a participant's erasure) and ``agent_memory_person`` (voc-engineering,
#: engineering/agent_memory/erasure.py, a person erased from the agents' memory). Refused as the whole-file ids are: a
#: new one only, a stored one kept.
RECORD_SOURCE_IDS: Final = frozenset({
    'asks', 'participant', 'memory', 'agent_memory_person', 'workspace_projects', 'deployment_projects',
    'workspace_members', 'prioritization', 'unknown', 'migration_saved_links',
})
#: The ids of an app's own source, under which a job files its records beside that app's items' (7.338.00's
#: follow-up): ``feature_requests`` (the boards: jobs/retention/boards.py ``BOARDS_SOURCE``, whose raw copies an admin
#: opts in to by saving a ``feature_requests`` profile, shared/feature_requests_raw.py) and ``feedback_form`` (the
#: form: jobs/retention/form_tests.py, its test responses' delete records). A source profile under either is the app's
#: own and stays saveable; a new scraper may take neither (``reserved_source_use(…, scraper=True)``): its items would
#: be a second source in the app's tombstone partition and raw folder.
APP_RECORD_SOURCES: Final[Mapping[str, str]] = MappingProxyType({
    'feature_requests': 'the feedback boards', 'feedback_form': 'the feedback form'})


def reserved_source_use(source_id: str, *, scraper: bool = False) -> str | None:
    """What ``source_id`` is reserved for, as the refusals say it ("this id is reserved for ..."), else None.

    ``scraper``: asked for a scraper's source (its name, or its URL's host), which an app's own source id
    (``APP_RECORD_SOURCES``) is reserved against too."""
    if source_id in RESERVED_SOURCE_IDS:
        return 'whole-file uploads'
    if source_id in RECORD_SOURCE_IDS:
        return "the platform's own records"
    return APP_RECORD_SOURCES.get(source_id) if scraper else None


_CACHE_TTL_SECONDS: Final = 300
_ERROR_CACHE_TTL_SECONDS: Final = 30
#: workspace id (None: the deployment) -> ``{profiles, default_pii, expires, failed}`` (``default_pii`` read with
#: ``.get``: an entry without it is a scope that never saved one).
_cache: dict[str | None, dict[str, Any]] = {}


class SourceSettings(NamedTuple):
    """A scope's profiles row as read once: its profiles and its stored ``default_pii`` (None: never saved, so the
    scope's legacy default applies, ``profile_for``)."""

    profiles: list[dict[str, Any]]
    default_pii: str | None


#: A scope with no row, or the stand-in for a failed read.
NO_SOURCE_SETTINGS: Final = SourceSettings([], None)


class SourceProfilesUnavailable(ServiceUnavailableError):
    """The source profiles could not be read, so no ingestion policy can be applied (client-safe message)."""

    def __init__(self) -> None:
        super().__init__('Source settings are temporarily unavailable; please retry shortly')


#: Why an id outside the format is refused (``_source_id``), before the key its source binds through, when it has one.
ID_FORMAT_MESSAGE: Final = 'Source ids must be 1-48 characters of a-z, 0-9, "_" or "-", starting with a letter or digit'


def _source_id(entry: Mapping[str, Any]) -> str:
    """The profile's id, in the id format. A name outside it (a scraper's ``Shop Reviews``) is refused with the key its
    source binds to (``shop_reviews``, shared/source_keys.py): a profile saved under that key applies to the source."""
    source_id = bounded_text(entry, 'id', MAX_LABEL_CHARS, 'Source id')
    if not SOURCE_ID_RE.match(source_id):
        key = source_key(source_id)
        if key is not None:
            raise ValueError(f'{ID_FORMAT_MESSAGE}; a source named "{source_id}" takes the profile id "{key}"')
        raise ValueError(ID_FORMAT_MESSAGE)
    return source_id


def _pii(entry: Mapping[str, Any], what: str, fallback: str = PII_ALLOW) -> str:
    """The profile's policy; ``fallback`` when it names none (a stored row from an old release reads as ``allow``)."""
    raw = entry.get('pii')
    if raw is None:
        return fallback
    if raw not in PII_POLICIES:
        raise ValueError(f'{what} pii must be one of {", ".join(PII_POLICIES)}')
    return raw


def _retention_days(entry: Mapping[str, Any], what: str) -> int | None:
    """None (keep forever) or a whole number of days in range; a DynamoDB Decimal is accepted (the windows' own rule,
    shared/retention_defaults.py ``retention_days_of``)."""
    return retention_days_of(entry.get('retention_days'), what)


def _retention_legal_basis(entry: Mapping[str, Any], what: str, retention_days: int | None,
                           *, required: bool) -> str | None:
    """Why the source's items are deleted after ``retention_days`` (``shared.legal_basis``); None without a period.

    Required on save (``required``) whenever a period is set. A stored profile from
    before 6.00.00 may have a period and no basis: it keeps running, and its audit
    rows say the basis was not recorded.
    """
    if retention_days is None:
        return None
    raw = entry.get('retention_legal_basis')
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        if required:
            raise ValueError(f'{what} retention_legal_basis is required when retention_days is set')
        return None
    return required_legal_basis(raw, f'{what} retention_legal_basis')


def _dimension_defaults(
    entry: Mapping[str, Any], what: str, dimensions_config: list[dict[str, Any]] | None,
) -> dict[str, str]:
    """The profile's default dimension values; checked against the config unless it is None."""
    raw = entry.get('dimension_defaults')
    if raw is None:
        return {}
    if not isinstance(raw, Mapping):
        raise ValueError(f'{what} dimension_defaults must be an object')
    by_key = {dimension['key']: dimension for dimension in dimensions_config or []}
    defaults: dict[str, str] = {}
    for key, value in raw.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise ValueError(f'{what} dimension_defaults must map dimension keys to value names')
        if dimensions_config is None:
            defaults[key] = value
            continue
        if key not in by_key:
            raise ValueError(f'{what} dimension_defaults names an unknown dimension "{key}"')
        if value not in allowed_values(by_key[key]):
            raise ValueError(f'{what} dimension_defaults: "{value}" is not a value of dimension "{key}"')
        defaults[key] = value
    return defaults


def _profile(entry: object, dimensions_config: list[dict[str, Any]] | None, *, strict: bool,
             stored_ids: Collection[str] = (), stored_pii: Mapping[str, str] | None = None,
             new_pii: str = PII_ALLOW) -> dict[str, Any]:
    source = as_object(entry, 'source profile')
    source_id = _source_id(source)
    what = f'Source "{source_id}"'
    if strict and source_id not in stored_ids and (use := reserved_source_use(source_id)):
        raise ValueError(f'{what}: this id is reserved for {use}; choose another id')
    retention_days = _retention_days(source, what)
    try:
        tags = validate_tags(source.get('tags'))
    except ValueError as e:
        raise ValueError(f'{what}: {e}') from e
    if names_app_feedback(tags):
        raise ValueError(f'{what}: {RESERVED_MESSAGE}')
    return {
        'id': source_id,
        'label': bounded_text(source, 'label', MAX_LABEL_CHARS, f'{what} label') or source_id,
        'pii': _pii(source, what, (stored_pii or {}).get(source_id, new_pii)),
        'retention_days': retention_days,
        'retention_legal_basis': _retention_legal_basis(source, what, retention_days, required=strict),
        'restricted': strict_bool(source, 'restricted', False, f'{what} restricted'),
        'dimension_defaults': _dimension_defaults(source, what, dimensions_config),
        'tags': tags,
        # (8.01.00, G122) A name and address pass by the enrichment model for a language Comprehend does not read
        # (shared/pii_llm.py): opt-in, pay per use; present only when on.
        **({'pii_llm': True} if strict_bool(source, 'pii_llm', False, f'{what} pii_llm') else {}),
        # Radar sources (docs/radar.md): present only when the profile tracks another brand.
        **radar_profile_fields(source, what),
    }


def _profiles(value: object, dimensions_config: list[dict[str, Any]] | None, *,
              strict: bool, stored_ids: Collection[str] = (), stored_pii: Mapping[str, str] | None = None,
              new_pii: str = PII_ALLOW) -> list[dict[str, Any]]:
    profiles = [_profile(entry, dimensions_config, strict=strict, stored_ids=stored_ids, stored_pii=stored_pii,
                         new_pii=new_pii)
                for entry in bounded_list(value, MAX_SOURCE_PROFILES, 'source profiles')]
    ids = [profile['id'] for profile in profiles]
    if len(set(ids)) != len(ids):
        raise ValueError('Source ids must be unique')
    return profiles


def validate_source_profiles(value: object, dimensions_config: list[dict[str, Any]],
                             stored_ids: Collection[str] = (), *, stored_pii: Mapping[str, str] | None = None,
                             new_pii: str = PII_REDACT) -> list[dict[str, Any]]:
    """The normalised profiles list, or ValueError with a client-safe message.

    A profile sent without ``pii`` keeps its stored policy (``stored_pii``: id -> the stored profile's ``pii``) when
    it names a stored id, else starts at ``new_pii`` (the scope's stored default, else ``redact``: 7.122.00).

    ``dimension_defaults`` must name configured dimensions and their values
    (exact value names, as the Settings editor offers them), and a profile with
    ``retention_days`` must state its ``retention_legal_basis`` (``shared.legal_basis``). A ``RESERVED_SOURCE_IDS``
    or ``RECORD_SOURCE_IDS`` id is refused unless it is one of ``stored_ids`` (the ids already saved: the PUT replaces
    the whole list, so a list that keeps a profile saved before it was reserved still saves).
    """
    return _profiles(value, dimensions_config, strict=True, stored_ids=stored_ids, stored_pii=stored_pii,
                     new_pii=new_pii)


#: The profile fields a workspace's profile leaves empty: the retention window and its basis, Radar's brand and
#: domains (the module docstring says why).
_WORKSPACE_EMPTY_FIELDS: Final = (('retention_days', 'retention'), ('retention_legal_basis', 'retention'),
                                  ('radar_brand', 'radar'), ('radar_domains', 'radar'))


def _set(value: object) -> bool:
    """Whether a profile field as sent names something (None, a blank string and an empty list name nothing)."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return False
    return not (isinstance(value, list | tuple) and not value)


def workspace_profiles_problem(value: object) -> str | None:
    """Why the profiles sent for a workspace (``value``, the request's list as sent, checked before normalising
    drops a field) cannot be a workspace's (a client-safe message), or None: one that sets a retention window or its
    legal basis, a Radar brand or Radar domains."""
    for entry in value if isinstance(value, list) else []:
        if not isinstance(entry, Mapping):
            continue
        for field, kind in _WORKSPACE_EMPTY_FIELDS:
            if _set(entry.get(field)):
                what = f'Source "{entry.get("id")}"'
                if kind == 'retention':
                    return (f"{what}: retention windows are the platform's retention defaults and apply to every "
                            f"workspace's items, so a workspace profile cannot set {field} (leave it empty)")
                return (f"{what}: a workspace's source profiles name no Radar brand; name it on the scraper, app "
                        f"connector, review page or upload instead (one of the workspace's own Radar brands), so a "
                        f"workspace profile cannot set {field}")
    return None


def window_fields_problem(value: object) -> str | None:
    """Why the deployment's profiles sent (``value``, the request's list as sent) cannot be saved (a client-safe
    message), or None: one that sets a retention window or its legal basis, which live in the platform's retention
    defaults since 7.133.00 and are set through their own route (``PUT /settings/retention-windows``)."""
    for entry in value if isinstance(value, list) else []:
        if not isinstance(entry, Mapping):
            continue
        for field in WINDOW_FIELDS:
            if _set(entry.get(field)):
                return (f'Source "{entry.get("id")}": retention windows are the platform\'s retention defaults, set '
                        f'through PUT /settings/retention-windows, so a source profile cannot set {field}')
    return None


def stored_default_pii(item: Mapping[str, Any]) -> str | None:
    """A profiles row's ``default_pii``: None when absent (never saved), ValueError when outside ``PII_POLICIES``
    (a corrupt row, never read as ``allow``)."""
    raw = item.get('default_pii')
    if raw is None:
        return None
    if not isinstance(raw, str) or raw not in PII_POLICIES:
        raise ValueError(f'default_pii must be one of {", ".join(PII_POLICIES)}')
    return raw


def load_source_settings(table: Any, scope: WorkspaceScope | None = None) -> SourceSettings:
    """The stored profiles of ``scope``'s workspace (the deployment's without one), normalised ([] when none are
    configured), and its stored ``default_pii`` (None when never saved), in one read.

    Uncached and strongly consistent. A DynamoDB error propagates, and so does a
    corrupt row (ValueError, a bad ``default_pii`` included): silently dropping a profile would un-restrict its
    source. ``dimension_defaults`` are NOT re-checked against today's dimensions
    (the dimensions may have changed since the save); every consumer passes them
    through ``resolve_dimensions``. Nor is ``retention_legal_basis`` required: a profile
    saved before 6.00.00 keeps its retention period without one (``shared.legal_basis``).
    """
    item = get_config_item(table, SOURCES_KIND, SOURCES_SETTINGS_KEY, scope)
    return SourceSettings(stored_profiles(item), stored_default_pii(item))


def stored_profiles(item: Mapping[str, Any]) -> list[dict[str, Any]]:
    """A profiles row's profiles as every reader reads them (``load_source_settings``); ValueError on a corrupt one
    (the retention windows' upgrade step reads the windows off the very row it strips, scripts/retention/
    move_windows.py)."""
    return _profiles(item.get('sources'), None, strict=False)


def load_source_profiles(table: Any, scope: WorkspaceScope | None = None) -> list[dict[str, Any]]:
    """``load_source_settings``' profiles alone, for the readers of ids, names, restriction or Radar."""
    return load_source_settings(table, scope).profiles


# Sources whose UNCONFIGURED default is stricter than allow. The public email inbox
# (docs/email-intake.md) redacts until an admin saves a profile for it.
_BUILT_IN_DEFAULTS: Final = {'email_intake': {'label': 'Email inbox', 'pii': PII_REDACT}}
#: The PII policy of a workspace's source that has no profile in that workspace (``profile_for(…, workspace=True)``).
WORKSPACE_DEFAULT_PII: Final = PII_REDACT


def _default_profile(source_id: str) -> dict[str, Any]:
    return {
        'id': source_id, 'label': source_id, 'pii': PII_ALLOW, 'retention_days': None,
        'retention_legal_basis': None, 'restricted': False, 'dimension_defaults': {}, 'tags': [],
        **_BUILT_IN_DEFAULTS.get(source_id, {}),
    }


def default_pii_of(default_pii: str | None, *, workspace: bool = False) -> str:
    """What a scope's source without a profile gets: the stored default, else the scope's legacy default (the
    deployment's ``allow``, a workspace's ``redact``)."""
    return default_pii or (WORKSPACE_DEFAULT_PII if workspace else PII_ALLOW)


def _bound_profile(profiles: list[dict[str, Any]], source_id: str) -> dict[str, Any] | None:
    """The profile ``source_id`` binds to: the one of exactly its id, else the one of its key (shared/source_keys.py:
    a scraper's ``Shop Reviews`` binds to ``shop_reviews``); None when neither is saved."""
    key = source_key(source_id)
    exact = next((profile for profile in profiles if profile.get('id') == source_id), None)
    if exact is not None or key is None or key == source_id:
        return exact
    return next((profile for profile in profiles if profile.get('id') == key), None)


def profile_for(profiles: list[dict[str, Any]], source_id: str, *, default_pii: str | None,
                workspace: bool = False) -> dict[str, Any]:
    """The profile ``source_id`` binds to (``_bound_profile``: its own id, else its name's key; a copy the caller may
    mutate, whose ``id`` is the profile's), or the defaults.

    ``default_pii`` (required, so no caller silently gets the legacy ``allow`` on a new deployment): the scope's
    stored default (``SourceSettings.default_pii``), None when never saved, or None on purpose for a caller that reads
    only a window or a Radar brand. A source without a profile gets it, else the legacy default
    (``default_pii_of``): ``workspace`` (``profiles`` are a workspace's own) REDACTS personal data (privacy by
    default, TENETS.md tenet 6 and D5: a new workspace never stores PII in full just because nobody has saved a
    profile yet); the deployment's stays allow. A built-in default (``email_intake``'s redact) is kept unless the
    scope's is stricter (``PII_POLICIES``' order).
    """
    profile = _bound_profile(profiles, source_id)
    if profile is not None:
        return {
            **_default_profile(str(profile.get('id'))), **profile,
            'dimension_defaults': dict(profile.get('dimension_defaults') or {}),
            'tags': list(profile.get('tags') or []),
            **({'radar_domains': list(profile['radar_domains'])} if 'radar_domains' in profile else {}),
        }
    scope_pii = default_pii_of(default_pii, workspace=workspace)
    built_in = _BUILT_IN_DEFAULTS.get(source_id, {}).get('pii')
    pii = scope_pii if built_in is None else max(scope_pii, built_in, key=PII_POLICIES.index)
    return {**_default_profile(source_id), 'pii': pii}


def clear_source_profiles_cache() -> None:
    """Reset the container cache, every workspace's, and the platform's retention windows' beside it (7.133.00), which
    every profile here is merged with (tests, and the settings Lambda after a save)."""
    _cache.clear()
    clear_retention_defaults_cache()


def _cached_settings(scope: WorkspaceScope | None) -> tuple[SourceSettings, bool]:
    """``(settings, failed)`` of ``scope``'s workspace (the deployment's without one): the cached profiles and stored
    default, and whether they stand in for a failed read. One cache entry per workspace."""
    table_name = os.environ.get('AGGREGATES_TABLE', '')
    if not table_name:
        return NO_SOURCE_SETTINGS, False
    now = time.time()
    entry = _cache.get(None if scope is None else scope.ws)
    if entry is not None and now < entry['expires']:
        return SourceSettings(entry['profiles'], entry.get('default_pii')), entry['failed']
    settings = NO_SOURCE_SETTINGS
    ttl, failed = _CACHE_TTL_SECONDS, False
    try:
        settings = load_source_settings(get_dynamodb_resource().Table(table_name), scope)
    except Exception:
        logger.exception('Source profiles lookup failed; using defaults')
        ttl, failed = _ERROR_CACHE_TTL_SECONDS, True
    _cache[None if scope is None else scope.ws] = {'profiles': settings.profiles, 'default_pii': settings.default_pii,
                                                   'expires': now + ttl, 'failed': failed}
    return settings, failed


def _cached_profiles(scope: WorkspaceScope | None) -> tuple[list[dict[str, Any]], bool]:
    """``(profiles, failed)``: ``_cached_settings``' profiles alone."""
    settings, failed = _cached_settings(scope)
    return settings.profiles, failed


def cached_source_profile_strict(source_id: str, scope: WorkspaceScope | None = None) -> dict[str, Any]:
    """``source_id``'s profile from a per-container cache; raises when the read failed.

    The whole list is read once per ``_CACHE_TTL_SECONDS``; with no ``AGGREGATES_TABLE``
    the defaults apply. The ingestion paths' reader: a source whose policy cannot be
    read is not ingested (nor archived) under the allow default; the caller retries.
    The failed read is cached for ``_ERROR_CACHE_TTL_SECONDS``, so a retry storm does
    not hammer the table.

    The profile is ``scope``'s own (a workspace's: its PII policy, restriction, defaults and tags; when it saved
    none, the workspace default, which redacts PII; and no Radar brand) with the platform's retention window for that
    source (shared/retention_defaults.py, which voc-retention applies to every item, since 7.133.00), never a window
    from a profile: so a raw copy is kept per item, never as a whole file, wherever the window deletes item by item.

    **Absent is not empty**: while the platform's row is absent (the upgrade step has not run) or unreadable, the
    profile is answered with no window and marked unknown (``WINDOW_UNKNOWN``, the reason): its PII policy, which is
    all most callers read, applies as ever, and the one reader for which the window matters, shared/source_policy.py
    ``archive_mode`` (per item with a window, a whole file without), refuses a source that keeps personal data
    (``SourceProfilesUnavailable``, logged and counted as ``RetentionDefaultsMissing``): an upload, the form import
    and a plugin run answer the 503 their caller retries, and the raw-copy writers (shared/raw_copy.py
    ``source_archive_mode``) keep no raw copy, logged, as for an unreadable profile. So no whole file is ever kept for
    a source whose window is unknown. Raises ``SourceProfilesUnavailable`` when the
    profiles cannot be read.
    """
    settings, failed = _cached_settings(scope)
    if failed:
        raise SourceProfilesUnavailable
    profile = profile_for(settings.profiles, source_id, default_pii=settings.default_pii, workspace=scope is not None)
    windows = cached_windows_or_none()
    # (the window is the item's own source's, by its exact id: voc-retention deletes a window's items by that id, so
    # a name bound to a profile by its key never takes the key's window)
    merged = {**with_platform_window({**profile, 'id': source_id}, windows or {}, workspace=scope is not None),
              'id': profile['id']}
    return merged if windows is not None else {**merged, WINDOW_UNKNOWN: cached_state()}


def source_profile_configured(source_id: str, scope: WorkspaceScope | None = None) -> bool:
    """True when an admin has saved a profile ``source_id`` binds to (``_bound_profile``; not just the defaults); raises
    when the read failed, like ``cached_source_profile_strict``. For writers whose copy is opt-in."""
    profiles, failed = _cached_profiles(scope)
    if failed:
        raise SourceProfilesUnavailable
    return _bound_profile(profiles, source_id) is not None
