"""(8.00.00) A flow's learning steps (a ``learning_loop``, a memory write): the run's Learn at that point, within the
run's one choice of at most three failures (``loop.py``: ``learn_at_step`` and the end's ``_chosen``).

Rows in the run's partition, each create-only (D1):

- ``RETRO#step#<step>``: the failures the step took (``keys``, at most what the run's three leave), each one's role and
  coach kind (``pairs``), and every failure it weighed (``weighed``: those its retrospective listed when it ran, its
  own and the carried ones). The run's end weighs only the failures no step weighed, never takes a role and kind a step
  took (a run never learns one lesson twice), and writes ``RETRO#coach`` with every key the run took, the steps'
  first: the run's one choice, at most three;
- ``LESSON#<key>``: the lesson drafted for a failure (its memory, or why none was kept), once, wherever it was first
  drafted (the step, or the failure's own ``learn_from``), so the failure's ``LEARNED#`` row says what the first
  draft said.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

from engineering.learning.retrospective import MAX_COACHED, FailedAttempt
from engineering.rows import get_row, put_once, run_pk, run_rows, string_attr

STEP_SK_PREFIX: Final = 'RETRO#step#'
LESSON_SK_PREFIX: Final = 'LESSON#'
#: The failures a step's row names as weighed, at most (the retrospective lists at most 50 of its own).
MAX_WEIGHED: Final = 200
#: What came of a lesson, as kept (the ``LEARNED#`` row keeps as much).
MAX_OUTCOME: Final = 400
WRITER: Final = 'learning-step'


def _strings(item: Mapping[str, Any], key: str) -> tuple[str, ...]:
    values = item.get(key, {}).get('L', [])
    return tuple(str(value.get('S', '')) for value in values if isinstance(value, dict) and value.get('S'))


@dataclass(frozen=True)
class StepChoice:
    step: str
    keys: tuple[str, ...]
    pairs: tuple[tuple[str, str], ...]
    weighed: tuple[str, ...]


@dataclass(frozen=True)
class StepChoices:
    """The choices the run's learning steps made so far, in key order."""

    choices: tuple[StepChoice, ...] = ()

    @property
    def keys(self) -> tuple[str, ...]:
        return tuple(key for choice in self.choices for key in choice.keys)

    @property
    def weighed(self) -> frozenset[str]:
        return frozenset(key for choice in self.choices for key in (*choice.weighed, *choice.keys))

    @property
    def seen(self) -> tuple[tuple[str, str], ...]:
        return tuple(pair for choice in self.choices for pair in choice.pairs)

    @property
    def room(self) -> int:
        """How many failures the run may still take: what its three leave."""
        return max(0, MAX_COACHED - len(self.keys))

    def of(self, step: str) -> StepChoice | None:
        return next((choice for choice in self.choices if choice.step == step), None)


def _pair(text: str) -> tuple[str, str]:
    role, _, kind = text.partition('|')
    return role, kind


def read_choices(client: Any, table: str, ws: str, run_id: str) -> StepChoices:
    """The run's learning steps' choices (one Query of their rows)."""
    return StepChoices(tuple(
        StepChoice(step=string_attr(row, 'sk').removeprefix(STEP_SK_PREFIX), keys=_strings(row, 'keys'),
                   pairs=tuple(_pair(text) for text in _strings(row, 'pairs')), weighed=_strings(row, 'weighed'))
        for row in run_rows(client, table, ws, run_id, STEP_SK_PREFIX)))


def _listed(values: Sequence[str]) -> dict[str, Any]:
    return {'L': [{'S': value} for value in values]}


def write_choice(client: Any, table: str, ws: str, run_id: str, choice: StepChoice, *, at: str) -> bool:
    """A step's choice, create-only; False when the step had chosen already (a second invocation)."""
    return put_once(client, table, {
        'pk': {'S': run_pk(ws, run_id)}, 'sk': {'S': f'{STEP_SK_PREFIX}{choice.step}'}, 'kind': {'S': 'learning'},
        'by': {'S': WRITER}, 'at': {'S': at}, 'keys': _listed(choice.keys),
        'pairs': _listed([f'{role}|{kind}' for role, kind in choice.pairs]),
        'weighed': _listed(choice.weighed[:MAX_WEIGHED])})


def _lesson_key(ws: str, run_id: str, key: str) -> dict[str, Any]:
    return {'pk': {'S': run_pk(ws, run_id)}, 'sk': {'S': f'{LESSON_SK_PREFIX}{key}'}}


def read_lesson(client: Any, table: str, ws: str, run_id: str, key: str) -> tuple[str, str] | None:
    """The lesson drafted for the failure ``key`` (its memory id, what came of it), None before one was."""
    row = get_row(client, table, _lesson_key(ws, run_id, key))
    return None if row is None else (string_attr(row, 'memory_id'), string_attr(row, 'lesson'))


def write_lesson(client: Any, table: str, ws: str, run_id: str, key: str, lesson: tuple[str, str], *,
                 at: str) -> tuple[str, str]:
    """The failure's lesson, recorded once; the one recorded first when another write landed before (its answer)."""
    memory_id, outcome = lesson
    if put_once(client, table, {**_lesson_key(ws, run_id, key), 'kind': {'S': 'learning'}, 'by': {'S': WRITER},
                                'at': {'S': at}, 'memory_id': {'S': memory_id},
                                'lesson': {'S': outcome[:MAX_OUTCOME]}}):
        return lesson
    return read_lesson(client, table, ws, run_id, key) or lesson


def weighed_keys(failures: Sequence[FailedAttempt]) -> tuple[str, ...]:
    """The keys of the failures a step weighed, in order, each once."""
    return tuple(dict.fromkeys(failure.key for failure in failures))[:MAX_WEIGHED]
