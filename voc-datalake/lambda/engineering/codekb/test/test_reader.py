"""The defensive reader: a KB file is untrusted, so anything but the exact voc-kb/1 file is refused before a query."""
import shutil
import sqlite3
import struct

import pytest

from engineering.codekb import schema
from engineering.codekb.kbfile import KbError, open_kb
from engineering.codekb.query import Reader
from engineering.codekb.test import repo


@pytest.fixture(scope='module')
def kb(tmp_path_factory):
    out, _summary = repo.build_named(tmp_path_factory.mktemp('kb'), 'py_app')
    return out


def _edited(kb, tmp_path, sql):
    copy = tmp_path / 'edited.sqlite'
    shutil.copy(kb, copy)
    conn = sqlite3.connect(copy)
    conn.executescript(sql)
    conn.commit()
    conn.execute('VACUUM')
    conn.close()
    return copy


def test_a_built_kb_opens(kb):
    conn = open_kb(kb)
    assert Reader(conn).kb['commit'] == 'a' * 40
    conn.close()


def test_a_db_with_an_extra_trigger_is_refused(kb, tmp_path):
    copy = _edited(kb, tmp_path, 'CREATE TRIGGER t AFTER INSERT ON meta BEGIN DELETE FROM files; END;')
    with pytest.raises(KbError, match='unexpected trigger t'):
        open_kb(copy)


def test_a_db_with_an_extra_view_is_refused(kb, tmp_path):
    copy = _edited(kb, tmp_path, 'CREATE VIEW v AS SELECT * FROM files;')
    with pytest.raises(KbError, match='unexpected view v'):
        open_kb(copy)


def test_a_db_with_an_extra_index_is_refused(kb, tmp_path):
    copy = _edited(kb, tmp_path, 'CREATE INDEX extra ON files(kind);')
    with pytest.raises(KbError, match='unexpected index extra'):
        open_kb(copy)


def test_a_db_with_a_dropped_index_is_refused(kb, tmp_path):
    copy = _edited(kb, tmp_path, 'DROP INDEX files_blob;')
    with pytest.raises(KbError, match='missing index files_blob'):
        open_kb(copy)


def test_a_wrong_application_id_is_refused(kb, tmp_path):
    copy = _edited(kb, tmp_path, 'PRAGMA application_id = 1;')
    with pytest.raises(KbError, match='application_id'):
        open_kb(copy)


def test_a_truncated_db_is_refused(kb, tmp_path):
    copy = tmp_path / 'cut.sqlite'
    copy.write_bytes(kb.read_bytes()[:-schema.PAGE_SIZE])
    with pytest.raises(KbError, match='truncated'):
        open_kb(copy)


def test_a_file_that_is_not_sqlite_is_refused(tmp_path):
    copy = tmp_path / 'not.sqlite'
    copy.write_bytes(b'x' * schema.PAGE_SIZE)
    with pytest.raises(KbError, match='not an SQLite file'):
        open_kb(copy)


def test_a_header_page_count_lie_is_refused(kb, tmp_path):
    data = bytearray(kb.read_bytes())
    data[28:32] = struct.pack('>I', struct.unpack('>I', data[28:32])[0] + 1)
    copy = tmp_path / 'lie.sqlite'
    copy.write_bytes(bytes(data))
    with pytest.raises(KbError, match='truncated'):
        open_kb(copy)


def test_reads_are_query_only(kb):
    conn = open_kb(kb)
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("INSERT INTO meta(key, value) VALUES ('x', 'y')")
    conn.close()


def test_attach_is_denied(kb, tmp_path):
    conn = open_kb(kb)
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute('ATTACH DATABASE ? AS other', (str(tmp_path / 'other.sqlite'),))
    conn.close()


def test_fts_ranks_a_name_first(kb):
    answer = Reader(open_kb(kb)).search('clamp')
    first = answer['results'][0]
    assert (first['result'], first['kind'], first['name'], first['path']) == ('symbol', 'function', 'clamp',
                                                                             'calc/util.py')


