"""Stored rows the api tests seed in more than one module: a scoped review, a metrics review, an app-feedback form."""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from shared.feedback_partitions import date_partition, feedback_id_partition
from shared.ws_repo import WorkspaceScope

#: The voc-feedback indexes the metrics routes read, as ``indexed_table`` takes them.
FEEDBACK_INDEXES: dict[str, tuple[str, str | None]] = {
    'gsi1-by-date': ('gsi1pk', 'gsi1sk'), 'gsi2-by-category': ('gsi2pk', 'gsi2sk'),
    'gsi3-by-urgency': ('gsi3pk', 'gsi3sk'), 'gsi4-by-feedback-id': ('gsi4pk', None),
    'gsi5-by-channel': ('gsi5pk', 'gsi1sk')}
#: The voc-aggregates index the metrics routes read.
AGGREGATES_INDEXES: dict[str, tuple[str, str | None]] = {'gsi1-by-metric-type': ('metric_type', 'pk')}


def web_review_row(scope: WorkspaceScope | None, feedback_id: str, day: str, text: str) -> dict[str, Any]:
    """A negative ``delivery`` review from ``web`` dated ``day``, in ``scope`` (the deployment's when None), with its
    date and feedback-id index keys."""
    prefix = f'WS#{scope.ws}#' if scope is not None else ''
    return {'pk': f'{prefix}SOURCE#web', 'sk': f'FEEDBACK#{feedback_id}', 'feedback_id': feedback_id,
            'gsi4pk': feedback_id_partition(scope, feedback_id), 'gsi1pk': date_partition(scope, day),
            'gsi1sk': f'{day}T09:00:00+00:00#{feedback_id}', 'date': day, 'source_created_at': f'{day}T08:00:00Z',
            'source_platform': 'web', 'category': 'delivery', 'sentiment_label': 'negative', 'original_text': text}


def metrics_review_row(prefix: str, fid: str, *, day: str, minute: int, text: str, category: str, urgency: str,
                       source: str = 'web') -> dict[str, Any]:
    """A positive review processed at ``day`` 10:``minute`` under the key ``prefix`` (``''`` or ``WS#{ws}#``), with
    every metrics index key."""
    at = f'{day}T10:{minute:02d}:00Z'
    return {'pk': f'{prefix}SOURCE#{source}', 'sk': f'FEEDBACK#{fid}', 'feedback_id': fid, 'date': day,
            'source_platform': source, 'category': category, 'sentiment_label': 'positive',
            'sentiment_score': Decimal('0.5'), 'urgency': urgency, 'source_channel': 'app', 'original_text': text,
            'persona_type': 'advocate', 'processed_at': at, 'gsi1pk': f'{prefix}DATE#{day}', 'gsi1sk': f'{at}#{fid}',
            'gsi2pk': f'{prefix}CATEGORY#{category}', 'gsi2sk': f'0.5#{at}', 'gsi3pk': f'{prefix}URGENCY#{urgency}',
            'gsi3sk': f'{at}#{fid}', 'gsi4pk': f'{prefix}FEEDBACK#{fid}', 'gsi5pk': f'{prefix}CHANNEL#app'}


def app_feedback_form(pk: str, form_id: str, name: str) -> dict[str, Any]:
    """A form made from the In-app micro-feedback template (the fit ``PUT /settings/app-feedback`` accepts)."""
    return {'pk': pk, 'sk': f'FORM#{form_id}', 'form_id': form_id, 'name': name,
            'schema_version': 2, 'enabled': True, 'language': 'en', 'languages': ['en'], 'tags': ['voc_app'],
            'questions': [{'id': 'q_verdict', 'type': 'single_select', 'options': [{'code': 'up'}, {'code': 'down'}]},
                          {'id': 'q_missing', 'type': 'open_text'}],
            'hidden_fields': [{'id': field} for field in ('action', 'page', 'app_version', 'workspace_role')]}
