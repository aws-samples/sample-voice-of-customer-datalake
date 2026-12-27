"""The `source_platform` an app connector's reviews are stored under, from its saved config.

``POST /integrations/<source>/apps`` answers it, so a plan's ``create_app_connector`` step outputs it
(``{{s1.source_platform}}``) and a later step's ``sources`` names the source that will hold the connector's
reviews instead of spelling it out by hand:

* an app connector (``capabilities.connectors`` with a ``sourceSuffix``: the iOS and Android app reviews):
  ``<app_name><suffix>`` (``_iOS`` / ``_Android``), the name stripped,
  as each plugin's ``_format_review`` writes ``source_platform_override``, then cleaned as the ingest schema stores
  it (``shared.ingest_schemas.stored_source_platform``: control characters, NFKC, invisible characters). Each
  plugin's test pins its stored key to this.
* a review page (``capabilities.connectors.kind`` ``review_page``: web reviews): the target's ``source_id``, which
  the route mints (``shared.web_review_targets``). It is a stored key already: its pattern is ASCII, which the ingest
  schema leaves as it is.

After a rename it is where the connector's reviews are stored from then on: an app-review connector's reviews already
imported keep the old name's key (a web target keeps its first ``source_id``). None when the config names no source
(no app name, no minted id, another connector) or its reviews could never be stored (a ``#``, too long, not text): the
save route refuses such an app-review connector.
"""
from collections.abc import Mapping
from typing import Final

from shared.ingest_schemas import stored_source_platform
from shared.plugin_capabilities import connector_of, connector_plugins
from shared.web_review_targets import is_web_review_source_id


#: The suffix each app-review plugin puts after the app's name (its manifest's ``capabilities.connectors.sourceSuffix``,
#: shared/plugin_capabilities.py).
def _app_review_suffixes() -> dict[str, str]:
    suffixes: dict[str, str] = {}
    for plugin in connector_plugins():
        connectors = connector_of(plugin)
        if connectors is not None and connectors.source_suffix is not None:
            suffixes[plugin] = connectors.source_suffix
    return suffixes


APP_REVIEW_SUFFIXES: Final = _app_review_suffixes()


def app_source_platform(source: str, app_config: Mapping[str, object]) -> str | None:
    """The source *app_config*'s reviews are stored under, or None (see the module docstring)."""
    connectors = connector_of(source)
    if connectors is not None and connectors.kind == 'review_page':
        source_id = app_config.get('source_id')
        return source_id if is_web_review_source_id(source_id) else None
    suffix = APP_REVIEW_SUFFIXES.get(source)
    name = app_config.get('app_name')
    if suffix is None or not isinstance(name, str) or not name.strip():
        return None
    try:
        stored_source_platform(name.strip())  # a name of invisible characters only: it would store as a bare suffix
        return stored_source_platform(f'{name.strip()}{suffix}')
    except ValueError:
        return None  # its reviews are refused at ingest (or land under no name), so there is no source to name
