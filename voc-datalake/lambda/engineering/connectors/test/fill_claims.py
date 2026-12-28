"""The fill claims in memory (cache.py ``FillClaims``), for the checkout cache's and the dependency cache's fills."""
from __future__ import annotations

from dataclasses import dataclass, field

from engineering.connectors.cache import LEASE_SECONDS, ClaimKey


@dataclass
class FakeClaims:
    """Each claim by its sort key: its holder and when its lease ends (``LEASE_SECONDS`` from its take); every
    release by its holder, recorded with the time its lease then ends."""

    held: dict[str, tuple[str, float]] = field(default_factory=dict)
    released: list[tuple[str, float]] = field(default_factory=list)

    def take(self, key: ClaimKey, holder: str, now: float) -> float | None:
        other = self.held.get(key['sk']['S'])
        if other is not None and other[1] > now:
            return other[1]
        self.held[key['sk']['S']] = (holder, now + LEASE_SECONDS)
        return None

    def release(self, key: ClaimKey, holder: str, until: float) -> None:
        if self.held.get(key['sk']['S'], ('', 0.0))[0] == holder:
            self.held[key['sk']['S']] = (holder, until)
            self.released.append((holder, until))

    @property
    def releasers(self) -> list[str]:
        """Who released a claim, in order."""
        return [holder for holder, _until in self.released]
