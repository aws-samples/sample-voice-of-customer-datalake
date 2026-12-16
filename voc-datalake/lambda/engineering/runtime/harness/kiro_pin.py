"""The Kiro CLI's pin, shared by both sides of the Kiro switch (7.53.00): the harness in each agent image
(``kiro.py``, which checks the installed CLI) and the Lambdas that launch an agent on it or check that it can
run (``runtime/harness_switch.py``, ``readiness_aws.py``, ``engineering/model_choices.py``). Standard library only
(and ``effort.py``, which is too), so the Lambdas that import it never load the image-only harness."""
from __future__ import annotations

import re
from typing import Final

from engineering.runtime.harness.effort import CLAUDE_EFFORT

#: The one kiro-cli the images install (templates/orchestration/images/common/install-kiro.sh, at its published
#: sha256), and the version the harness accepts (``kiro.check``; the launch's argv names it: runtime/harness_switch.py).
#: 7.58.01: 3.5.0 (3.4.0 before), the version the credit meter's v3 ``turn_completion`` was checked on live: its
#: kirocli-aarch64-linux-musl.tar.gz sha256 6b931d7c…4db1 and size 137,581,264 as https://prod.download.cli.kiro.dev/
#: stable/index.json lists them (read 2026-11-20, where the 3.4.0 pin's came from too), the download's own sha256 the
#: same, its BUILD-INFO ``BUILD_VERSION=3.5.0``.
KIRO_CLI_VERSION: Final = '3.5.0'
#: The deployment's key parameter: ``/voc/engineering-kiro/api-key``, or ``/<prefix>-voc/…`` on a prefixed one (7.58.00:
#: beside the connections' ``/voc/engineering/``, outside every grant on it; lib/stacks/engineering-kiro.ts). The old
#: ``/voc/engineering/_kiro/api-key`` is refused: the launch says no key parameter is named.
KEY_PARAMETER_RE: Final = re.compile(r'/(?:[a-z0-9][a-z0-9-]{0,40}-)?voc/engineering-kiro/api-key\Z')
#: A Claude model's Bedrock id (``global.anthropic.claude-sonnet-5-5``, ``…claude-haiku-4-5-20251001-v1:0``): its family,
#: its major and its minor version.
CLAUDE_MODEL_RE: Final = re.compile(
    r'(?:[a-z]+\.)?anthropic\.claude-(opus|sonnet|haiku)-(\d+)(?:-(\d))?(?:-\d{8}-v\d+:\d+)?\Z')
#: (7.58.00) The named model choices (``model_choice.py``) by Kiro's names: ``auto`` is Kiro choosing per task.
#: (7.607.00) ``sol``, ``terra``, ``luna``: GPT 5.6 by the names ``kiro-cli chat --list-models`` gives them (kiro-cli
#: 3.10.2, 2026-12-14; whether the pinned 3.5.0 lists them is not checked: Kiro checks the model when the
#: session starts, and refuses one it does not offer, ``harness/kiro.py`` ``ModelRefused``). Kiro-only
#: (``model_choice.KIRO_ONLY``). Fable is never one (``model_choice.native_only``).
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
