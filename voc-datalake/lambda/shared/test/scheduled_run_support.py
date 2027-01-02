"""Test support for the scheduled jobs that record their deployment runs (shared/scheduled_runs.py, 3h-M1 item 6): a
moto voc-aggregates table, its run rows, a Lambda context, and one entry point's run observed while it works."""
from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from typing import Any
from unittest.mock import MagicMock

import boto3
from moto import mock_aws

from shared.scheduled_runs import LEGACY_RUNS_PARTITION, RECORDED_JOBS, runs_partition
from shared.test.moto_tables import create_pk_sk_table

REQUEST_ID = 'req-scheduled-1'
#: The moto voc-aggregates table's name: each job's test names it as its handler reads it.
AGGREGATES = 'aggregates'


def lambda_context(request_id: str = REQUEST_ID, remaining_ms: int = 60_000) -> MagicMock:
    """A Lambda context with its request id and time left (and the attributes the instrumentation logs)."""
    context = MagicMock()
    context.aws_request_id = request_id
    context.get_remaining_time_in_millis.return_value = remaining_ms
    return context


def run_rows(aggregates: Any) -> list[dict[str, Any]]:
    """The run rows voc-aggregates holds, in every recorded job's partition (8.00.00) and the shared one of before,
    read strongly consistent."""
    partitions = (*(runs_partition(job) for job in RECORDED_JOBS), LEGACY_RUNS_PARTITION)
    return [row for partition in partitions
            for row in aggregates.query(KeyConditionExpression='pk = :p', ExpressionAttributeValues={':p': partition},
                                        ConsistentRead=True)['Items']]


def shown(rows: list[dict[str, Any]]) -> list[tuple[str, bool]]:
    """Each row's key without its random part (``{job}#{request id}``) and whether it is ended."""
    return [(str(row['sk']).rsplit('#', 1)[0], 'ended_at' in row) for row in rows]


@contextmanager
def moto_aggregates(*more: str) -> Generator[tuple[Any, Any]]:
    """voc-aggregates (named ``AGGREGATES``) and each of ``more`` on moto: the resource and the aggregates table."""
    with mock_aws():
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        aggregates = create_pk_sk_table(AGGREGATES, resource)
        for name in more:
            create_pk_sk_table(name, resource)
        yield resource, aggregates


class Observed:
    """A stand-in for a job's work: each call records the run rows voc-aggregates held (``seen``), then returns
    ``answer()``."""

    def __init__(self, aggregates: Any, answer: Callable[[], Any]) -> None:
        self.aggregates, self.answer = aggregates, answer
        self.seen: list[list[tuple[str, bool]]] = []

    def __call__(self, *_args: Any, **_kwargs: Any) -> Any:
        self.seen.append(shown(run_rows(self.aggregates)))
        return self.answer()
