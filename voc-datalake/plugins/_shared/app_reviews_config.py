"""
App-review connector configs and review-list helpers (iOS and Android).

Split out of ``app_reviews_utils.py`` (the collection pipeline): reading one app
connector's stored config — including its own ``frequency_minutes`` and ``sort_by``,
which override the plugin's top-level values — and the pure helpers that merge,
order and date the reviews a storefront returned.

A run trusts no stored row (docs/multi-workspace.md → Credentials): an app's store
identifier is checked again here before it reaches the store's host (``ios_app_id``,
``android_package_name``), with the rules the assistant's create card applies.
"""

import json
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, datetime

from _shared.base_ingestor import logger
from shared.radar_brands import radar_stamp
from shared.timestamps import now_iso


def config_radar_brand(cfg: dict) -> str:
    """The Radar brand key an app connector's config names (``""`` = one of our own apps).

    Taken as stored, not re-validated: ``radar_stamp`` sends a malformed one on so the
    queue schema refuses it (fail closed), rather than queueing another brand's reviews
    as our own.
    """
    return radar_stamp(cfg.get("radar_brand")).get("radar_brand_key", "")


# The numeric App Store id (the assistant's card: digits, at most 15).
IOS_APP_ID = re.compile(r"[0-9]{1,15}")
# A Java package name: two or more dot-separated segments, each a letter then letters, digits or "_".
ANDROID_PACKAGE_SEGMENT = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
MAX_ANDROID_PACKAGE_NAME = 255


def ios_app_id(value: object) -> str:
    """*value* as an iOS app's store id, stripped; ``ValueError`` unless it is the numeric App Store id.

    The id goes into the RSS path on the store's host (``itunes_client._rss_path``), so a stored id with a ``/``
    or ``?`` would reach another path there. The error names no value: the log line is the operator's.
    """
    text = str(value if value is not None else "").strip()
    if not IOS_APP_ID.fullmatch(text):
        raise ValueError("app_id is not a numeric App Store id")
    return text


def android_package_name(value: object) -> str:
    """*value* as an Android app's package name, stripped; ``ValueError`` unless it is one (``com.example.app``)."""
    text = str(value if value is not None else "").strip()
    segments = text.split(".")
    if (
        len(text) > MAX_ANDROID_PACKAGE_NAME
        or len(segments) < 2
        or not all(ANDROID_PACKAGE_SEGMENT.fullmatch(segment) for segment in segments)
    ):
        raise ValueError("package_name is not an Android package name")
    return text


def parse_int(value: str | None, default: int, *, allow_zero: bool = False) -> int:
    """Safely parse a non-negative integer from string, returning default on failure.

    Args:
        value: String to parse (``None``, an absent setting, yields *default*).
        default: Fallback when parsing fails or value is out of range.
        allow_zero: When True, 0 is accepted (e.g. frequency_minutes=0 means manual-only).
    """
    if value is None:
        return default
    try:
        parsed = int(value)
    except (ValueError, TypeError):
        return default
    if allow_zero and parsed == 0:
        return 0
    return parsed if parsed > 0 else default


def app_frequency_minutes(cfg: dict) -> int | None:
    """One app connector's own ``frequency_minutes`` (0 = manual runs only).

    ``None`` when the entry does not set a usable one, so the plugin's top-level value
    applies (an entry saved before per-app schedules existed). The connector form saves
    the value as a string ("1440").
    """
    raw = cfg.get("frequency_minutes")
    if raw is None or not str(raw).strip():
        return None
    parsed = parse_int(str(raw).strip(), -1, allow_zero=True)
    return parsed if parsed >= 0 else None


def app_sort_by(cfg: dict) -> str:
    """One app connector's own ``sort_by`` (``""`` = the plugin's top-level value)."""
    return str(cfg.get("sort_by") or "").strip()


def app_entry_fields(cfg: dict) -> dict:
    """The config fields every platform's app entry shares (name, enabled, review cap,
    schedule, sort order, Radar brand); the platform adds its store identifier."""
    return {
        "name": cfg.get("app_name", "").strip(),
        "enabled": cfg.get("enabled", True),
        # An absent cap stringifies to "None", which parse_int rejects → 500.
        "max_reviews_per_run": parse_int(str(cfg.get("max_reviews_per_run")), 500),
        "frequency_minutes": app_frequency_minutes(cfg),
        "sort_by": app_sort_by(cfg),
        "radar_brand": config_radar_brand(cfg),
    }


@dataclass(frozen=True)
class SkippedConnector:
    """A stored app connector the run's checks refused: the store id it names (``""`` when none is a string, so no
    one app's Run now lists it) and its run row line."""

    identifier: str
    line: str


