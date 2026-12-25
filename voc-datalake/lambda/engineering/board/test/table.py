"""Test support: the ``voc-engineering`` table on moto, with one run whose META row carries its task cap."""
from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from itertools import count
from typing import Any

import boto3
from moto import mock_aws

from engineering.board.store import BoardStore
from shared.test.moto_tables import create_pk_sk_table

TABLE = 'voc-engineering'
RUN = '01JD0000000000000000000000'


def create_table(region: str = 'us-east-1') -> Any:
    """Inside a moto context: the table, empty; a low-level client on it."""
    create_pk_sk_table(TABLE, boto3.resource('dynamodb', region_name=region))
    return boto3.client('dynamodb', region_name=region)


def start_run(dynamo: Any, run_id: str = RUN, max_tasks: int = 10) -> None:
    """The run's META row, as the run's start writes it (with its task cap)."""
    dynamo.put_item(TableName=TABLE, Item={'pk': {'S': f'WS#default#RUN#{run_id}'}, 'sk': {'S': 'META'},
                                           'max_tasks': {'N': str(max_tasks)}})


def set_status(dynamo: Any, status: str, run_id: str = RUN) -> None:
    """The run's META status set to ``status`` (an end, a person's decision point)."""
    dynamo.update_item(TableName=TABLE, Key={'pk': {'S': f'WS#default#RUN#{run_id}'}, 'sk': {'S': 'META'}},
                       UpdateExpression='SET #s = :s', ExpressionAttributeNames={'#s': 'status'},
                       ExpressionAttributeValues={':s': {'S': status}})


@contextmanager
def engineering_table(max_tasks: int = 10, run_id: str = RUN) -> Generator[Any]:
    """A low-level DynamoDB client on the table; the run exists (the run's start writes its META row)."""
    with mock_aws():
        dynamo = create_table()
        start_run(dynamo, run_id, max_tasks)
        yield dynamo


def board(client: Any) -> BoardStore:
    ids = count(1)
    return BoardStore(client, TABLE, new_id=lambda: f'task-{next(ids)}')


def post_step_task(client: Any, table: str, run_id: str, task_id: str, step: str, role: str) -> None:
    """Task ``task_id`` posted by coordinator-1 for ``step`` (titled after it, its spec naming it), for ``role``."""
    BoardStore(client, table, new_id=lambda: task_id).post(
        'default', run_id, role=role, title=step, spec={'n': task_id}, parent_task='', priority=0,
        actor='coordinator-1', step=step)
