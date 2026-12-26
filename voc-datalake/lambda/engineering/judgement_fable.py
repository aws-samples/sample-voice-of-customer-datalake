"""(7.616.00) "Use Fable for the judgement seats": a deployment administrator's setting, off by default (the owner's
2026-12-18 07:35 answer, "ok lets keep those but have the option for customer to choose fable"; voc-lead's 07:25 item 3).

The six judgement seats (``SEATS``: the coordinator, the hunter, the plan, commit and pull request reviewers and the
final go) run Opus 5.5 by their cards, natively and on Kiro (Opus main, Sonnet backup). With the setting on:

- **A seat on the native harness** runs Fable 5.2, only where the deployment runs Fable natively at all
  (``harness_switch.native_models``: 7.614.00's retention resource recorded ``aws_review``, a global inference scope,
  Fable priced). Otherwise it keeps Opus, and the reason is the one Fable's own pick shows (``harness_switch.refusal``).
- **A seat on Kiro** keeps its Kiro pick (its card's Opus main, Sonnet backup), and the reason says why
  (``NATIVE_ONLY``): Fable stays on the native harness by design (8.00.00, the owner's 2026-12-26 decision), where the
  account's Bedrock data retention mode holds its calls, which a kiro-cli session's (Kiro's service's) are not
  (``model_choice.native_only``). Before 8.00.00 a seat on Kiro ran a Fable model the key's listing named; that path
  was removed.
- **A role's own choice wins** (the Registry's per-role model), and a run's choice for every role wins over both, as
  before: the setting is the seats' default only.

The row is the deployment's (``SETTINGS#engineering`` / ``JUDGEMENT_FABLE``: ``{on, by, at}``), written by the agents
API, audited there (shared/agents_engineering_judgement_routes.py); the runtime reads it at a run's first start.
Pure: the row and the environment are passed in (test: engineering/runtime/test/test_judgement_fable.py).
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Final

from engineering.runtime import harness_switch
from engineering.runtime.harness.model_choice import BEDROCK_MODELS, JUDGEMENT_SEATS

__all__ = ['NATIVE_ONLY', 'SEATS', 'SETTING_SK', 'Setting', 'applied', 'read_setting']

#: The judgement seats: the cards whose Kiro main is Opus 5.5 (test_judgement_fable.py holds the two equal), the seats
#: the models note's section 6 named.
SEATS: Final = JUDGEMENT_SEATS
SETTING_SK: Final = 'JUDGEMENT_FABLE'
FABLE: Final = BEDROCK_MODELS['fable']
#: Why a seat on Kiro keeps its Kiro pick with the setting on (by design: the module docstring).
NATIVE_ONLY: Final = ("Fable runs only on the native harness, where the account's Bedrock data retention mode holds "
                      'its calls, so a seat on Kiro keeps its Kiro pick: move the seat to the native harness to run Fable')


@dataclass(frozen=True)
class Setting:
    """The setting as stored: on or off, who set it and when (none: never set, so off)."""

    on: bool = False
    by: str | None = None
    at: str | None = None

    def view(self) -> dict[str, Any]:
        return {'on': self.on, 'by': self.by, 'at': self.at}


def read_setting(item: Mapping[str, Any] | None) -> Setting:
    """The setting's row as stored, or off."""
    if not item:
        return Setting()
    return Setting(on=item.get('on') is True, by=str(item['by']) if item.get('by') else None,
                   at=str(item['at']) if item.get('at') else None)


@dataclass(frozen=True)
class Applied:
    """What the setting does at a start: each seat's choice where it applies, each other seat's reason."""

    choices: dict[str, str] = field(default_factory=dict)
    reasons: dict[str, str] = field(default_factory=dict)


def applied(setting: Setting, env: Mapping[str, str]) -> Applied:
    """Each judgement seat's choice under ``setting`` (the module docstring); off: none."""
    if not setting.on:
        return Applied()
    kiro = harness_switch.kiro_roles(env.get(harness_switch.HARNESS_ENV))
    native_ok = FABLE in harness_switch.native_models(env)
    choices: dict[str, str] = {}
    reasons: dict[str, str] = {}
    for seat in sorted(SEATS):
        if seat in kiro:
            reasons[seat] = NATIVE_ONLY
        elif native_ok:
            choices[seat] = 'fable'
        else:
            reasons[seat] = harness_switch.refusal(FABLE, env)
    return Applied(choices=choices, reasons=reasons)
