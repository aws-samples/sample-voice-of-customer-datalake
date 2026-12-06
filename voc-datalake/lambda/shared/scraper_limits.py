"""Bounds on the stored web scraper list (``webscraper_configs`` in the shared API-credentials secret), and its
reserved-name check.

Two admin routes write that value: ``POST /scrapers`` (one scraper at a time) and
``PUT /integrations/webscraper/credentials`` (the whole list). Both apply these bounds, so a typo
or a runaway client cannot lock integration credentials out of the secret, and the URL policy
(``shared.url_policy.scraper_url_error``, one DNS check per URL) runs over a bounded list. Both also refuse a
reserved source id as a new scraper's source: its name, or with no name its URL's host (``reserved_name_error``).
"""
from collections.abc import Mapping
from typing import Any, Final
from urllib.parse import urlparse

from shared.ingest_schemas import stored_source_platform
from shared.source_profiles import reserved_source_use

MAX_SCRAPERS: Final = 50
# The whole `webscraper_configs` value. Secrets Manager caps the secret at 64 KiB
# (`SECRET_STRING_MAX_BYTES`) and integration credentials share it, so scrapers alone may not fill
# it: otherwise scraper configs could lock integration credentials out of the secret.
MAX_WEBSCRAPER_CONFIGS_BYTES: Final = 48 * 1024
MAX_URLS_PER_SCRAPER: Final = 25
INVALID_CONFIGS: Final = 'configs must be a JSON array of scraper configurations'


def scraper_list_error(raw: str, configs: object) -> str | None:
    """Why a whole ``webscraper_configs`` value (``raw``, parsed as ``configs``) must not be stored, else None.

    The list bounds only. ``POST /scrapers`` also checks each scraper's own shape (its id pattern,
    8 KiB per scraper, field lengths) because it stores one edited scraper; for the whole list the
    48 KiB total is what protects the shared secret, and the ingestor ignores what it cannot read.
    """
    if len(raw.encode()) > MAX_WEBSCRAPER_CONFIGS_BYTES:
        return f'configs may be at most {MAX_WEBSCRAPER_CONFIGS_BYTES} bytes'
    if not isinstance(configs, list) or not all(isinstance(config, dict) for config in configs):
        return INVALID_CONFIGS
    if len(configs) > MAX_SCRAPERS:
        return f'At most {MAX_SCRAPERS} scrapers are allowed'
    for config in configs:
        urls = config.get('urls')
        if isinstance(urls, list) and len(urls) > MAX_URLS_PER_SCRAPER:
            return f'A scraper may list at most {MAX_URLS_PER_SCRAPER} urls'
    return None


def _url_hosts(config: Mapping[str, Any]) -> list[str]:
    """The source a scraper with no name gives its items from each URL it fetches: the URL's host as the ingestor
    takes it (plugins/webscraper/ingestor/handler.py ``_scraped_item``: ``urlparse(url).netloc``), for ``urls`` and
    ``base_url`` (pagination adds a query only, so its pages share ``base_url``'s host)."""
    urls = config.get('urls')
    candidates = [*(urls if isinstance(urls, list) else []), config.get('base_url')]
    return [urlparse(url).netloc for url in candidates if isinstance(url, str) and url]


def _stored(source: str) -> str | None:
    """``source`` as an item stores it (shared/ingest_schemas.py ``stored_source_platform``: NFKC, invisible
    characters dropped, trimmed), so a zero-width, padded or full-width spelling of a reserved id is judged as the id
    it lands under; None when the ingest would refuse it (blank, the key separator, too long): no item lands then."""
    try:
        return stored_source_platform(source)
    except ValueError:
        return None


def _sources(config: Mapping[str, Any]) -> list[str]:
    """The source ids ``config``'s items take, as stored: its name when it has one (any value, as the ingestor's
    ``config.get('name', …)`` reads it), else each URL's host."""
    if 'name' in config:
        name = config.get('name')
        raw = [name] if isinstance(name, str) else []
    else:
        raw = _url_hosts(config)
    return [source for source in map(_stored, raw) if source is not None]


def reserved_name_error(config: Mapping[str, Any], stored: Mapping[str, Any] | None) -> str | None:
    """Why ``config`` must not be stored under the source its items would take, else None: a scraper's name is its
    items' source id (``source_platform_override``, plugins/webscraper), and with no name its URL's host is
    (7.338.00's follow-up), and a reserved source id is not a source's to take (shared/source_profiles.py
    ``reserved_source_use``, asked for a scraper: a ``RESERVED_SOURCE_IDS`` folder holds whole-file uploads, a
    ``RECORD_SOURCE_IDS`` partition a job's records, an ``APP_RECORD_SOURCES`` one an app's own items and records).
    A source stays only when ``stored``, the stored scraper with ``config``'s id (each caller finds it with
    ``shared.config_write_guard.find_existing``; None for a new id or a config with no id), already gave its items it.

    Both writers of the list apply it: ``POST /scrapers`` to the one scraper it saves, ``PUT
    /integrations/webscraper/credentials`` to each scraper of the list it saves.
    """
    kept = _sources(stored) if stored is not None else []
    for source in _sources(config):
        use = reserved_source_use(source, scraper=True)
        if not use or source in kept:
            continue
        if 'name' in config:
            return f'The name "{source}" is reserved for {use}; choose another name'
        return ("A scraper with no name takes its URL's host as its source, "
                f'and the host "{source}" is reserved for {use}; give the scraper a name')
    return None
