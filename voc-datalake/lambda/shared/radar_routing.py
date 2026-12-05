"""Processor side of Radar routing: the brand a stamped queue message belongs to (docs/radar.md).

A scraper / web-review target / app connector / CSV upload naming a Radar brand
stamps each message with ``radar_brand_key``. The processor turns that key into
the brand's label through the EFFECTIVE brands (the brand list in ``voc-radar``,
then the legacy source-profile brands, ``shared.radar_brands.effective_brands``).

FAILS CLOSED: an unknown key, or a brand list that cannot be read, raises. The
message is retried by SQS and lands in the DLQ; it is never stored in
``voc-feedback``, where another brand's review would pollute our own numbers.
A key missing from a cached list is looked up once more against a fresh read
before it is refused, so a brand added a moment ago is not dead-lettered.

Each workspace's list is its own (``label``'s ``workspace``, keyword-only since 7.305.00;
shared/radar_keys.py), cached apart from the deployment's and from every other workspace's. The
processor passes a workspace message's scope (since 7.336.00; behind its ``WORKSPACE_RADAR_REVIEWS``, on since
7.337.00).
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterable, Mapping
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared.radar_brands import effective_brands, load_brand_list
from shared.ws_repo import WorkspaceScope

__all__ = ['BrandLabels']

CACHE_SECONDS: Final = 60.0


class UnknownRadarBrandError(Exception):
    """A message names a Radar brand key that no effective brand has; SQS retries it, then the DLQ."""


class RadarBrandListUnavailableError(Exception):
    """The brand list could not be read (or is malformed); SQS retries the message."""


class BrandLabels:
    """``key -> label`` of the effective brands, each workspace's brand list (and the deployment's) read at most
    every ``CACHE_SECONDS``."""

    def __init__(self, ttl: float = CACHE_SECONDS, clock: Callable[[], float] = time.monotonic) -> None:
        self._ttl = ttl
        self._clock = clock
        # The workspace id (None: the deployment's) -> (its brand list, when it was read).
        self._listed: dict[str | None, tuple[list[dict[str, Any]], float]] = {}

    def _brand_list(self, table: Any, scope: WorkspaceScope | None, *, fresh: bool) -> list[dict[str, Any]]:
        now = self._clock()
        ws = None if scope is None else scope.ws
        cached = self._listed.get(ws)
        if fresh or cached is None or now - cached[1] >= self._ttl:
            try:
                listed = load_brand_list(table, workspace=scope)
            except (ClientError, BotoCoreError, ValueError) as exc:
                self._listed.pop(ws, None)
                raise RadarBrandListUnavailableError('The Radar brand list could not be read') from exc
            cached = self._listed[ws] = (listed, now)
        return cached[0]

    def _labels(self, table: Any, profiles: Iterable[Mapping[str, Any]], scope: WorkspaceScope | None, *,
                fresh: bool) -> dict[str, str]:
        listed = self._brand_list(table, scope, fresh=fresh)
        return {brand.key: brand.label for brand in effective_brands(listed, profiles)}

    def label(self, table: Any, profiles: list[Mapping[str, Any]], key: str, *,
              workspace: WorkspaceScope | None) -> str:
        """The label of brand ``key`` in ``workspace`` (the deployment's without one; ``profiles`` must be
        the same workspace's); ``UnknownRadarBrandError`` / ``RadarBrandListUnavailableError`` otherwise."""
        labels = self._labels(table, profiles, workspace, fresh=False)
        if key not in labels:
            labels = self._labels(table, profiles, workspace, fresh=True)
        if key not in labels:
            raise UnknownRadarBrandError(f'No Radar brand has the key {key!r}')
        return labels[key]
