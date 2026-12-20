"""A PR/FAQ's or a PRD's feedback filters, read once from its ``doc_config`` (7.617.00).

The route's pre-check (api/projects.py ``ensure_document_feedback``) and the job's read (jobs/document_generator
``_feedback_context``) both take them from here, so an input the request carries reaches both or neither: the sources,
the categories, the window (bounded by ``validate_days``, as the route stores it; Pursue stores its integer
``PURSUE_FEEDBACK_DAYS``), the date basis and the starter's captured category scope.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from shared import category_access
from shared.api import validate_days, validate_string_list
from shared.feedback import context_query_args, validate_date_basis

#: The window of a request that names none (the route's and the job's default).
DOCUMENT_FEEDBACK_DAYS: Final = 30
#: A document request's own feedback selection lists, by the name each has in its ``doc_config``.
FEEDBACK_LIST_FIELDS: Final = ('feedback_sources', 'feedback_categories')


def validated_feedback_lists(body: Mapping[str, Any]) -> dict[str, list[str]]:
    """The feedback lists ``body`` names, each checked by ``validate_string_list`` (a list of strings within its caps,
    a null one ``[]``, else a 400; 7.620.00): with no source named, each category is a partition read of its own. Only
    the ones it names, so a config that names neither keeps the shape it had (a reader takes an absent one as all)."""
    return {field: validate_string_list(body[field], field) for field in FEEDBACK_LIST_FIELDS if field in body}


def document_feedback_filters(doc_config: Mapping[str, Any]) -> dict[str, Any]:
    """The stored-filters dict (shared/feedback.py ``get_feedback_context``'s) a document's request means; its lists
    checked as the route checks them (``validated_feedback_lists``), so a config stored before 7.620.00 is too."""
    lists = validated_feedback_lists(doc_config)
    return {
        'sources': lists.get('feedback_sources', []),
        'categories': lists.get('feedback_categories', []),
        'days': validate_days(doc_config.get('days'), default=DOCUMENT_FEEDBACK_DAYS),
        'date_basis': validate_date_basis(doc_config.get('date_basis')),
        category_access.SCOPE_CONFIG_KEY: doc_config.get(category_access.SCOPE_CONFIG_KEY),
    }


def document_feedback_query(doc_config: Mapping[str, Any]) -> dict[str, Any]:
    """The ``query_feedback_by_date`` keyword arguments of those filters, as the route's read maps them."""
    return context_query_args(document_feedback_filters(doc_config))
