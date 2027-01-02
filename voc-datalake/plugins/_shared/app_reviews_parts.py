"""
Time-budgeted app-review runs: a run that would not fit another app before the
Lambda timeout continues in a fresh invocation of its own function (a "part").

Why: one iOS app walks ~40 storefronts (90-110 s), so "Run all" over ten apps
passed the 15-minute timeout and the run row stayed ``running`` for good. Now,
before each app, the run compares the time it has left with a reserve (at least
``MIN_APP_RESERVE_SECONDS``, or 1.5x the slowest app of this part). When the
reserve no longer fits, it stops, sends what it collected, and invokes its own
function asynchronously with the apps still to do and the run's totals so far.
Every part processes at least one app, so a chain of N apps has at most N parts.

Sequential parts, not one invocation per app: the store APIs see the same request
rate as before, and only one part writes the ``SOURCE_RUN#`` row at a time, so
the row needs no cross-invocation aggregation. Each part writes the running total
(``items_found``), only the last writes ``completed`` (or ``error``) and the
run's warnings as ``errors``; the row's contract for the UI and the assistant is
unchanged. A manual run keeps its ``execution_id`` in every part (frequency and
watermark checks stay skipped); a scheduled run's parts carry none, so each app
still gets its due check. A single-app run never needs a second part. Every part of
a run in a workspace carries its ``workspace_id`` (the scope the first part ran in),
so a continuation runs, and writes its row, in the same workspace; a deployment-wide
run's parts name none and stay deployment-wide.

The continuation event is produced only by this code and accepted only from the
function's own role (``lambda:InvokeFunction`` on its own ARN,
``lib/stacks/ingestion-stack.ts``); it is still validated (``Continuation``).
"""

import time
from collections.abc import Callable, Generator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from _shared.self_invoke import invoke_self
from _shared.set_aside_lines import listed
from shared.timestamps import now_iso
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope

# The event key a continuation part carries its state under.
CONTINUATION_KEY = "continuation"
# Time kept free before starting another app: a slow iOS app takes ~110 s, and
# the part still has to flush its last SQS batch and write the run row.
MIN_APP_RESERVE_SECONDS = 240.0
# The reserve grows with the slowest app this part has seen.
SLOWEST_APP_FACTOR = 1.5
# Time an app's collection leaves its part (7.626.00), so a collection never runs the part into its Lambda timeout:
# for the page or storefront under way and the run row, plus for each review it may send (its raw archive's put and
# its share of the sends) PER_REVIEW_RESERVE_SECONDS times the app's max_reviews_per_run.
COLLECTION_RESERVE_SECONDS = 120.0
PER_REVIEW_RESERVE_SECONDS = 0.05
# The reviews one more page may bring (Google Play's page; an iOS RSS page holds 50), counted in a check's reserve.
PAGE_REVIEWS = 200
# Bounds of a continuation event (well above any real connector list).
MAX_CONTINUATION_APPS = 500
MAX_WARNING_CHARS = 300


class InvalidContinuationError(ValueError):
    """A ``continuation`` event that is not the shape this module writes."""


class _NamedApp(Protocol):
    name: str


