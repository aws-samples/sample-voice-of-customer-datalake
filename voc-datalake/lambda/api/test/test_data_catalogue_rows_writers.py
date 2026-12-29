"""The settings API's REST writers store only what the settings, jobs and audit catalogues name, and a generated
persona only what the personas catalogue names (TENETS.md D7; G140; shared/catalogue_settings.py, catalogue_jobs.py,
catalogue_audit.py, catalogue_personas.py).

The writers are RUN, not read: in the cross-workspace suite's settings world, A's admin saves categories, dimensions,
source profiles, the brand, a resolved problem, the company context and the time-saved baselines, inside A and for the
deployment, starts an erasure and a category reprocess; then every ``SETTINGS#``, ``JOB#`` and ``AUDIT#`` row of
voc-aggregates (a workspace's with ``WS#{ws}#`` before it; the seeded rows too) holds only catalogued attributes, so
adding a stored attribute without describing it fails here. The value lists the catalogues copy from the API's
modules are pinned to them.
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import boto3
import pytest
from cross_workspace_worlds import ADA, WORLDS, WS_A

from shared import aws, catalogue_audit, catalogue_settings, data_catalogue, write_audit

#: The write audit as it runs (api/test/conftest.py turns it off for the handler suites): its rows are catalogued.
REAL_RECORD_WRITE = write_audit.record_write

WS_PREFIX = 'WS#'
FAMILIES = {'SETTINGS#': 'settings', 'JOB#': 'jobs', 'AUDIT#': 'audit'}

#: (path, method, body): each one a write of a different row kind.
WRITES: tuple[tuple[str, str, dict[str, Any]], ...] = (
    ('/settings/categories', 'PUT', {'categories': [{'name': 'delivery', 'subcategories': [{'name': 'late'}]}]}),
    ('/settings/dimensions', 'PUT', {'dimensions': [{'key': 'terrain', 'values': [{'name': 'gravel'}]}]}),
    ('/settings/sources', 'PUT', {'sources': [{'id': 'webscraper', 'pii': 'redact'}]}),
    ('/settings/brand', 'PUT', {'brand_name': 'Example Air', 'brand_handles': ['@exampleair']}),
    ('/settings/resolved-problems', 'PUT', {'key': 'delivery:late:slow', 'resolved': True}),
    ('/settings/company-context', 'PUT', {'vision': 'Fly on time', 'objectives': []}),
    ('/settings/adoption', 'PUT', {'baselines': {'prd': 4}, 'note': 'From the team'}),
    ('/settings/erasure', 'POST', {'field': 'email', 'value': 'rider@example.com', 'legal_basis': 'GDPR art. 17'}),
    ('/settings/categories/reprocess', 'POST', {'mode': 'processed', 'days': 7}),
)


@pytest.fixture
def world(lambda_context, monkeypatch):
    monkeypatch.setattr(write_audit, 'record_write', REAL_RECORD_WRITE)
    monkeypatch.setenv('AGGREGATES_TABLE', 'aggregates')  # the write audit's deployment rows (shared/write_audit.py)
    # The write audit's resource is process-wide (shared/aws.py) and comes from boto3's default session; a session a
    # module imported earlier made before moto was imported lacks moto's handler (its calls would leave the machine),
    # so the world gets a fresh session and resource inside the mock.
    monkeypatch.setattr(boto3, 'DEFAULT_SESSION', None)
    monkeypatch.setattr(aws, '_dynamodb_resource', None)
    with WORLDS['settings_handler.py'](lambda_context) as built:
        yield built


def _names(dataset: str) -> set[str]:
    return {entry['name'] for entry in data_catalogue.catalogue(dataset)['fields']}


def _family(pk: str) -> str | None:
    """The catalogue a voc-aggregates row belongs to (``WS#{ws}#`` taken off a workspace's), None for any other."""
    if pk.startswith(WS_PREFIX):
        pk = pk.split('#', 2)[2] if pk.count('#') >= 2 else pk
    return next((dataset for prefix, dataset in FAMILIES.items() if pk.startswith(prefix)), None)


def _write_everything(world) -> None:
    for ws in (WS_A, None):
        for path, method, body in WRITES:
            status, answer = world.call(method, path, ws=ws, caller=ADA, body=body)
            assert status in (200, 201, 202), (path, ws, answer)


def test_every_settings_job_and_audit_row_holds_only_catalogued_attributes(world):
    _write_everything(world)
    rows = boto3.resource('dynamodb', region_name='us-east-1').Table('aggregates').scan()['Items']
    by_family: dict[str, list[dict[str, Any]]] = {dataset: [] for dataset in FAMILIES.values()}
    for row in rows:
        family = _family(str(row['pk']))
        if family is not None:
            by_family[family].append(row)
    for dataset, held in by_family.items():
        assert held, f'no {dataset} row was written'
        stored = set().union(*(set(row) for row in held))
        assert stored - _names(dataset) == set(), dataset
    # The writes reached the row kinds the test is about.
    assert {str(row['pk']) for row in by_family['settings']} >= {'SETTINGS#categories', f'WS#{WS_A}#SETTINGS#brand',
                                                                 'SETTINGS#adoption', f'WS#{WS_A}#SETTINGS#sources'}
    assert {str(row['pk']) for row in by_family['jobs']} >= {'JOB#erasure', f'WS#{WS_A}#JOB#category_reprocess'}
    assert any(str(row['pk']).startswith('AUDIT#write#') for row in by_family['audit'])


# ── A generated persona ────────────────────────────────────────────────────────────────────────────────────────

def test_a_generated_personas_row_stores_only_catalogued_attributes():
    import projects
    items = projects._build_persona_items(
        'proj_1', [{'name': 'Ada', 'gender': 'female', 'supporting_evidence': ['Review #1']}],
        [{'feedback_id': 'fb_1', 'source_platform': 'web'}], persona_count=1, source_breakdown={'web': 1},
        llm_time=10, now_dt=datetime(2026, 12, 28, tzinfo=UTC), model_id='m', date_basis='imported',
        input_ids=['fb_1'], workspace=None)
    (_pid, _persona, item), = items
    item['avatar_failed'] = True
    assert set(item) - _names('personas') == set()
    always = {entry['name'] for entry in data_catalogue.catalogue('personas')['fields'] if entry['always_present']}
    assert always <= set(item)


# ── The value lists copied from the API's modules ──────────────────────────────────────────────────────────────

def test_the_audit_kinds_and_partitions_the_api_writes_are_catalogued():
    import settings_handler
    import users_handler
    kinds = set(catalogue_audit.AUDIT_KINDS)
    assert {users_handler.PLATFORM_ADMIN_GRANT, users_handler.PLATFORM_ADMIN_REVOKE,
            settings_handler.MODEL_CHECK_AUDIT_KIND, settings_handler.SOURCE_DEFAULT_AUDIT_KIND} <= kinds
    assert {settings_handler.MODEL_CHECK_AUDIT_PK, settings_handler.SOURCE_DEFAULT_AUDIT_PK} <= set(
        catalogue_audit.PARTITIONS)


def test_the_design_references_statuses_are_the_ones_the_routes_and_reads_set():
    """The statuses are inline literals of the settings routes and shared/design_references.py: each one the
    catalogue names is spelled there, and the routes write no other."""
    import inspect
    import re

    import settings_handler
    from shared import design_references
    source = inspect.getsource(settings_handler) + inspect.getsource(design_references)
    # Every status a reference row is given by name (the archive's by its update's value), and nothing else of them.
    given = set(re.findall(r"'status': '([a-z_]+)'", source)) | set(re.findall(r"':archived': '([a-z_]+)'", source))
    assert given & {'pending', 'ready', 'error', 'archived', 'failed'} == set(catalogue_settings.REFERENCE_STATUSES)
