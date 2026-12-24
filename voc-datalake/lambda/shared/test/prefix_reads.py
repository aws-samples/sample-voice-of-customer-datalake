"""A fake projects table answering a query as DynamoDB does, by its key condition's sort-key prefix: the document job
(jobs/document_generator ``_project_rows``) and the routes' methodology read (api/projects_handler.py
``_methodology_items``) each make one ``begins_with`` query per prefix. Shared by the jobs' and the api's tests.
"""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

from boto3.dynamodb.conditions import ConditionBase


def sk_prefix(condition: ConditionBase) -> str:
    """The sort-key prefix of a ``pk = ... AND begins_with(sk, ...)`` key condition; '' for the whole partition."""
    for part in condition.get_expression()['values']:
        if isinstance(part, ConditionBase) and part.get_expression()['operator'] == 'begins_with':
            return str(part.get_expression()['values'][1])
    return ''


def rows_under(rows: list[dict[str, Any]], kwargs: dict[str, Any]) -> list[dict[str, Any]]:
    """The rows a query with ``kwargs`` matches, by its prefix."""
    prefix = sk_prefix(kwargs['KeyConditionExpression'])
    return [row for row in rows if str(row.get('sk', '')).startswith(prefix)]


def table_of(rows: list[dict[str, Any]]) -> MagicMock:
    """A projects table holding ``rows``, each query answered with the rows under its prefix, in one page."""
    table = MagicMock()
    table.query.side_effect = lambda **kwargs: {'Items': rows_under(rows, kwargs)}
    return table
