"""The repository hosts' web domains, by a connection's host kind (engineering/connectors: gitlab.com is GitLab's one
host; a self-managed GitLab's domain is its connection's own)."""
from __future__ import annotations

from typing import Final

WEB_HOSTS: Final = {'github': 'github.com', 'gitlab': 'gitlab.com'}
