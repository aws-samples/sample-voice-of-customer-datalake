"""A change's impact read from a KB (codekb/impact.py): the packages holding the changed paths and their dependents,
through the declared dependencies the build kept in ``meta.package_edges`` and the resolved imports, each bounded."""
import json
import shutil
import sqlite3

from engineering.codekb import limits
from engineering.codekb.impact import change_impact, edges
from engineering.codekb.kbfile import open_kb
from engineering.codekb.query import Reader
from engineering.codekb.test import repo

TWO_PACKAGES = {
    'core/pyproject.toml': '[project]\nname = "acme-core"\n',
    'core/acme_core/__init__.py': '',
    'core/acme_core/maths.py': 'def double(x):\n    return 2 * x\n',
    'app/pyproject.toml': '[project]\nname = "acme-app"\ndependencies = ["acme-core>=1"]\n',
    'app/acme_app/__init__.py': '',
    'app/acme_app/main.py': 'from acme_core.maths import double\n\n\ndef run():\n    return double(2)\n',
    'docs/pyproject.toml': '[project]\nname = "acme-docs"\n',
}


def _opened(tmp_path):
    out, summary = repo.build(tmp_path, TWO_PACKAGES)
    assert summary['status'] == 'built'
    return out, Reader(open_kb(out))


def test_the_build_keeps_the_declared_edges_in_its_meta(tmp_path):
    out, _reader = _opened(tmp_path)
    kept = dict(repo.rows(out, "SELECT key, value FROM meta WHERE key = 'package_edges'"))
    assert json.loads(kept['package_edges']) == [['app', 'core']]


def test_a_change_to_core_reaches_the_app_that_depends_on_it_and_not_the_docs(tmp_path):
    _out, reader = _opened(tmp_path)
    answer = change_impact(reader.conn, ['core/acme_core/maths.py'], reader.kb)
    assert answer['changed_packages'] == ['core']
    assert [(item['package'], item['via'], item['depth']) for item in answer['impacted']] == [('app', 'core', 1)]
    assert answer['impacted'][0]['edge'] in ('imports', 'manifest')
    assert answer['approximate'] is True
    assert answer['kb']['commit'] == 'a' * 40


def test_a_new_file_is_held_by_the_deepest_package_above_it(tmp_path):
    _out, reader = _opened(tmp_path)
    answer = change_impact(reader.conn, ['app/acme_app/new.py', 'tools/script.sh'], reader.kb)
    assert answer['changed_packages'] == ['.', 'app']
    assert answer['impacted'] == []   # nothing depends on the app or the root


def test_a_hostile_package_edges_value_is_no_edge(tmp_path):
    out, _reader = _opened(tmp_path)
    values = ('{"not": "a list"}', '[["app", "nowhere"], ["app"], "x", ["core", "core"]]', 'not json')
    for number, value in enumerate(values):
        copy = tmp_path / f'edited-{number}.sqlite'
        shutil.copy(out, copy)
        conn = sqlite3.connect(copy)
        conn.execute("UPDATE meta SET value = ? WHERE key = 'package_edges'", (value,))
        conn.commit()
        conn.execute('VACUUM')
        conn.close()
        _packages, found, _truncated = edges(open_kb(copy))
        assert all(edge.reason == 'imports' for edge in found), value


def test_an_impact_read_cut_by_its_package_cap_says_so(tmp_path, monkeypatch):
    """Past ``limits.MAX_IMPACT_PACKAGES`` the paths of the packages left out may be held by the wrong one: the
    answer says it was cut (``truncated``), and a read under the caps says it was not."""
    _out, reader = _opened(tmp_path)
    assert change_impact(reader.conn, ['core/acme_core/maths.py'], reader.kb)['truncated'] is False
    monkeypatch.setattr(limits, 'MAX_IMPACT_PACKAGES', 1)
    packages, _found, truncated = edges(reader.conn)
    assert (len(packages), truncated) == (1, True)
    assert change_impact(reader.conn, ['core/acme_core/maths.py'], reader.kb)['truncated'] is True
