"""(8.00.00) The benchmark calls Converse alone, without prompt cache points, by design (benchmark/drive.py,
"Converse, uncached, by design"): the candidate's loop (benchmark/candidate.py, which both the driver and the runtime's
benchmark step run) sends no cache point and never streams, so every request it sends is one the driver's meter
prices (``_unpriced_fields`` names nothing) and its usage holds no cache tokens; the agents' own sessions cache and
stream (harness/main.py ``adapter_for``)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from engineering.benchmark.candidate import SkillCandidate
from engineering.benchmark.drive import Metered, _unpriced_fields
from engineering.benchmark.runner import run_suite
from engineering.benchmark.test.fixtures import CASES, SLUG
from engineering.benchmark.test.test_skill_candidate import FIXER, scripted_fix
from engineering.runtime.harness import main as harness_main
from engineering.runtime.harness.caching import caches
from engineering.runtime.test.harness_fakes import FakeBedrock


class Recording(FakeBedrock):
    """The scripted model, counting the streamed calls (none is expected)."""

    streamed: int = 0

    def converse_stream(self, **request: Any) -> dict[str, Any]:
        self.streamed += 1
        return super().converse_stream(**request)


def test_the_candidates_loop_sends_only_uncached_converse_requests_the_meter_prices(tmp_path: Path) -> None:
    # (the fixer's model takes cache points by its card: on the agents' loop its requests would carry them)
    assert caches(FIXER.model)
    model = Recording(scripted_fix(SLUG, tmp_path))
    card = run_suite([CASES[SLUG]], SkillCandidate(FIXER, lambda _case: model))
    assert card.results[0].passed, card.results[0].why
    assert (model.streamed, len(model.requests) > 1) == (0, True)
    assert [_unpriced_fields(request) for request in model.requests] == [[] for _request in model.requests]


def test_the_meter_has_no_streamed_call_so_a_streamed_send_never_goes_unreserved() -> None:
    # (a candidate switched to streaming would fail on the meter's client, never send around it)
    assert not hasattr(Metered, 'converse_stream')


def test_the_agents_loop_caches_and_streams(monkeypatch: pytest.MonkeyPatch) -> None:
    made: list[dict[str, object]] = []

    class Adapter:
        def __init__(self, _client: object, _model_id: str, **options: object) -> None:
            made.append(options)

    monkeypatch.setattr(harness_main, 'ConverseAdapter', Adapter)
    args = harness_main._parser().parse_args(['run', '--adapter', 'converse', '--model', FIXER.model])
    harness_main.adapter_for(args, {}, object)
    assert (made[0]['cache'], made[0]['stream']) == (True, True)
