"""The extractor's `invocation_cost` line is the one every function writes.

The extractor writes the line with its own stdlib logger (no powertools, module docstring), but its
fields come from `shared/invocation_cost_line.py`, the module `shared/invocation_cost.py` uses, which
ships in the extractor's self-contained bundle (test_bundle.py). One Logs Insights query reads every
function's line (scripts/capacity/capacity-query.sh), so a second copy of the formula could silently
drop this function from the CPU rule.
"""
import io
import json
import logging
from unittest.mock import MagicMock

import pytest

from product_doc_extractor import handler as extractor
from shared import invocation_cost, invocation_cost_line


def test_the_line_is_written_by_the_shared_writer():
    assert extractor.write_invocation_cost is invocation_cost_line.write_invocation_cost \
        is invocation_cost.write_invocation_cost


def test_the_handler_writes_one_json_cost_line_without_the_event():
    # Captured with the module's own formatter, as test_structured_logging.py does.
    stream = io.StringIO()
    capture = logging.StreamHandler(stream)
    capture.setFormatter(extractor.JsonFormatter())
    extractor.logger.addHandler(capture)
    context = MagicMock()
    context.memory_limit_in_mb = '512'
    try:
        # No records: nothing reaches AWS, and the line is still written.
        assert extractor.lambda_handler({'Records': [], 'note': 'secret text'}, context) == {'processed': 0}
    finally:
        extractor.logger.removeHandler(capture)

    lines = [json.loads(line) for line in stream.getvalue().splitlines() if 'invocation_cost' in line]
    assert len(lines) == 1
    [line] = lines
    assert line['message'] == 'invocation_cost'
    assert line['function_memory_size'] == 512
    assert {'cpu_ms', 'wall_ms', 'cpu_pct_of_allocation'} <= set(line)
    assert 'secret text' not in json.dumps(line)


def test_the_line_is_written_when_processing_raises(monkeypatch):
    seen: list[tuple[str, dict]] = []
    monkeypatch.setattr(extractor, '_process_records', MagicMock(side_effect=RuntimeError('boom')))
    monkeypatch.setattr(extractor.logger, 'info', lambda msg, **kw: seen.append((msg, kw)))

    with pytest.raises(RuntimeError, match='boom'):
        extractor.lambda_handler({'Records': []}, MagicMock(memory_limit_in_mb='512'))
    assert [msg for msg, _ in seen] == ['invocation_cost']
