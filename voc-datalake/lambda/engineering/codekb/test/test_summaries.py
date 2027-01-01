"""The KB's rule-made summaries (KB-3, codekb/index/summaries.py): each file's, module's and package's, the overview's
three sections, none of a file that looks like it holds a credential, and the reader answering them."""
import json

from engineering.codekb.index.summaries import MAX_SUMMARY_CHARS, NEVER_SUMMARISED, summarise
from engineering.codekb.index.write import Rows
from engineering.codekb.kbfile import open_kb
from engineering.codekb.query import Reader
from engineering.codekb.test import repo


def test_every_file_but_a_secret_suspect_has_a_summary_naming_what_it_defines(tmp_path):
    out, _ = repo.build_named(tmp_path, 'py_app')
    summaries = dict(repo.rows(out, 'SELECT path, summary FROM files'))
    assert summaries['.env'] is None   # secret_suspect by its name: never summarised
    assert summaries['calc/ops.py'] is None   # secret_suspect by its fake access key (files.py _holds_secret)
    # The same module without its key is a source file, summarised by what it defines and the test that uses it.
    files = dict(repo.manifest('py_app')['files'])
    files['calc/ops.py'] = files['calc/ops.py'].replace(', key AKIAIOSFODNN7EXAMPLE', '')
    assert 'AKIA' not in files['calc/ops.py']   # (the fixture's key is gone, so this file is a source file)
    out, _ = repo.build(tmp_path / 'keyless', files)
    summaries = dict(repo.rows(out, 'SELECT path, summary FROM files'))
    ops = summaries['calc/ops.py']
    assert ops.startswith('A source file (python, ')
    assert 'defining' in ops
    assert 'add' in ops
    assert 'divide' in ops
    assert 'test file' in ops   # tests/test_ops.py exercises it
    assert all(len(text) <= MAX_SUMMARY_CHARS for text in summaries.values() if text)


def test_modules_and_packages_get_a_title_a_summary_and_their_hashes(tmp_path):
    out, _ = repo.build_named(tmp_path, 'py_app')
    modules = repo.rows(out, 'SELECT title, summary, details, summary_hash FROM modules')
    assert modules
    assert all(title and summary and hashed for title, summary, _details, hashed in modules)
    assert all(set(json.loads(details)) == {'languages', 'kinds', 'uses', 'used_by'} for _t, _s, details, _h in modules)
    packages = dict(repo.rows(out, 'SELECT path, summary FROM packages'))
    assert packages['.'].startswith("The repository's root package: ")


def test_the_overview_has_three_rule_made_sections_and_no_business_one(tmp_path):
    out, _ = repo.build_named(tmp_path, 'py_app')
    rows = repo.rows(out, 'SELECT section, text, citations, model, written_at FROM overview ORDER BY section')
    assert [row[0] for row in rows] == ['architecture', 'deployment', 'technology']
    assert all(model is None and written_at is None for *_rest, model, written_at in rows)
    deployment = {row[0]: row for row in rows}['deployment']
    assert 'Dockerfile' in deployment[1]
    assert 'Dockerfile' in json.loads(deployment[2])
    assert all('.env' not in text and '.env' not in citations for _s, text, citations, _m, _w in rows)


def test_the_reader_answers_the_summaries(tmp_path):
    out, _ = repo.build_named(tmp_path, 'py_app')
    reader = Reader(open_kb(out))
    module = reader.module(path='calc/ops.py')
    assert module['summary']
    assert module['title']
    assert module['machine_written'] is True
    assert any(item['summary'] for item in module['files'])
    overview = reader.overview()
    assert {section['section'] for section in overview['sections']} == {'architecture', 'deployment', 'technology'}
    assert all(package['summary'] for package in overview['packages'])


def test_summaries_are_made_from_the_rows_alone_and_skip_the_never_summarised_kinds():
    rows = Rows(packages=[(1, '.', '', '[]')], modules=[(1, 'm1', 2, 10, '["src"]')],
                files=[(1, 'src/a.py', 'b' * 40, 'python', 'source', 10, 5, 1, 1, 'ok'),
                       (2, 'src/.env', 'c' * 40, None, 'secret_suspect', 10, 5, 1, 1, 'not_parsed')],
                symbols=[(1, 1, None, 'function', 'run', 'run', 1, 5, '', '', 1, 'x', 'y')])
    made = summarise(rows)
    assert set(made.files) == {1}
    assert 'secret_suspect' in NEVER_SUMMARISED
    assert 'run' in made.files[1][0]
    assert '.env' not in made.modules[1][1]
    assert made.modules[1][0] == 'src'
    assert summarise(rows) == made   # the same rows, the same text
