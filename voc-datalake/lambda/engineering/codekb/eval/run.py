"""The KB's quality and scale on a real repository, against hand-checked gold (run from the repository root).

  voc-datalake/.venv/bin/python voc-datalake/lambda/engineering/codekb/eval/run.py
    --repo <checkout at the gold's commit> --gold <gold.json> [--workers N] [--out <dir>]

Builds the checkout's KB, then measures, against the gold file (``gold/README.md`` has its shape):
- build seconds, DB bytes, files and symbols;
- symbol top-1: of the gold definitions, the share whose first ``symbol`` answer is the gold path and line;
- callers precision and recall: of the gold functions, the callers the KB names against the gold's;
- recall@10: of the gold questions, the share with an expected path among the first ten search results.
It prints the measures as JSON and exits 1 when one is under its bar (``BARS``), 2 when the gold's commit is not the
checkout's. Nothing leaves the machine; the gold is made once, offline, from a type checker's answers.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

if __package__ in (None, ''):   # run as a script: the lambda/ root, so `engineering` imports
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from engineering.codekb.index.build import Source, build
from engineering.codekb.kbfile import KbError, open_kb
from engineering.codekb.query import Reader

BARS = {'symbol_top1': 0.95, 'callers_precision': 0.80, 'callers_recall': 0.70, 'recall_at_10': 0.70}


def _share(hits: int, total: int) -> float | None:
    return round(hits / total, 4) if total else None


def measure(reader: Reader, gold: dict) -> dict:
    """The quality measures of an opened KB against ``gold``."""
    top1 = 0
    for item in gold.get('definitions', []):
        found = reader.symbol(item['name'])['symbols']
        top1 += bool(found) and (found[0]['path'], found[0]['start_line']) == (item['path'], item['line'])
    named = wanted = matched = 0
    for item in gold.get('callers', []):
        try:
            answer = reader.callers(item['symbol'], path=item.get('path'), limit=100)['callers']
        except KbError:
            answer = []
        got = {(c['path'], c['qualname']) for c in answer}
        expected = {(c['path'], c['qualname']) for c in item['callers']}
        named += len(got)
        wanted += len(expected)
        matched += len(got & expected)
    recalled = 0
    for item in gold.get('questions', []):
        paths = {r.get('path') for r in reader.search(item['question'], limit=10)['results']}
        recalled += bool(paths & set(item['expect']))
    return {'symbol_top1': _share(top1, len(gold.get('definitions', []))),
            'callers_precision': _share(matched, named), 'callers_recall': _share(matched, wanted),
            'recall_at_10': _share(recalled, len(gold.get('questions', [])))}


def below_bars(measures: dict) -> list[str]:
    return [name for name, bar in BARS.items() if measures.get(name) is not None and measures[name] < bar]


def _head(repo: Path) -> str:
    done = subprocess.run(['git', '-C', str(repo), 'rev-parse', 'HEAD'], capture_output=True, text=True, check=False)
    return done.stdout.strip()


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog='voc-datalake/lambda/engineering/codekb/eval/run.py')
    parser.add_argument('--repo', required=True, type=Path)
    parser.add_argument('--gold', required=True, type=Path)
    parser.add_argument('--workers', type=int, default=2)
    parser.add_argument('--out', type=Path, default=None)
    args = parser.parse_args(argv)
    gold = json.loads(args.gold.read_text())
    commit = _head(args.repo)
    if gold.get('commit') and gold['commit'] != commit:
        print(json.dumps({'error': f'the gold is for {gold["commit"]}, the checkout is at {commit}'}))
        return 2
    out_dir = args.out or Path(tempfile.mkdtemp(prefix='kb-eval-'))
    out = out_dir / 'kb.sqlite'
    out.unlink(missing_ok=True)
    started = time.monotonic()
    summary = build(args.repo, out, Source(gold.get('name', 'eval'), 'eval', commit, int(time.time())),
                    workers=args.workers)
    seconds = round(time.monotonic() - started, 1)
    measures = measure(Reader(open_kb(out)), gold)
    report = {'repo': gold.get('name'), 'commit': commit, 'seconds': seconds, 'bytes': summary['bytes'],
              'files': summary['counts']['files'], 'symbols': summary['counts']['symbols'],
              'status': summary['status'], **measures, 'below': below_bars(measures)}
    print(json.dumps(report, indent=1))
    return 1 if report['below'] else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