def test_search_finds_a_symbol_by_the_words_of_its_qualified_name(kb):
    results = Reader(open_kb(kb)).search('calculator total', kinds=['symbol'])['results']
    assert results[0]['qualname'] == 'Calculator.total'


def test_search_finds_a_symbol_by_its_docstring(kb):
    results = Reader(open_kb(kb)).search('running total', kinds=['symbol'])['results']
    assert [r['qualname'] for r in results] == ['Calculator', 'Calculator.total']   # both words first, then one


def test_search_refuses_an_unknown_kind(kb):
    with pytest.raises(KbError, match='kinds'):
        Reader(open_kb(kb)).search('add', kinds=['table'])


def test_search_refuses_a_limit_past_the_cap(kb):
    with pytest.raises(KbError, match='1 to 25'):
        Reader(open_kb(kb)).search('add', limit=26)


def test_search_text_is_matched_as_words_never_as_fts_syntax(kb):
    reader = Reader(open_kb(kb))
    assert reader.search('clamp" OR NEAR(')['results'][0]['name'] == 'clamp'   # OR and NEAR are words here
    assert reader.search('"clamp*')['results'][0]['name'] == 'clamp'


def test_symbol_answers_its_tests_and_counts(kb):
    [symbol] = Reader(open_kb(kb)).symbol('divide')['symbols']
    assert (symbol['qualname'], symbol['path'], symbol['start_line'], symbol['callers_count']) == \
        ('divide', 'calc/ops.py', 12, 2)
    assert [t['name'] for t in symbol['tests']] == ['test_divide']


def test_callers_walk_back_and_say_they_are_approximate(kb):
    answer = Reader(open_kb(kb)).callers('add', depth=2)
    assert [(c['qualname'], c['depth']) for c in answer['callers']] == \
        [('Calculator.total', 1), ('test_add', 1), ('main', 2)]
    assert answer['approximate'] is True


def test_callees_include_the_unresolved_by_name(kb):
    answer = Reader(open_kb(kb)).callees('clamp')
    assert [(c['name'], c['resolution']) for c in answer['callees']] == [('max', 'unresolved'), ('min', 'unresolved')]


def test_a_search_row_whose_ref_is_no_row_id_is_no_result(kb, tmp_path):
    """The file is untrusted: a hostile ``search.ref`` is skipped, never a crash (``int('x')``)."""
    copy = _edited(kb, tmp_path, "UPDATE search SET ref = 'x' WHERE kind = 'symbol' AND name = 'clamp';")
    results = Reader(open_kb(copy)).search('clamp')['results']
    assert ('symbol', 'clamp') not in [(item['result'], item['name']) for item in results]


def test_a_call_naming_a_symbol_the_kb_does_not_hold_is_listed_by_name(kb, tmp_path):
    """A hostile ``calls`` row whose far end is no symbol reads as an unresolved edge, never a crash (``None[0]``)."""
    copy = _edited(kb, tmp_path, "UPDATE calls SET callee_id = 987654 WHERE callee_name = 'max';")
    answer = Reader(open_kb(copy)).callees('clamp')
    assert sorted((c['name'], c['qualname']) for c in answer['callees']) == [('max', None), ('min', None)]


def test_module_lists_its_files_and_owners(kb):
    answer = Reader(open_kb(kb)).module(path='calc/ops.py')
    assert answer['key'] == 'm0001'
    assert answer['owners'] == ['@example-org/core']
    assert 'calc/ops.py' in [f['path'] for f in answer['files']]
    assert answer['machine_written'] is True


def test_changed_since_tells_added_modified_deleted_and_renamed(kb):
    reader = Reader(open_kb(kb))
    current = dict(reader.conn.execute('SELECT path, blob_sha FROM files').fetchall())
    current['calc/ops.py'] = '0' * 40
    current['calc/maths.py'] = current.pop('calc/util.py')
    current['new.py'] = '1' * 40
    del current['README.md']
    answer = reader.changed_since(current)
    assert (answer['added'], answer['modified'], answer['deleted']) == (['new.py'], ['calc/ops.py'], ['README.md'])
    assert answer['renamed'] == [{'from': 'calc/util.py', 'to': 'calc/maths.py'}]
