"""A role's Kiro main and backup (7.615.00, slice D2a; the models note's section 6, voc-lead's 04:55 rulings).

Each launchable card names its Kiro defaults, ``model.kiro: {main, backup}`` in Kiro's names (the note's table; the
judgement seats on Opus 5.5 then Sonnet 5.5: a card never names Fable. A judgement seat on Kiro runs Fable through
"Use Fable for the judgement seats" instead, on the Fable model the key's listing names, engineering/judgement_fable.py,
as a person's Fable choice for any role on Kiro does, model_choice.listed_fable;
settled by the owner on 2026-12-26). At a key's listing, the main is
the first of the two the listing has and the backup the second; one not listed is flagged (``not_listed``), and with
neither the role stays on the native harness (``on_kiro`` False). Never a third model, whatever else the listing
holds. Names are matched exactly: they are unverified since the 3.10.2 listing of 12-14 (kiro_pin.KIRO_CHOICES), so a
spelling the listing does not share flags the role and keeps it native, never a guess at what was meant.

Standard library only: the agents API and the runtime both read it.
"""
from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass

__all__ = ['pick']


@dataclass(frozen=True)
class KiroPick:
    """What a role runs on Kiro under one listing: its main and backup (None when not listed) and the card's
    defaults the listing does not have, in the card's order."""

    main: str | None
    backup: str | None
    not_listed: tuple[str, ...]
    on_kiro: bool


def pick(defaults: Mapping[str, str], listed: Collection[str]) -> KiroPick:
    """The role's main and backup from its card's ``defaults`` (``{main, backup}``) and a key's ``listed`` names.
    ValueError for defaults a card cannot hold (validate.py refuses them there): two names, the backup another."""
    main, backup = defaults.get('main'), defaults.get('backup')
    if not main or not backup or main == backup:
        raise ValueError('a card names its Kiro main and another backup')
    order = (main, backup)
    offered = [name for name in order if name in listed]
    return KiroPick(main=offered[0] if offered else None, backup=offered[1] if len(offered) == 2 else None,
                    not_listed=tuple(name for name in order if name not in listed), on_kiro=bool(offered))
