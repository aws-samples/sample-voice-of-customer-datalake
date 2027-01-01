"""The code knowledge base's command in an engineering image: /opt/voc/kb.py (root-owned), run isolated with the
harness's own Python (``/opt/voc/python/bin/python3 -I``, written ``python3 -I`` below).

  python3 -I /opt/voc/kb.py check
      Every grammar loads, compiles its queries and parses a snippet; FTS5 opens; the versions are printed as JSON.
      Exit 1 on any problem (the validate hook fails the image).
  python3 -I /opt/voc/kb.py index --repo <checkout> --out <kb.sqlite> --connection <id> --branch <name>
                                  --commit <sha> [--built-at <unix seconds>] [--workers <n, at least 2>]
                                  [--seconds <the build's bound, at most the indexer's 45 minutes>]
      Builds the checkout's KB (lambda/engineering/codekb/index/build.py) and prints its summary as JSON (status
      built, partial or refused; exit 1 when refused). It reads only the checkout and writes only --out; the run
      coordinator's kb_build step (lambda/engineering/runtime/harness/kb_tools.py) runs it as `code` through the
      sandbox runner, with no network.

The tree-sitter binding and the grammars are in /opt/voc/kb/site (install-kb.sh, wheels pinned with their hashes);
the codekb package is beside the harness, in /opt/voc/engineering. Nothing else imports the binding.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
for path in (HERE / 'kb' / 'site', HERE):   # /opt/voc/kb/site, then /opt/voc (the engineering package)
    if path.is_dir() and str(path) not in sys.path:
        sys.path.append(str(path))   # after the standard library: nothing under /opt/voc shadows a module of it


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog='kb.py')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('check')
    index = commands.add_parser('index')
    for name in ('repo', 'out', 'connection', 'branch', 'commit'):
        index.add_argument(f'--{name}', required=True)
    index.add_argument('--built-at', type=int, default=None)
    index.add_argument('--workers', type=int, default=None)
    index.add_argument('--seconds', type=int, default=None)
    args = parser.parse_args(argv)
    if args.command == 'index' and args.workers is not None and args.workers < 2:
        # One worker parses in this process, with no crash or hang guard: never for a real checkout.
        parser.error('--workers: at least 2')
    if args.command == 'index' and args.seconds is not None and args.seconds < 1:
        parser.error('--seconds: at least 1')
    # Imported only now: sys.path above appends the pinned binding and the engineering package, after the standard
    # library and site-packages (so nothing under /opt/voc shadows a module of either).
    if args.command == 'check':
        from engineering.codekb.check import run
        ok, report = run()
        print(json.dumps(report, indent=1, sort_keys=True))
        return 0 if ok else 1
    from engineering.codekb.index.build import Source, build
    source = Source(connection=args.connection, branch=args.branch, commit=args.commit,
                    built_at=args.built_at if args.built_at is not None else int(time.time()))
    from engineering.codekb.limits import BUILD_SECONDS
    seconds = BUILD_SECONDS if args.seconds is None else min(args.seconds, BUILD_SECONDS)
    summary = build(Path(args.repo), Path(args.out), source, workers=args.workers, seconds=seconds)
    print(json.dumps(summary, sort_keys=True))
    return 1 if summary['status'] == 'refused' else 0   # built and partial wrote a KB; refused wrote nothing


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
