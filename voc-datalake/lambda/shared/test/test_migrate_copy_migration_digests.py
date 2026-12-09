"""``migration_digests`` (scripts/workspaces/migrate_copy.py), the digests M3's delta judges "the migration's own" by:
every call names the family a one-digest record belongs to (the design tools', the Radar Exa key's), or none for a
step with no such record (the plugins'), so no step's record is ever read as another family's. Train 32's deferred
nit on 7.488.00 and 7.489.00 (the default that filed any one-digest record as the design tools')."""
from __future__ import annotations

import pytest

from shared.test.migrate_scripts import migrate_copy_script


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


def test_a_one_digest_record_is_the_named_familys(script):
    rows = [{'digest': 'd1'}, {'digest': 'd2', 'put_before': {script.RADAR_EXA: ['d0']}}]

    assert script.migration_digests(rows, single=script.RADAR_EXA) == {script.RADAR_EXA: frozenset({'d0', 'd1', 'd2'})}
    assert script.migration_digests(rows[:1], single=script.DESIGN_TOOLS) == {script.DESIGN_TOOLS: frozenset({'d1'})}


def test_every_call_names_its_family(script):
    with pytest.raises(TypeError):
        script.migration_digests([{'digest': 'd1'}])


def test_a_one_digest_record_where_the_caller_names_none_is_refused(script):
    """A plugins' step has no one-digest record: one there is never filed under some family by default."""
    with pytest.raises(ValueError, match="a one-digest record in a step that names no family for it"):
        script.migration_digests([{'digests': {'github_issues': 'p1'}}, {'digest': 'd1'}], single=None)


def test_the_plugins_records_read_as_before(script):
    rows = [{'digests': {'github_issues': 'p1'}}, {'targets': {'github_issues': 'p2', 'webscraper': 'w1'}},
            {'put_before': {'github_issues': ['p0']}}]

    assert script.migration_digests(rows, single=None) == {'github_issues': frozenset({'p0', 'p1', 'p2'}),
                                                           'webscraper': frozenset({'w1'})}


def test_record_keys_docstring_names_every_one_record_step(script):
    doc = script.record_key.__doc__ or ''
    assert all(name in doc for name in ("the plugins'", "the design tools'", "the Radar Exa key's")), doc


def test_put_before_names_its_family_too(script):
    """A pass's carried digests (``put_before``) follow the same rule: named at every call, refused where none is."""
    row = {'digest': 'd1', 'targets': {script.RADAR_EXA: 'd2'}}

    assert script.put_before(row, single=script.RADAR_EXA) == {script.RADAR_EXA: ['d1', 'd2']}
    with pytest.raises(TypeError):
        script.put_before(row)
    with pytest.raises(ValueError, match="a one-digest record in a step that names no family for it"):
        script.put_before(row, single=None)
    assert script.put_before({'digests': {'github_issues': 'p1'}}, single=None) == {'github_issues': ['p1']}
