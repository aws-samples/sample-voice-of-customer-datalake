"""
The web scraper's tests read no site's robots.txt: every page is allowed (`shared/robots_policy.py`
`RobotsPolicy.allows`), unless a test restores the real check (`test_webscraper_robots.py`), as the plugin conftest
does for the workspace status and the freeze. The check itself has its own tests in
`lambda/shared/test/test_robots_policy.py`.
"""
import pytest

from shared.robots_policy import RobotsPolicy


@pytest.fixture(autouse=True)
def robots_txt_allows_every_page(monkeypatch):
    monkeypatch.setattr(RobotsPolicy, 'allows', lambda _self, _url: True)
