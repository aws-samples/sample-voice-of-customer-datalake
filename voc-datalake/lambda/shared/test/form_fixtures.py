"""Schema-version-2 feedback form definitions for the `shared.forms_*` suites."""
from __future__ import annotations

from typing import Any


def question(qid: str, kind: str, headline: str, **extra: Any) -> dict[str, Any]:
    """An optional question with an English headline."""
    return {'id': qid, 'type': kind, 'headline': {'en': headline}, 'required': False, **extra}


def form_definition(questions: tuple[dict[str, Any], ...], default_question: dict[str, Any], ending_id: str,
                    **fields: Any) -> dict[str, Any]:
    """An English form with ``questions`` (``default_question`` when none), no welcome screen, no hidden
    fields and one ending, ``ending_id``, that says 'Thanks'. Every key in ``fields`` replaces its default."""
    return {'language': 'en', 'languages': ['en'], 'welcome': {'enabled': False},
            'questions': list(questions) or [default_question], 'hidden_fields': [],
            'endings': [{'id': ending_id, 'title': {'en': 'Thanks'}}], **fields}
