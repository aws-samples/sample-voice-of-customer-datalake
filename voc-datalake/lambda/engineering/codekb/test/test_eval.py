"""The eval's measures on the fixture repository and its gold (eval/gold/fixture.json), and its command line."""
import json
from pathlib import Path

from engineering.codekb.eval import run
from engineering.codekb.kbfile import open_kb
from engineering.codekb.query import Reader
from engineering.codekb.test import repo

GOLD = Path(run.__file__).resolve().parent / 'gold' / 'fixture.json'


def test_the_fixture_meets_every_bar(tmp_path):
    out, _ = repo.build_named(tmp_path, 'py_app')
    measures = run.measure(Reader(open_kb(out)), json.loads(GOLD.read_text()))
    assert measures == {'symbol_top1': 1.0, 'callers_precision': 1.0, 'callers_recall': 1.0, 'recall_at_10': 1.0}
    assert run.below_bars(measures) == []


def test_a_measure_under_its_bar_is_named():
    assert run.below_bars({'symbol_top1': 0.9, 'callers_precision': 0.8, 'callers_recall': None,
                           'recall_at_10': 0.7}) == ['symbol_top1']


def test_a_wrong_answer_counts_against_top_1(tmp_path):
    out, _ = repo.build_named(tmp_path, 'py_app')
    gold = {'definitions': [{'name': 'add', 'path': 'calc/ops.py', 'line': 8}]}
    assert run.measure(Reader(open_kb(out)), gold)['symbol_top1'] == 0.0


def test_a_symbol_the_kb_does_not_hold_has_no_callers(tmp_path):
    out, _ = repo.build_named(tmp_path, 'py_app')
    gold = {'callers': [{'symbol': 'missing', 'path': 'calc/ops.py', 'callers': [{'path': 'a.py', 'qualname': 'f'}]}]}
    measures = run.measure(Reader(open_kb(out)), gold)
    assert (measures['callers_precision'], measures['callers_recall']) == (None, 0.0)


def _checkout(root: Path) -> Path:
    return repo.checkout(root, repo.manifest('py_app')['files'])


def test_the_command_line_builds_a_checkout_and_reports_every_measure_at_its_bar(tmp_path, capsys):
    code = run.main(['--repo', str(_checkout(tmp_path / 'repo')), '--gold', str(GOLD), '--out', str(tmp_path)])
    report = json.loads(capsys.readouterr().out)
    assert (code, report['repo'], report['status'], report['below']) == (0, 'py_app', 'built', [])
    assert report['symbol_top1'] == 1.0
    assert (tmp_path / 'kb.sqlite').is_file()


def test_the_command_line_refuses_a_gold_made_for_another_commit(tmp_path, capsys):
    gold = tmp_path / 'gold.json'
    gold.write_text(json.dumps({**json.loads(GOLD.read_text()), 'commit': 'f' * 40}))
    code = run.main(['--repo', str(_checkout(tmp_path / 'repo')), '--gold', str(gold), '--out', str(tmp_path)])
    assert code == 2
    assert 'the gold is for' in json.loads(capsys.readouterr().out)['error']
