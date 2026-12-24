"""A run's start under the model check: the models its native-harness roles will run, judged once, at the start.

The start reads the deployment's model check (shared/model_config.py ``check_row_verdicts``: the check's own row
alone, of this release; none with no check yet, another release's row, ``-c modelCheckEnforce=false``, or a read that
failed in a container that has read none, which logs it) and judges, for each role of the flow that runs on the native
harness, the Bedrock model that role would run: the run's choice for every role, else the role's own (the Registry's),
else its card's model (``auto`` too: the native harness runs the card's model for it). A model the check passes runs as
chosen. One it fails falls to the newest model of its own line (its family) that the check passes and this deployment
grants and prices (so its launch can apply it), recorded as that role's own model, and logged. A run's choice covers
every role, Kiro's too, so a fall under one moves it into each role's own: the native roles that fell take their
fallen model, every other role keeps the run's choice as its own, and the run's choice is cleared; Kiro's roles keep
exactly what the person chose. Nothing of a role's line passing refuses the start, in the check's words, before
anything is written. Kiro's roles are not Bedrock's: never judged here (Kiro checks its model when its session
starts), and a start with no native role reads nothing of the check. The supervisor's launches read no check: a run
keeps the model its start chose, and Bedrock judges inside it.
"""
from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass

from engineering.runtime.harness import model_choice
from engineering.runtime.interface import RuntimeRefused
from shared import model_pick


@dataclass(frozen=True)
class Fall:
    """One model the check moved at the start: the ``role``, the model it would have run, the one it runs."""
    role: str
    moved_from: str
    moved_to: str


@dataclass(frozen=True)
class Judged:
    """The start's models after the check: the run's choice, the roles' own, and the falls it made."""
    choice: str
    roles: dict[str, str]
    falls: tuple[Fall, ...]


def refusal(role: str, model: str) -> str:
    """Why a start is refused when no model of a role's line passes the check (its words, then the page to check)."""
    return (f'the {role} would run {model}, and no model of its family passes the model check now: '
            f'{model_pick.NO_MODEL}')


def _passing_in_line(model: str, verdicts: Mapping[str, bool] | None, ranked: Mapping[str, tuple[str, int]],
                     enabled: Collection[str]) -> str | None:
    """``model`` when the check passes it, else the newest model of its line that passes and ``enabled`` holds."""
    walked = model_pick.walk(model, (), verdicts, ranked, enabled, home=model)
    return walked[0] if walked else None


def _falls(choice: str, roles: Mapping[str, str], native: Collection[str], card_models: Mapping[str, str], *,
           verdicts: Mapping[str, bool], ranked: Mapping[str, tuple[str, int]],
           enabled: Collection[str]) -> list[Fall]:
    """Each native role whose model the check fails, with the model it falls to; ``RuntimeRefused`` for one whose
    whole line fails."""
    falls = []
    for role in sorted(native):
        chosen = model_choice.chosen(choice, roles.get(role, ''))
        model = model_choice.bedrock_model(chosen, card_models.get(role, ''))
        if not model or model_pick.usable(verdicts, model):
            continue
        moved = _passing_in_line(model, verdicts, ranked, enabled)
        if moved is None:
            raise RuntimeRefused(refusal(role, model))
        falls.append(Fall(role, model, moved))
    return falls


def judged(choice: str, roles: Mapping[str, str], native: Collection[str], card_models: Mapping[str, str], *,
           every_role: Collection[str], verdicts: Mapping[str, bool] | None, ranked: Mapping[str, tuple[str, int]],
           enabled: Collection[str]) -> Judged:
    """The start's models (``choice`` for every role, ``roles`` each role's own) with each native role's model judged
    by ``verdicts`` (None: no check yet, every model passes): a failing one moved within its line among ``enabled``
    (the models this deployment grants and prices) into that role's own, or ``RuntimeRefused`` naming the role.
    ``native``: the flow's roles on the native harness; ``card_models``: each role's card model, run when it has no
    choice; ``every_role``: the roles a run's choice covers, which keep it as their own when a fall clears it."""
    if verdicts is None:
        return Judged(choice, dict(roles), ())
    falls = _falls(choice, roles, native, card_models, verdicts=verdicts, ranked=ranked, enabled=enabled)
    if not falls:
        return Judged(choice, dict(roles), ())
    moved = {fall.role: fall.moved_to for fall in falls}
    if not choice:
        return Judged('', {**roles, **moved}, tuple(falls))
    # (a run's choice covers every role: it becomes each role's own, the fallen native roles' their fallen model)
    kept = dict.fromkeys(every_role, choice)
    return Judged('', {**kept, **moved}, tuple(falls))
