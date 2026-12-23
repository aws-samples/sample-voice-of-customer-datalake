"""The fields of the `invocation_cost` log line (shared/invocation_cost.py says why the line exists).

Standard library only (no boto3, no powertools, no other app module), so the self-contained bundles import
it too: the product-doc extractor ships it beside its handler (lib/stacks/core-stack.ts
PRODUCT_DOC_EXTRACTOR_FILES) and writes the line with its own stdlib logger. One Logs Insights query reads
every function's line (scripts/capacity/capacity-query.sh), so every function computes it here.
"""
from __future__ import annotations

import time
from typing import Any

#: The message of the line; Logs Insights filters on `message = "invocation_cost"`.
COST_LINE = 'invocation_cost'

#: Lambda allocates CPU in proportion to memory: one full vCPU at 1,769 MB.
MB_PER_VCPU = 1769


def memory_mb(context: Any) -> int | None:
    """The function's configured memory in MB (the context reports it as a string), or None."""
    raw = str(getattr(context, 'memory_limit_in_mb', 0))
    value = int(raw) if raw.isdigit() else 0
    return value or None


def invocation_cost_fields(memory: int | None, cpu_ms: float, wall_ms: float) -> dict[str, float]:
    """The line's fields for one invocation (numbers only)."""
    fields = {'cpu_ms': round(cpu_ms, 1), 'wall_ms': round(wall_ms, 1)}
    if memory is not None:
        fields['function_memory_size'] = memory
        if wall_ms > 0:
            fields['cpu_pct_of_allocation'] = round(cpu_ms / (wall_ms * memory / MB_PER_VCPU) * 100, 1)
    return fields


def write_invocation_cost(logger: Any, context: Any, cpu_start: float, wall_start: float) -> None:
    """Write the line through ``logger`` (anything with ``info(message, extra=...)``) for an invocation that
    started at (`cpu_start` = ``time.process_time()``, `wall_start` = ``time.perf_counter()``)."""
    cpu_ms = (time.process_time() - cpu_start) * 1000
    wall_ms = (time.perf_counter() - wall_start) * 1000
    logger.info(COST_LINE, extra=invocation_cost_fields(memory_mb(context), cpu_ms, wall_ms))
