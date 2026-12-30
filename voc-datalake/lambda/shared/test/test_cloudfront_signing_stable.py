"""8.00.00: a signed URL is identical for a window, so the browser reuses its cached image.

Before, every API read signed a new URL (its expiry `now + TTL` to the second), so 196 avatar requests carried 196
URLs for 18 objects. The expiry is now rounded DOWN to a multiple of STABLE_WINDOW_SECONDS: never longer than the TTL
(a workspace's link still lasts at most WORKSPACE_LINK_SECONDS), never shorter than the TTL minus one window.
"""
from datetime import UTC, datetime, timedelta
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

import pytest

from shared import cloudfront_signing
from shared.cloudfront_signing import (
    FALLBACK_TTL_SECONDS,
    MIN_ROUNDED_TTL_SECONDS,
    STABLE_WINDOW_SECONDS,
    stable_expiry,
)
from shared.scoped_keys import WORKSPACE_LINK_SECONDS

WS_AVATAR = 'https://d111.cloudfront.net/ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/avatars/persona_1.jpeg'
AVATAR = 'https://d111.cloudfront.net/avatars/persona_1.jpeg'
#: A window's start, and instants across it (seconds after it).
WINDOW_START = datetime(2026, 1, 1, 0, 5, tzinfo=UTC)
OFFSETS = [0, 1, 59, 150, STABLE_WINDOW_SECONDS - 1]


def _signed_at(now: datetime, url: str, **sign_kwargs) -> str:
    with patch.object(cloudfront_signing, 'datetime') as mock_datetime:
        mock_datetime.now.return_value = now
        signed = cloudfront_signing.sign_url(url, **sign_kwargs)
    assert signed is not None
    return signed


def _lasts(now: datetime, url: str, **sign_kwargs) -> int:
    expires = int(parse_qs(urlparse(_signed_at(now, url, **sign_kwargs)).query)['Expires'][0])
    return expires - int(now.timestamp())


@pytest.mark.usefixtures('cdn_signing_configured')
class TestTheSameUrlInsideAWindow:
    @pytest.mark.parametrize('url', [WS_AVATAR, AVATAR], ids=['workspace', 'deployment'])
    def test_every_read_inside_one_window_signs_the_same_url(self, monkeypatch, url):
        monkeypatch.delenv('CDN_SIGNED_URL_TTL_SECONDS', raising=False)
        urls = {_signed_at(WINDOW_START + timedelta(seconds=s), url) for s in OFFSETS}
        assert len(urls) == 1

    def test_the_next_window_signs_a_new_url(self):
        first = _signed_at(WINDOW_START, WS_AVATAR)
        assert _signed_at(WINDOW_START + timedelta(seconds=STABLE_WINDOW_SECONDS), WS_AVATAR) != first


@pytest.mark.usefixtures('cdn_signing_configured')
class TestHowLongALinkLasts:
    @pytest.mark.parametrize('offset', OFFSETS)
    def test_a_workspace_link_lasts_ten_to_fifteen_minutes(self, offset):
        lasts = _lasts(WINDOW_START + timedelta(seconds=offset), WS_AVATAR)
        assert WORKSPACE_LINK_SECONDS - STABLE_WINDOW_SECONDS < lasts <= WORKSPACE_LINK_SECONDS

    @pytest.mark.parametrize('offset', OFFSETS)
    def test_a_deployment_link_keeps_at_least_its_ttl_less_one_window(self, monkeypatch, offset):
        monkeypatch.delenv('CDN_SIGNED_URL_TTL_SECONDS', raising=False)
        lasts = _lasts(WINDOW_START + timedelta(seconds=offset), AVATAR)
        assert FALLBACK_TTL_SECONDS - STABLE_WINDOW_SECONDS < lasts <= FALLBACK_TTL_SECONDS

    def test_a_workspace_link_never_outlasts_the_workspace_cap(self):
        lasts = _lasts(WINDOW_START + timedelta(seconds=7), WS_AVATAR, ttl_seconds=7200)
        assert lasts <= WORKSPACE_LINK_SECONDS


class TestStableExpiry:
    def test_a_short_ttl_keeps_its_exact_expiry(self):
        now = WINDOW_START + timedelta(seconds=7)
        ttl = MIN_ROUNDED_TTL_SECONDS - 1
        assert stable_expiry(now, ttl) == now + timedelta(seconds=ttl)

    def test_the_shortest_rounded_ttl_is_rounded(self):
        now = WINDOW_START + timedelta(seconds=7)
        assert stable_expiry(now, MIN_ROUNDED_TTL_SECONDS) == WINDOW_START + timedelta(seconds=MIN_ROUNDED_TTL_SECONDS)

    def test_the_expiry_is_on_a_window_boundary(self):
        expiry = stable_expiry(WINDOW_START + timedelta(seconds=299), FALLBACK_TTL_SECONDS)
        assert (int(expiry.timestamp()) % STABLE_WINDOW_SECONDS, expiry.tzinfo) == (0, UTC)

    def test_the_window_stays_under_a_third_of_a_workspace_link(self):
        assert MIN_ROUNDED_TTL_SECONDS <= WORKSPACE_LINK_SECONDS
