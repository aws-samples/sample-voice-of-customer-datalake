"""The catalogues beside the feedback item's (8.00.00, G140; TENETS.md D7): a project's ``META`` row, its document
and persona rows (voc-projects), and voc-aggregates' Gold counters and its configuration, job and audit rows.

``GET /feedback/catalogue?dataset=projects|documents|personas|aggregates|settings|jobs|audit`` (``catalogue_for``; no
``dataset``, or
``feedback``: the processed feedback item's, shared/feedback_catalogue.py) answers the same shape as the feedback
item's, ``{version, table, steps, policy_effects, fields}``, one entry per stored attribute with ``name``, ``type``,
``meaning``, ``set_by``, ``always_present``, ``key``, ``pii``, ``under_redact``, ``under_summary_only`` and
``values`` when they are a closed list. No source's PII policy runs on these datasets (people, jobs and the
aggregator write them, from reviews the policy already applied to), so both policy columns say ``not_applicable``.
Each dataset is one module of entries (shared/catalogue_kit.py), the one source of its served catalogue, of its table
in docs/data-catalogue.md and of the dev mock's copy, pinned by shared/test/test_data_catalogues.py (and its writer
tests, test_data_catalogue_rows.py). A dataset's module is imported the first time it is asked for (``dataset``), so
the metrics API's cold start reads none of them. Static for the life of the code (no data, no configuration): the
same answer for every caller, ETag-cacheable like every GET. MCP: ``feedback_get_catalogue`` with ``dataset``.

A shared ontology (products, features, personas, problems, channels, customers connecting records across sources,
TENETS.md D7) is not here: it is later, until the owner defines it (TENETS.md, "Where the platform stands today").

Regenerate the doc and the mock with::

    cd voc-datalake/lambda && ../.venv/bin/python -m shared.data_catalogue
"""
from __future__ import annotations

import json
import sys
from functools import cache
from pathlib import Path
from typing import Any, Final

from shared import feedback_catalogue
from shared.catalogue_kit import NOT_APPLICABLE, Dataset, DatasetField, described_entry, write_marked_sections
from shared.exceptions import ValidationError

__all__ = ['catalogue_for']

#: The feedback item's catalogue, served when no ``dataset`` is named.
FEEDBACK_DATASET: Final = 'feedback'
#: Every dataset, in the order the route's 400 names them (``dataset`` imports each one's module).
DATASETS: Final = ('projects', 'documents', 'personas', 'aggregates', 'settings', 'jobs', 'audit')
#: Bumped when these catalogues' own shape (not a field) changes; the feedback item's has its own.
CATALOGUE_VERSION: Final = 1
_POLICY_EFFECTS: Final = ({
    'name': NOT_APPLICABLE,
    'meaning': "no source's PII policy runs on this dataset: people, jobs and the aggregator write it, from reviews "
               'the policy already applied to',
},)


@cache
def dataset(name: str) -> Dataset:
    """The dataset ``name`` (one of ``DATASETS``), its module imported on first use; KeyError for any other."""
    match name:
        case 'projects':
            from shared import catalogue_projects
            return catalogue_projects.DATASET
        case 'documents':
            from shared import catalogue_documents
            return catalogue_documents.DATASET
        case 'personas':
            from shared import catalogue_personas
            return catalogue_personas.DATASET
        case 'aggregates':
            from shared import catalogue_aggregates
            return catalogue_aggregates.DATASET
        case 'settings':
            from shared import catalogue_settings
            return catalogue_settings.DATASET
        case 'jobs':
            from shared import catalogue_jobs
            return catalogue_jobs.DATASET
        case 'audit':
            from shared import catalogue_audit
            return catalogue_audit.DATASET
    raise KeyError(name)


def _entry(field: DatasetField) -> dict[str, Any]:
    entry = described_entry(field, NOT_APPLICABLE, NOT_APPLICABLE)
    if field.values:
        entry['values'] = list(field.values)
    return entry


@cache
def catalogue(name: str) -> dict[str, Any]:
    """The catalogue of the dataset ``name`` (a key of ``DATASETS``), in the feedback catalogue's shape. Built once
    per container; callers must not mutate it."""
    declared = dataset(name)
    return {
        'version': CATALOGUE_VERSION,
        'table': declared.table,
        'steps': [{'name': step, 'meaning': meaning} for step, meaning in declared.steps.items()],
        'policy_effects': [dict(effect) for effect in _POLICY_EFFECTS],
        'fields': [_entry(field) for field in declared.fields],
    }


def catalogue_for(requested: object) -> dict[str, Any]:
    """The catalogue ``?dataset=`` names: the feedback item's for none (or ``feedback``), else that dataset's; a 400
    for any other value."""
    if requested is None or requested == FEEDBACK_DATASET:
        return feedback_catalogue.catalogue()
    if isinstance(requested, str) and requested in DATASETS:
        return catalogue(requested)
    raise ValidationError(f"dataset must be one of: {', '.join([FEEDBACK_DATASET, *DATASETS])}")


# ── docs/data-catalogue.md and the dev mock ──────────────────────────────────────────────────────────────────────
DOC_PATH: Final = feedback_catalogue.DOC_PATH
#: The dev mock serves this copy (frontend/mock-feedback-catalogue.js, ``?dataset=``), written with the doc.
MOCK_PATH: Final = Path(__file__).resolve().parents[2] / 'frontend' / 'mock-data-catalogues.json'


def start_marker(name: str) -> str:
    return f'<!-- catalogue:{name}:start (generated by `python -m shared.data_catalogue`; do not edit) -->'


def end_marker(name: str) -> str:
    return f'<!-- catalogue:{name}:end -->'


def _row(entry: dict[str, Any]) -> str:
    flags = [*(['always'] if entry['always_present'] else []), *(['key'] if entry['key'] else [])]
    cells = [f"`{entry['name']}`", entry['type'], feedback_catalogue.table_cell(entry['meaning']), ', '.join(entry['set_by']), entry['pii'],
             ', '.join(f'`{value}`' for value in entry.get('values', [])), ' '.join(flags)]
    return f"| {' | '.join(cells)} |"


def render_markdown(name: str) -> str:
    """The generated table of the dataset ``name`` (the part of the doc between its markers)."""
    header = '| Attribute | Type | Meaning | Set by | PII | Values | |\n|---|---|---|---|---|---|---|'
    return '\n'.join([header, *(_row(entry) for entry in catalogue(name)['fields'])])


def mock_json() -> str:
    """Every dataset's catalogue as the dev mock serves it (stable JSON, sorted keys, one trailing newline)."""
    every = {name: catalogue(name) for name in DATASETS}
    return json.dumps(every, indent=2, ensure_ascii=False, sort_keys=True) + '\n'


def _write_doc() -> int:
    return write_marked_sections(DOC_PATH, ((start_marker(name), end_marker(name), render_markdown(name),
                                             f'the {name} catalogue') for name in DATASETS), MOCK_PATH, mock_json())


if __name__ == '__main__':
    sys.exit(_write_doc())