class _AppRef(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    app_id: str = Field(min_length=1, max_length=200)
    name: str = Field(max_length=200)


class Continuation(BaseModel):
    """What a part hands to the next one."""

    model_config = ConfigDict(extra="forbid", strict=True)
    apps: list[_AppRef] = Field(min_length=1, max_length=MAX_CONTINUATION_APPS)
    items_found: int = Field(ge=0)
    warnings: list[str] = Field(default_factory=list, max_length=100)
    part: int = Field(ge=2)
    #: The items set aside the earlier parts' warnings could not list (``set_aside_lines``); sent only above zero.
    set_aside_unlisted: int = Field(default=0, ge=0)


@dataclass(frozen=True)
class Carried:
    """The totals of a run's earlier parts (empty for a run's first part)."""

    items_found: int = 0
    warnings: tuple[str, ...] = ()
    part: int = 1
    # (app_id, name) of each app still to do, in order.
    apps: tuple[tuple[str, str], ...] = ()
    set_aside_unlisted: int = 0

    @property
    def is_continuation(self) -> bool:
        return self.part > 1


def parse_continuation(event: object) -> Carried:
    """The carried totals of *event* (``Carried()`` when it starts a run).

    Raises ``InvalidContinuationError`` for a malformed ``continuation``: running
    every app instead would silently repeat the parts already done.
    """
    if not isinstance(event, dict) or CONTINUATION_KEY not in event:
        return Carried()
    try:
        state = Continuation.model_validate(event[CONTINUATION_KEY])
    except ValidationError as error:
        raise InvalidContinuationError(f"{error.error_count()} invalid field(s)") from error
    return Carried(
        items_found=state.items_found,
        warnings=tuple(text[:MAX_WARNING_CHARS] for text in state.warnings),
        part=state.part,
        apps=tuple((ref.app_id, ref.name) for ref in state.apps),
        set_aside_unlisted=state.set_aside_unlisted,
    )


def configs_for_event[AppT: _NamedApp](
    event: object, carried: Carried, configs: Sequence[AppT], identifier_of: Callable[[AppT], str]
) -> list[AppT]:
    """The configs this invocation runs: a continuation part's carried apps (in
    order; a connector removed or renamed since the run started is dropped), else
    the one app ``event['app_id']`` names, else every config."""
    if carried.is_continuation:
        by_key = {(identifier_of(config), config.name): config for config in configs}
        return [by_key[key] for key in carried.apps if key in by_key]
    app_id = event.get("app_id") if isinstance(event, dict) else None
    if app_id:
        return [config for config in configs if identifier_of(config) == app_id]
    return list(configs)


def hand_off_failure_updates(
    items_found: int, warnings: Sequence[str], apps_left: int, error: Exception
) -> dict:
    """The run row of a run whose next part could not be started."""
    return {
        "status": "error",
        "items_found": items_found,
        "completed_at": now_iso(),
        "errors": [
            *warnings,
            f"{apps_left} apps not run: the next part could not start ({type(error).__name__})",
        ],
    }


def continuation_event(
    *, scope: WorkspaceScope | None, execution_id: str | None, apps: Sequence[tuple[str, str]], items_found: int,
    warnings: Sequence[str], part: int, set_aside_unlisted: int = 0,
) -> dict:
    """The async event that starts *part* of a run with *apps* still to do, in the run's workspace (*scope*; a
    deployment-wide run's parts name none)."""
    event: dict = {
        CONTINUATION_KEY: {
            "apps": [{"app_id": app_id, "name": name} for app_id, name in apps],
            "items_found": items_found,
            "warnings": [text[:MAX_WARNING_CHARS] for text in warnings],
            "part": part,
            # (the items set aside these warnings could not list; only above zero, so other events are unchanged)
            **({"set_aside_unlisted": set_aside_unlisted} if set_aside_unlisted else {}),
        }
    }
    if scope is not None:
        event[WORKSPACE_FIELD] = scope.ws
    if execution_id:
        event["execution_id"] = execution_id
    return event


def start_next_part(event: dict) -> None:
    """Invoke this function asynchronously with *event* (``_shared/self_invoke.py``, shared with the tick's fan-out)."""
    invoke_self(event)


class CollectionTime:
    """One app's collection's time checks (``RunBudget.collection_time``): called as its ``has_time``, before each
    storefront and between its pages; ``refused`` once one said no (the collection is cut short). The first check always
    says yes: a collection always starts its first storefront, so no app is left collecting nothing run after run (the
    part's first app always runs, and a later one only starts with ``must_hand_off``'s reserve left)."""

    def __init__(self, budget: "RunBudget", cap: int, collected: Callable[[], int]) -> None:
        self._budget = budget
        self._cap = cap
        self._collected = collected
        self._asked = False
        self.refused = False

    def __call__(self, in_storefront: int = 0) -> bool:
        """Whether one more storefront or page may come in: time left to send what would then be due, the reviews
        collected so far, the ones the storefront under way holds (*in_storefront*) and ``PAGE_REVIEWS`` more, at most
        the app's cap (its reserve counts what is really sent, never ``max_reviews_per_run`` itself)."""
        if not self._asked:
            self._asked = True
            return True
        due = min(self._collected() + in_storefront + PAGE_REVIEWS, self._cap)
        if self._budget.has_time_to_collect(due):
            return True
        self.refused = True
        return False


class RunBudget:
    """Decides, before each app, whether this part still has time for one more."""

    def __init__(
        self,
        remaining_ms: Callable[[], int] | None = None,
        clock: Callable[[], float] = time.monotonic,
    ):
        self._remaining_ms = remaining_ms
        self._clock = clock
        self.apps_started = 0
        self.slowest_app_seconds = 0.0

    @classmethod
    def for_context(cls, context: object) -> "RunBudget":
        """A budget on the Lambda context's remaining time (none without a context)."""
        remaining = getattr(context, "get_remaining_time_in_millis", None)
        if not callable(remaining):
            return cls(None)

        def remaining_ms() -> int:
            value = remaining()
            # A non-number reads as "out of time": hand off rather than risk the timeout.
            return value if isinstance(value, int) else 0

        return cls(remaining_ms)

    def reserve_seconds(self) -> float:
        return max(MIN_APP_RESERVE_SECONDS, self.slowest_app_seconds * SLOWEST_APP_FACTOR)

    def must_hand_off(self) -> bool:
        """True when another app would not fit; never before this part's first app."""
        if self._remaining_ms is None or self.apps_started == 0:
            return False
        return self._remaining_ms() / 1000 < self.reserve_seconds()

    def collection_time(self, cap: int, collected: Callable[[], int]) -> "CollectionTime":
        """The time checks of one app's collection of at most *cap* reviews, *collected* counting the ones it holds
        (``has_time_to_collect``)."""
        return CollectionTime(self, cap, collected)

    @property
    def limited(self) -> bool:
        """Whether this part has a deadline at all (a Lambda context's remaining time)."""
        return self._remaining_ms is not None

    def has_time_to_collect(self, reviews: int = 0) -> bool:
        """True while an app's collection may go on: ``COLLECTION_RESERVE_SECONDS`` left, and
        ``PER_REVIEW_RESERVE_SECONDS`` for each of the *reviews* it would then send (no budget: always)."""
        if self._remaining_ms is None:
            return True
        return self._remaining_ms() / 1000 >= COLLECTION_RESERVE_SECONDS + PER_REVIEW_RESERVE_SECONDS * reviews

    @contextmanager
    def timing_app(self) -> Generator[None, None, None]:
        """Time one app (its collection plus the run's handling of what it yields)."""
        self.apps_started += 1
        started = self._clock()
        try:
            yield
        finally:
            self.slowest_app_seconds = max(self.slowest_app_seconds, self._clock() - started)


def run_row_updates(updates: dict, carried: Carried, warnings: Sequence[str], cap: int,
                    set_aside_unlisted: int = 0) -> dict:
    """*updates* of this part as the run row needs them: totals include the
    earlier parts, a later part keeps the first part's ``started_at``, a
    completed run carries every part's warnings as ``errors`` and an error keeps
    the earlier parts' warnings in front of its own. A completed run's set-aside lines past *cap* (and the
    *set_aside_unlisted* ones no part could list) are counted on its last line (``set_aside_lines.listed``)."""
    out = dict(updates)
    status = out.get("status")
    if "items_found" in out:
        out["items_found"] = carried.items_found + int(out["items_found"])
    if carried.is_continuation:
        out.pop("started_at", None)
    if status == "completed" and warnings and "errors" not in out:
        out["errors"] = listed(warnings, cap, set_aside_unlisted)
    elif status == "error" and carried.warnings:
        # Newest last: when over the cap, this part's own error type is what is kept.
        out["errors"] = [*carried.warnings, *out.get("errors", [])][-cap:]
    return out
