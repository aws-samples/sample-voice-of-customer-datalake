"""The configuration, job and audit rows of voc-aggregates and the persona rows of voc-projects are catalogued, every
one of them (TENETS.md D7; G140; shared/catalogue_settings.py, catalogue_jobs.py, catalogue_audit.py,
catalogue_personas.py).

- Every ``SETTINGS#`` / ``JOB#`` / ``AUDIT#`` partition the code spells is one the catalogues name, in voc-aggregates
  (``PARTITIONS``) or in another table (``ELSEWHERE``): a new row kind fails here until it is described.
- A value list the catalogue writes out (its constant lives outside shared/, where the metrics API's bundle cannot
  import it) equals the constant it copies.
- A copied persona stores only catalogued attributes; a generated one, and the settings, write-audit and job rows
  of the REST writers, are run in api/test/test_data_catalogue_rows_writers.py (they import the API's modules).
"""
from __future__ import annotations

import re
import typing
from collections.abc import Iterable
from pathlib import Path

import pytest

from shared import catalogue_audit, catalogue_jobs, catalogue_personas, catalogue_settings, data_catalogue

LAMBDA = Path(__file__).resolve().parents[2]
#: A string literal (or the static head of an f-string) that starts with one of the three families' prefixes.
LITERAL = re.compile(r"""(?<=['"])((?:SETTINGS|JOB|AUDIT)#[A-Za-z0-9_#.-]*)""")
FAMILIES = (catalogue_settings, catalogue_jobs, catalogue_audit)


def _patterns() -> list[str]:
    return [pattern for module in FAMILIES for pattern in (*module.PARTITIONS, *module.ELSEWHERE)]


def _matcher(pattern: str) -> re.Pattern[str]:
    """A catalogued partition as a regex: each ``{placeholder}`` any text (an f-string's head stops before it)."""
    return re.compile(''.join('.*' if part.startswith('{') else re.escape(part)
                              for part in re.split(r'(\{[^}]*\})', pattern) if part))


def _catalogued(literal: str, patterns: Iterable[str]) -> bool:
    """A literal is catalogued when it is a whole catalogued partition (a family's placeholder takes any text), or
    the start of one (a builder's prefix, ``'AUDIT#tombstone#'``, ``'JOB#'``)."""
    return any(_matcher(pattern).fullmatch(literal) or pattern.split('{', 1)[0].startswith(literal)
               for pattern in patterns)


def _product_literals() -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for path in LAMBDA.rglob('*.py'):
        relative = path.relative_to(LAMBDA).as_posix()
        if '/test/' in f'/{relative}' or path.name.startswith('test_') or path.name == 'conftest.py' \
                or relative.startswith('layers/'):
            continue
        for literal in LITERAL.findall(path.read_text(encoding='utf-8')):
            found.setdefault(literal, set()).add(relative)
    return found


def test_every_partition_the_code_spells_is_catalogued():
    patterns = _patterns()
    missing = {literal: sorted(paths) for literal, paths in _product_literals().items()
               if not _catalogued(literal, patterns)}
    assert missing == {}, 'describe the row kind in shared/catalogue_{settings,jobs,audit}.py (PARTITIONS or ELSEWHERE)'


@pytest.mark.parametrize('literal', ['SETTINGS#model_x', 'AUDIT#new_trail', 'JOB#nightly', 'AUDIT#tombstoned'])
def test_an_unknown_partition_would_be_reported(literal):
    assert not _catalogued(literal, _patterns())


@pytest.mark.parametrize('literal', ['SETTINGS#brand', 'AUDIT#tombstone#', 'AUDIT#tombstone#webscraper',
                                     'AUDIT#write#2026-12-28', 'JOB#', 'JOB#erasure', 'AUDIT#WS#'])
def test_a_catalogued_partition_or_a_builders_prefix_is_accepted(literal):
    assert _catalogued(literal, _patterns())


def test_the_scan_reads_the_writers():
    literals = _product_literals()
    assert {'SETTINGS#brand', 'JOB#erasure', 'AUDIT#delete'} <= set(literals)


@pytest.mark.parametrize('module', FAMILIES, ids=lambda module: module.__name__)
def test_a_partition_is_in_voc_aggregates_or_elsewhere_never_both(module):
    assert set(module.PARTITIONS).isdisjoint(module.ELSEWHERE)
    assert all(table.startswith('voc-') and table != 'voc-aggregates' for table in module.ELSEWHERE.values())
    pk = next(entry for entry in data_catalogue.catalogue(module.DATASET.name)['fields'] if entry['name'] == 'pk')
    assert pk['values'] == list(module.PARTITIONS)


def test_the_new_datasets_live_where_their_rows_do():
    tables = {name: data_catalogue.catalogue(name)['table'] for name in ('personas', 'settings', 'jobs', 'audit')}
    assert tables == {'personas': 'voc-projects', 'settings': 'voc-aggregates', 'jobs': 'voc-aggregates',
                      'audit': 'voc-aggregates'}


# ── The value lists copied from outside shared/ ──────────────────────────────────────────────────────────────────

def _values(dataset: str, name: str) -> list[str]:
    entry = next(entry for entry in data_catalogue.catalogue(dataset)['fields'] if entry['name'] == name)
    return entry.get('values', [])


def test_the_voices_are_the_voice_sessions():
    from shared.voice_sessions import VOICES
    assert tuple(VOICES) == catalogue_personas.VOICE_IDS


def test_the_copy_scopes_are_the_copy_routes():
    from shared.persona_copy import SourceScope
    assert set(catalogue_personas.COPY_SCOPES) == set(typing.get_args(SourceScope))


def test_the_retention_runs_values_are_the_workers():
    from jobs.retention import gone_copies, runs
    from shared import catalogue_jobs_erasure as erasure
    assert tuple(erasure.WAITING_FOR_VALUES) == (runs.WAITING_FOR_MIGRATION,)
    assert gone_copies.MODE in _values('jobs', 'kind')


# ── The writers ────────────────────────────────────────────────────────────────────────────────────────────────

def _names(dataset: str) -> set[str]:
    return {entry['name'] for entry in data_catalogue.catalogue(dataset)['fields']}


def test_a_copied_persona_stores_only_catalogued_attributes():
    from shared import persona_copy
    source = {'pk': 'PROJECT#p0', 'sk': 'PERSONA#pe0', 'persona_id': 'pe0', 'name': 'Ada', 'tagline': 't',
              'confidence': 'high', 'identity': {}, 'goals_motivations': {}, 'pain_points': {}, 'behaviors': {},
              'context_environment': {}, 'quotes': [], 'scenario': {}, 'research_notes': [], 'protected': True}
    now = '2026-12-28T00:00:00+00:00'
    origin = persona_copy.copied_from(source, scope='project', project_id='p0', project_name='Checkout',
                                      copied_by='sub-ada', now=now)
    item = persona_copy._new_item(source, 'p1', 'pe1', now, origin, None)
    assert set(item) - _names('personas') == set()
    assert {'copied_from', 'evidence', 'methodology'} <= set(item)
