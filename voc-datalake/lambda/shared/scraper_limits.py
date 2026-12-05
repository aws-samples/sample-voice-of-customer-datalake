"""Bounds on the stored web scraper list (``webscraper_configs`` in the shared API-credentials secret), and its
reserved-name check.

Two admin routes write that value: ``POST /scrapers`` (one scraper at a time) and
``PUT /integrations/webscraper/credentials`` (the whole list). Both apply these bounds, so a typo
or a runaway client cannot lock integration credentials out of the secret, and the URL policy
(``shared.url_policy.scraper_url_error``, one DNS check per URL) runs over a bounded list. Both also refuse a
reserved source id as a new scraper name (``reserved_name_error``).
"""
from collections.abc import Mapping
from typing import Any, Final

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


def reserved_name_error(config: Mapping[str, Any], stored: Mapping[str, Any] | None) -> str | None:
    """Why ``config`` must not be stored under its name, else None: a scraper's name is its items' source id
    (``source_platform_override``, plugins/webscraper), and a reserved source id is not a source's to take
    (shared/source_profiles.py ``reserved_source_use``: a ``RESERVED_SOURCE_IDS`` folder holds whole-file uploads,
    a ``RECORD_SOURCE_IDS`` partition an erasure's records). The name stays only when ``stored``, the stored scraper
    with ``config``'s id (each caller finds it with ``shared.config_write_guard.find_existing``; None for a new id or
    a config with no id), already had it.

    Both writers of the list apply it: ``POST /scrapers`` to the one scraper it saves, ``PUT
    /integrations/webscraper/credentials`` to each scraper of the list it saves.
    """
    name = config.get('name')
    kept = stored is not None and stored.get('name') == name
    use = reserved_source_use(name) if isinstance(name, str) else None
    if use and not kept:
        return f'The name "{name}" is reserved for {use}; choose another name'
    return None