def load_app_configs(
    secrets: dict,
    *,
    platform_label: str,
    legacy_id_key: str,
    from_entry: Callable[[dict], object],
    from_legacy: Callable[[str, str, int], object],
    on_skip: Callable[[SkippedConnector], None] | None = None,
) -> list:
    """Load app configurations from the ``configs`` JSON array, falling back
    to the legacy single-app flat keys (``app_name`` + *legacy_id_key*).

    ``from_entry`` builds one config from an array entry; ``from_legacy`` builds
    the single legacy config from ``(app_name, app_identifier, max_reviews)``.
    Both may raise ``ValueError``/``TypeError`` for an invalid config, which is
    logged and skipped, and handed to *on_skip* as one short line (``skipped_line``)
    with the store id it names (``SkippedConnector``), so the run row can say which
    connector stopped collecting, and a Run now of one app lists only that app's.
    """
    # Try new multi-app format first
    configs_json = secrets.get("configs", "")
    if configs_json:
        try:
            configs_list = json.loads(configs_json) if isinstance(configs_json, str) else configs_json
            if isinstance(configs_list, list):
                result = _entries(configs_list, platform_label, legacy_id_key, from_entry, on_skip)
                if result:
                    return result
        except (json.JSONDecodeError, TypeError) as e:
            logger.warning(f"Failed to parse {platform_label} configs array: {e}")

    # Fallback to legacy single-app flat keys
    app_name = secrets.get("app_name", "").strip()
    app_identifier = secrets.get(legacy_id_key, "").strip()
    max_reviews = parse_int(secrets.get("max_reviews_per_run"), 500)

    if not app_name or not app_identifier:
        return []

    try:
        return [from_legacy(app_name, app_identifier, max_reviews)]
    except (ValueError, TypeError) as e:
        logger.warning(f"Invalid {platform_label} app config: {e}")
        if on_skip is not None:
            on_skip(SkippedConnector(app_identifier, skipped_line(platform_label, app_name, e)))
        return []


def _entries(
    configs_list: list,
    platform_label: str,
    id_key: str,
    from_entry: Callable[[dict], object],
    on_skip: Callable[[SkippedConnector], None] | None,
) -> list:
    """The array's entries ``from_entry`` builds; each one it refuses logged and handed to *on_skip*."""
    result = []
    for cfg in configs_list:
        try:
            result.append(from_entry(cfg))
        except (ValueError, TypeError) as e:
            logger.warning(f"Skipping invalid {platform_label} app config: {e}")
            if on_skip is not None:
                entry = cfg if isinstance(cfg, dict) else {}
                identifier = entry.get(id_key)
                on_skip(
                    SkippedConnector(
                        identifier.strip() if isinstance(identifier, str) else "",
                        skipped_line(platform_label, entry.get("app_name"), e),
                    )
                )
    return result


# A skipped connector's line on the run row: its name and the check's reason, cut (the checks name no value).
MAX_SKIPPED_LINE = 200


def skipped_line(platform_label: str, app_name: object, error: Exception) -> str:
    """The run row's line for a stored app connector the run skipped: which one, and why."""
    name = str(app_name).strip() if isinstance(app_name, str) and app_name.strip() else "(unnamed)"
    return f"{platform_label} app connector {name} skipped: {error}"[:MAX_SKIPPED_LINE]


def merge_reviews_by_composite_id(
    all_reviews: dict[str, dict],
    reviews: Iterable[dict],
    *,
    country: str,
    composite_id_for: Callable[[dict], str | None],
) -> None:
    """Add *reviews* to *all_reviews* keyed by their composite id, keeping the
    first copy of each id and tagging it with the storefront *country*.

    A review for which ``composite_id_for`` returns a falsy id is skipped.
    """
    for review in reviews:
        composite_id = composite_id_for(review)
        if not composite_id:
            continue
        if composite_id not in all_reviews:
            all_reviews[composite_id] = {
                **review,
                "composite_id": composite_id,
                "country": country,
            }


def newest_first(reviews: Iterable[dict], *, date_field: str, cap: int) -> list[dict]:
    """Sort reviews by *date_field* descending (undated last) and cap the list."""
    sorted_reviews = sorted(
        reviews,
        key=lambda r: r.get(date_field) or datetime.min.replace(tzinfo=UTC),
        reverse=True,
    )
    return sorted_reviews[:cap]


def review_created_at(date) -> str:
    """ISO timestamp for a review date that may be a datetime, a string or absent."""
    if date and hasattr(date, "isoformat"):
        return date.isoformat()
    if isinstance(date, str):
        return date
    return now_iso()
