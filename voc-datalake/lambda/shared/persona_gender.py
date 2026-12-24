"""The gender a persona is generated with (7.627.00): stated by the persona generator with its name, never guessed
from a name. The avatar prompt describes it and the default voice follows it (shared/voice_sessions.py
``persona_voice``); a persona generated before has none, and keeps today's voice and avatar until it is regenerated."""
from __future__ import annotations

from typing import Final

#: The genders a persona may be generated with.
PERSONA_GENDERS: Final = ('female', 'male', 'nonbinary')
#: Each as the avatar prompt describes the person.
_AVATAR_WORDS: Final = {'female': 'a woman', 'male': 'a man', 'nonbinary': 'a non-binary person'}


def persona_gender(value: object) -> str | None:
    """``value`` when it is one of ``PERSONA_GENDERS`` (any case, trimmed), else None (not stated)."""
    if not isinstance(value, str):
        return None
    gender = value.strip().lower()
    return gender if gender in PERSONA_GENDERS else None


def avatar_gender(value: object) -> str:
    """The persona's gender as its avatar prompt names it, or ``not stated``."""
    gender = persona_gender(value)
    return _AVATAR_WORDS[gender] if gender is not None else 'not stated'
