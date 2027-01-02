"""The Kiro CLI's pin, shared by both sides of the Kiro switch (7.53.00): the harness in each agent image
(``kiro.py``, which checks the installed CLI) and the Lambdas that launch an agent on it or check that it can
run (``runtime/harness_switch.py``, ``readiness_aws.py``, ``engineering/model_choices.py``). Standard library only
(and ``effort.py``, which is too), so the Lambdas that import it never load the image-only harness."""
from __future__ import annotations

import re
from typing import Final

from engineering.runtime.harness.effort import CLAUDE_EFFORT
from shared.workspace_ids import WORKSPACE_ID_TEXT

#: The one kiro-cli the images install (templates/orchestration/images/common/install-kiro.sh, at its published
#: sha256), and the version the harness accepts (``kiro.check``; the launch's argv names it: runtime/harness_switch.py).
#: 7.615.00: 3.12.0 (the owner's 2026-12-17 21:50, "do the bump and thats it": a pin, no self-update and no job
#: proposing bumps; 3.5.0 since 7.58.01, 3.4.0 before): its kirocli-aarch64-linux-musl.tar.gz sha256 8a2cb33e…400e and
#: size 140,363,521 as https://prod.download.cli.kiro.dev/stable/index.json lists them (read by the Mac VoC 2026-12-17
#: ~21:50, the index's 3.5.0 entry still the old pin exactly). Within the owner's "3.10.3 or later": API-key sessions
#: take the key owner's fallback models (a V3 session only: every launch names ``--agent-engine=v3``), and the
#: transcript names the model that answered each turn. Not yet run with a key: the first live session and listing on
#: b- are its check (the credit meter's v3 ``turn_completion`` was last checked live on 3.5.0, kiro.py).
KIRO_CLI_VERSION: Final = '3.12.0'
#: The key parameter: ``/voc/engineering-kiro/api-key``, or ``/<prefix>-voc/…`` on a prefixed one (7.58.00: beside the
#: connections' ``/voc/engineering/``, outside every grant on it; lib/stacks/engineering-kiro.ts); since 8.00.00 a
#: workspace's own, ``/voc/engineering-kiro/ws/<workspace id>/api-key`` (shared/engineering_parameters.py
#: ``scoped_name``). The old ``/voc/engineering/_kiro/api-key`` is refused: the launch says no key parameter is named.
KEY_PARAMETER_RE: Final = re.compile(
    rf'/(?:[a-z0-9][a-z0-9-]{{0,40}}-)?voc/engineering-kiro/(?:ws/{WORKSPACE_ID_TEXT}/)?api-key\Z')
#: A Claude model's Bedrock id (``global.anthropic.claude-sonnet-5-5``, ``…claude-haiku-4-5-20251001-v1:0``): its family,
#: its major and its minor version.
CLAUDE_MODEL_RE: Final = re.compile(
    r'(?:[a-z]+\.)?anthropic\.claude-(opus|sonnet|haiku)-(\d+)(?:-(\d))?(?:-\d{8}-v\d+:\d+)?\Z')
#: (7.58.00) The named model choices (``model_choice.py``) by Kiro's names: ``auto`` is Kiro choosing per task.
#: (7.615.00) These names, and the cards' Kiro defaults (``model.kiro``), are unverified since the 3.10.2 listing of
#: 12-14: a key's listing is matched by them exactly (engineering/kiro_models.py), so a name the listing spells
#: otherwise keeps its role native until this map's line is fixed (voc-lead's 2026-12-18 04:55).
#: (7.607.00) ``sol``, ``terra``, ``luna``: GPT 5.6 by the names ``kiro-cli chat --list-models`` gives them (kiro-cli
#: 3.10.2, 2026-12-14; whether the pinned 3.12.0 lists them is not checked: Kiro checks the model when the
#: session starts, and refuses one it does not offer, ``harness/kiro.py`` ``ModelRefused``). Kiro-only
#: (``model_choice.KIRO_ONLY``). Fable is not one: its Kiro name is the one the key's listing gives (8.00.00, a
#: person's ``fable`` on Kiro and a judgement seat's alike, ``model_choice.listed_fable``; the seat's through
#: engineering/judgement_fable.py, ``model_choice.KIRO_FABLE``).
KIRO_CHOICES: Final = {'auto': 'auto', 'opus': 'claude-opus-5.5', 'sonnet': 'claude-sonnet-5.5',
                       'haiku': 'claude-haiku-5.5', 'sol': 'gpt-5.6-sol', 'terra': 'gpt-5.6-terra',
                       'luna': 'gpt-5.6-luna'}


def kiro_model(model_id: str, *, chosen: bool = False) -> str | None:
    """Kiro's name for the Claude model ``model_id`` names (``claude-sonnet-5.5``, as ``kiro-cli chat --list-models``
    lists it), so a session on Kiro runs the model its skill names rather than Kiro's default (``auto``, a model
    Kiro picks per task); None for any other model. A model a person chose (7.58.00, ``chosen``: a model choice) is
    also a named choice's Kiro name, or else any other id as it is (another model: Kiro checks it when the session
    starts); None for none."""
    if chosen and model_id in KIRO_CHOICES:
        return KIRO_CHOICES[model_id]
    found = CLAUDE_MODEL_RE.fullmatch(model_id)
    if found is None:
        return (model_id or None) if chosen else None
    family, major, minor = found.groups()
    return f'claude-{family}-{major}' + (f'.{minor}' if minor else '')


#: Each Claude model's effort by its Kiro name (``effort.CLAUDE_EFFORT``'s models by ``kiro_model``): a session runs at
#: the effort of the model it asked for (``kiro.py`` ``_KiroRun.choose_effort``), and a card's effort reaches only a
#: model named here (``engineering/model_choices.py`` ``effort_applies``). Here, beside the pin, so that Lambda reads
#: it without loading the image-only ``kiro.py``.
KIRO_EFFORT: Final = {name: level for model, level in CLAUDE_EFFORT.items() if (name := kiro_model(model))}
