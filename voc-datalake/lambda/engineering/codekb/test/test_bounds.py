"""The caps, each enforced where it is documented and never silent; and names the KB must never hold."""
import os
import shutil
import sqlite3

import pytest

from engineering.codekb import limits, query
from engineering.codekb.index import build as builder
from engineering.codekb.index import cluster
from engineering.codekb.index import files as listing
from engineering.codekb.index.parse import Import
from engineering.codekb.index.resolve import Resolver
from engineering.codekb.kbfile import KbError, open_kb
from engineering.codekb.query import Reader
from engineering.codekb.test import repo


def _python(count):
    return {f'm{i:03d}.py': f'def f{i}():\n    return g{i}()\n' for i in range(count)}


def test_the_build_wide_symbol_cap_keeps_the_files_and_drops_their_rows(tmp_path, monkeypatch):
    monkeypatch.setattr(limits, 'MAX_SYMBOLS', 5)   # each file: one definition (its module symbol is the build's)
    out, summary = repo.build(tmp_path, _python(8))
    assert summary['status'] == 'partial'
    assert summary['skipped'] == {'row_cap': 3}
    assert repo.rows(out, "SELECT count(*) FROM files WHERE parse_status = 'not_parsed'") == [(3,)]


def test_the_call_cap_makes_the_kb_partial(tmp_path, monkeypatch):
    monkeypatch.setattr(limits, 'MAX_CALLS', 4)
    out, summary = repo.build(tmp_path, _python(8))
    assert summary['status'] == 'partial'
    assert repo.rows(out, 'SELECT count(*) FROM calls') == [(4,)]


def test_bytes_past_the_total_cap_are_too_large(tmp_path, monkeypatch):
    monkeypatch.setattr(limits, 'MAX_TOTAL_BYTES', 60)
    _out, summary = repo.build(tmp_path, _python(4))   # 30 bytes each: two fit
    assert summary['skipped'] == {'too_large': 2}


def test_a_kb_over_its_size_cap_is_refused_and_never_written(tmp_path, monkeypatch):
    monkeypatch.setattr(limits, 'MAX_DB_BYTES', 10_000)
    out, summary = repo.build(tmp_path, _python(4))
    assert summary['status'] == 'refused'
    assert 'over 10000' in summary['reason']
    assert not out.exists()
    assert not out.with_name(out.name + '.building').exists()


def test_a_listing_past_the_file_cap_is_a_refusal_never_a_crash(tmp_path, monkeypatch):
    def too_many(_repo):
        raise listing.ListingError('more than 200000 files')
    monkeypatch.setattr(listing, 'ls_files', too_many)
    source = builder.Source('c1', 'main', 'a' * 40, 1)
    assert builder.build(tmp_path, tmp_path / 'kb.sqlite', source) == {
        'status': 'refused', 'reason': 'more than 200000 files', 'schema': 'voc-kb/1', 'commit': 'a' * 40}


def test_a_name_with_an_email_address_or_not_utf8_is_never_listed(tmp_path):
    files = {'ok.py': 'x = 1\n', 'docs/someone@example.com.md': '# notes\n'}
    out, summary = repo.build(tmp_path, files)
    assert repo.rows(out, 'SELECT path FROM files') == [('ok.py',)]
    assert summary['skipped'] == {'email_in_path': 1}
    entries = listing.parse_listing(b'100644 ' + b'a' * 40 + b' 0\tbad\xff.py\0')
    _files, _sources, skipped = listing.classify(entries, {}, lambda _path, _limit: b'x = 1\n')
    assert skipped == {'bad_name': 1}


def test_a_config_file_holding_a_key_is_secret_suspect(tmp_path):
    out, _ = repo.build(tmp_path, {'deploy/values.yaml': 'aws_key: AKIAIOSFODNN7EXAMPLE\n'})
    assert repo.rows(out, 'SELECT kind FROM files') == [('secret_suspect',)]


def test_the_reader_never_blocks_on_a_fifo_or_follows_a_link_inside(tmp_path):
    root = tmp_path / 'repo'
    root.mkdir()
    os.mkfifo(root / 'pipe.py')
    (root / 'real.py').write_text('x = 1\n')
    (root / 'link.py').symlink_to(root / 'real.py')
    read = listing.reader(root)
    assert read('pipe.py', 100) is None
    assert read('link.py', 100) is None
    assert read('real.py', 100) == b'x = 1\n'


def test_a_call_name_holding_an_email_is_masked(tmp_path):
    out, _ = repo.build(tmp_path, {'run.sh': 'ops.team@mail.example.org --help\n'})
    assert repo.rows(out, 'SELECT callee_name FROM calls') == [('[EMAIL]',)]


def test_callees_stop_at_their_limit_even_when_unresolved(tmp_path):
    body = ''.join(f'    u{i}()\n' for i in range(30))
    out, _ = repo.build(tmp_path, {'a.py': f'def f():\n{body}'})
    assert len(Reader(open_kb(out)).callees('f', limit=5)['callees']) == 5


def test_a_hostile_kbs_oversized_fields_are_cut_and_its_bad_json_refused(tmp_path):
    out, _ = repo.build(tmp_path, {'a.py': 'def f():\n    return 1\n'})
    copy = tmp_path / 'hostile.sqlite'
    shutil.copy(out, copy)
    conn = sqlite3.connect(copy)
    conn.execute("UPDATE symbols SET doc = ?, signature = ? WHERE name = 'f'", ('d' * 100_000, 's' * 100_000))
    conn.execute('UPDATE modules SET paths = ?', ('[' * 50_000,))
    conn.commit()
    conn.execute('VACUUM')
    conn.close()
    reader = Reader(open_kb(copy))
    [symbol] = reader.symbol('f')['symbols']
    assert (len(symbol['doc']), len(symbol['signature'])) == (limits.MAX_DOC_CHARS, limits.MAX_SIGNATURE_CHARS)
    with pytest.raises(KbError, match='JSON'):
        reader.module(path='a.py')


def test_search_filters_page_through_the_ranking(tmp_path):
    files = {f'src/m{i:03d}.py': f'def target_{i}():\n    pass\n' for i in range(150)}
    files['zz/only.py'] = 'def target_x():\n    pass\n'
    out, _ = repo.build(tmp_path, files)
    results = Reader(open_kb(out)).search('target', kinds=['symbol'], path_prefix='zz/')['results']
    assert [r['path'] for r in results] == ['zz/only.py']
    assert query.SEARCH_SQL.endswith('LIMIT ? OFFSET ?')


def test_the_module_count_holds_after_the_splits(monkeypatch):
    monkeypatch.setattr(limits, 'MAX_MODULES', 3)
    lines = {f'big/f{i:02d}.py': limits.MODULE_TARGET_LINES for i in range(6)}
    lines.update({f'small{i}/f.py': 10 for i in range(4)})
    edges = {(f'big/f{i:02d}.py', f'big/f{j:02d}.py'): 3.0 for i in range(6) for j in range(i + 1, 6)}
    assert len(cluster.cluster(lines, edges)) <= 3


def test_a_modules_paths_fall_back_to_the_root_past_the_cap():
    assert cluster.prefixes([f'top{i}.py' for i in range(30)], cap=20) == ('',)


def test_a_relative_import_past_the_top_resolves_nowhere():
    resolver = Resolver({'a/b.py': 'python', 'c.py': 'python'}, {})
    assert resolver.resolve_import('a/b.py', 'python', Import(1, '....c')) is None
