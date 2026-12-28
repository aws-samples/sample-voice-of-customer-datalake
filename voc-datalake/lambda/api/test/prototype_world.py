"""The prototype version suites' world on moto (test_prototype_duplicate_moto.py, test_prototype_restore_moto.py):
voc-projects holding the projects' META rows, voc-aggregates for the pin forms, the raw bucket, and ``projects``
reading all three."""
from __future__ import annotations

from collections.abc import Generator, Iterable
from contextlib import contextmanager
from typing import Any
from unittest.mock import patch

import boto3
import pytest
from moto import mock_aws
from moto_helpers import pk_sk_table

BUCKET = 'raw-data'
API_BASE = 'https://abcdefghij.execute-api.us-east-1.amazonaws.com/v1'
#: (voc-projects, the pin forms' voc-aggregates, the S3 client).
Tables = tuple[Any, Any, Any]


class PrototypeWorld:
    """The tables (projects, and the pin forms' aggregates) and the S3 client a suite's world reads."""

    def __init__(self, table: Any, pins: Any, s3: Any) -> None:
        self.table, self.pins, self.s3 = table, pins, s3


@contextmanager
def prototype_tables(monkeypatch: pytest.MonkeyPatch, name: str, projects: Iterable[str]) -> Generator[Tables]:
    """The bucket and the pin submit API named in the environment and, inside ``mock_aws``, ``<name>-projects``
    with an empty META for each of ``projects``, ``<name>-aggregates`` and the bucket, ``projects`` reading them;
    yields (projects table, aggregates table, S3 client)."""
    monkeypatch.setenv('RAW_DATA_BUCKET', BUCKET)
    monkeypatch.setenv('PIN_SUBMIT_API_BASE', API_BASE)
    with mock_aws():
        table = pk_sk_table(f'{name}-projects')
        for project in projects:
            table.put_item(Item={'pk': f'PROJECT#{project}', 'sk': 'META', 'project_id': project, 'document_count': 0})
        pins = pk_sk_table(f'{name}-aggregates')
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket=BUCKET)
        with patch('projects.projects_table', table), patch('projects.get_s3_client', return_value=s3), \
                patch('projects.get_aggregates_table', return_value=pins):
            yield table, pins, s3
