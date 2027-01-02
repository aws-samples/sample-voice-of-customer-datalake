"""Test support for the connections' specs (test_connections.py, test_github_apps.py): under moto, the connections'
table, SSM and a KMS key for their parameters."""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any

import boto3

from shared.test.moto_tables import create_pk_sk_table


def connections_aws(table_name: str) -> tuple[Any, Any, str]:
    """Under moto: the connections' table (``table_name``), SSM, and a KMS key's ARN for its parameters."""
    table = create_pk_sk_table(table_name)
    key_id = boto3.client('kms', region_name='us-east-1').create_key()['KeyMetadata']['Arn']
    return table, boto3.client('ssm', region_name='us-east-1'), key_id


def with_notes(rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """``rows`` (a scan of the table) but the note rows, each audit row that names one (``note_sk``, 8.00.00 stream
    R3A) with its note's text back in ``reason``, as a reader would join it."""
    rows = list(rows)
    notes = {str(row['sk']): str(row['note']) for row in rows if str(row['sk']).startswith('NOTE#')}
    return [{**row, 'reason': notes[str(row['note_sk'])]} if str(row.get('note_sk', '')) in notes else row
            for row in rows if not str(row['sk']).startswith('NOTE#')]
