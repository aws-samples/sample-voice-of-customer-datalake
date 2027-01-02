"""The code knowledge base in a run (KB-3, runtime/harness/kb_tools.py): the coordinator's kb_build step (the indexer
as code with no network, its file checked before it is kept once a commit), and the agents' kb_query and
kb_changed_since on it, fenced as data."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from engineering.codekb.index import build as builder
from engineering.codekb.index.files import Entry
from engineering.codekb.test import repo as kbrepo
from engineering.runtime.harness import kb_tools, role_tools
from engineering.runtime.harness.tools import ToolResult
from engineering.runtime.test.harness_fakes import HARNESS_COMMIT, RUN_ID, FakeRunner, FakeStore, opened, world

FILES = {'calc/ops.py': 'def add(a, b):\n    return a + b\n',
         'tests/test_ops.py': 'from calc.ops import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n'}
KB_KEY = f'ws/default/runs/{RUN_ID}/coordinator-1/commits/{HARNESS_COMMIT}/_kb/attempt-1/kb.sqlite'


@dataclass
class FileStore(FakeStore):
    """The fake store with the two file calls the KB takes (main.S3Store's ``put_file`` and ``fetch_file``)."""

    fetched: list[str] = field(default_factory=list)

    def put_file(self, key: str, path: str) -> None:
        if key in self.objects:
            raise FileExistsError(key)   # (create-only, as the bucket's If-None-Match)
        self.objects[key] = Path(path).read_bytes()

    def fetch_file(self, key: str, path: str, limit: int) -> None:
        data = self.objects[key]
        assert len(data) <= limit
        self.fetched.append(key)
        Path(path).write_bytes(data)


@dataclass
class IndexingRunner(FakeRunner):
    """Runs the image's indexer as the KB's own build would (``kb.py index``, workers=1), the rest as the fake does;
    ``summary`` replaces the indexer's answer when set."""

    entries: list[Entry] = field(default_factory=list)
    summary: dict[str, Any] | None = None

    def run(self, argv: Any, *, timeout_seconds: int, repository_code: bool = True, network: bool = False,
            in_checkout: bool = True, on_wait: Any = None) -> dict[str, Any]:
        if list(argv[:3]) != [kb_tools.PYTHON, '-I', kb_tools.KB_PY]:
            return super().run(argv, timeout_seconds=timeout_seconds, repository_code=repository_code,
                               network=network, in_checkout=in_checkout, on_wait=on_wait)
        self.calls.append({'argv': list(argv), 'timeout_seconds': timeout_seconds, 'repository_code': repository_code,
                           'network': network, 'in_checkout': in_checkout})
        source = builder.Source(connection=argv[argv.index('--connection') + 1], branch='run',
                                commit=argv[argv.index('--commit') + 1], built_at=1_700_000_000)
        built = builder.build(Path(argv[argv.index('--repo') + 1]), Path(argv[argv.index('--out') + 1]), source,
                              workers=1, entries=self.entries, marked={})
        return {'exit_code': 0, 'stdout_tail': f'indexing\n{json.dumps(self.summary or built)}\n', 'stderr_tail': '',
                'duration_seconds': 1, 'timed_out': False}


def _session(tmp_path: Path, role: str, agent: str, store: FileStore, runner: FakeRunner | None = None) -> Any:
    w = world(tmp_path, role=role)
    context = w.session.context
    context.agent_id, context.store = agent, store
    context.runner = runner or IndexingRunner(entries=kbrepo.materialise(Path(w.checkout), FILES))
    return w


def test_the_coordinator_builds_the_kb_as_code_without_network_and_keeps_it_once_a_commit(tmp_path):
    store = FileStore()
    w = _session(tmp_path, 'coordinator', 'coordinator-1', store)
    outcome = kb_tools.build_at_opening(w.session.context)
    assert outcome.startswith('kb_build: the code knowledge base kept (2 files, ')
    built = [call for call in w.session.context.runner.calls if call['argv'][2] == kb_tools.KB_PY]
    assert len(built) == 1
    assert built[0]['repository_code'] is True
    assert built[0]['network'] is False
    assert built[0]['argv'][built[0]['argv'].index('--commit') + 1] == HARNESS_COMMIT
    assert KB_KEY in store.objects
    assert json.loads(store.objects[KB_KEY.replace('kb.sqlite', 'summary.json')])['status'] == 'built'
    assert [line for *_ids, line in w.board.progress_seen][-1] == outcome
    assert not list(tmp_path.glob('.voc-kb-*'))   # the scratch folder code wrote in is gone
    # a continuation (or a restart) finds the run's KB of the commit and builds none
    assert kb_tools.build_at_opening(w.session.context) == ''
    assert len([call for call in w.session.context.runner.calls if call['argv'][2] == kb_tools.KB_PY]) == 1


def test_no_other_role_builds_and_a_session_without_file_puts_builds_nothing(tmp_path):
    w = _session(tmp_path / 'hunter', 'hunter', 'hunter-1', FileStore())
    assert kb_tools.build_at_opening(w.session.context) == ''
    plain = _session(tmp_path / 'plain', 'coordinator', 'coordinator-1', FileStore())
    plain.session.context.store = FakeStore()
    assert kb_tools.build_at_opening(plain.session.context) == ''
    assert not plain.session.context.runner.calls


def test_a_refused_build_or_a_file_the_summary_does_not_describe_is_never_kept(tmp_path):
    for name, summary, why in (('refused', {'status': 'refused', 'reason': 'more than 200000 files'},
                                 'more than 200000 files'),
                               ('mismatch', {'status': 'built', 'sha256': '0' * 64, 'counts': {}},
                                'KbError: the KB file is not the one the indexer described')):
        store = FileStore()
        runner = IndexingRunner(summary=summary)
        w = _session(tmp_path / name, 'coordinator', 'coordinator-1', store, runner)
        runner.entries = kbrepo.materialise(Path(w.checkout), FILES)
        outcome = kb_tools.build_at_opening(w.session.context)
        assert outcome == f'kb_build: no code knowledge base ({why})', outcome
        assert not any('/_kb/' in key for key in store.objects)


def test_the_kb_tools_are_for_the_roles_that_read_code_only():
    assert role_tools.ROLE_TOOLS['kb_query'] == role_tools.ROLE_TOOLS['kb_changed_since'] == kb_tools.KB_ROLES
    assert not kb_tools.KB_ROLES & {'committer', 'pr-author', 'gate-runner', 'final-go'}


def _built(tmp_path: Path) -> FileStore:
    store = FileStore()
    kb_tools.build_at_opening(_session(tmp_path / 'coordinator', 'coordinator', 'coordinator-1', store).session.context)
    return store


def test_kb_query_reads_the_runs_kb_once_and_answers_fenced_as_data(tmp_path):
    store = _built(tmp_path)
    w = _session(tmp_path / 'hunter', 'hunter', 'hunter-1', store)
    tools = kb_tools.handlers(w.session.context, ToolResult)
    found = tools['kb_query']({'kind': 'search', 'query': 'add'})
    assert not found.error
    assert found.text.startswith(opened('kb:search', w.session.context.fence))
    assert '"calc/ops.py"' in found.text
    symbol = tools['kb_query']({'kind': 'symbol', 'name': 'add'})
    assert '"tests/test_ops.py"' in symbol.text   # the test mapped to it
    impact = tools['kb_query']({'kind': 'impact', 'paths': ['calc/ops.py']})
    assert '"changed_packages": ["."]' in impact.text
    assert store.fetched == [KB_KEY]   # fetched once a session
    refused = tools['kb_query']({'kind': 'callers'})
    assert refused.error
    assert refused.text.startswith('kb_query refused: ')


def test_without_a_kb_the_reads_say_so(tmp_path):
    w = _session(tmp_path, 'fixer', 'fixer-1', FileStore())
    tools = kb_tools.handlers(w.session.context, ToolResult)
    for name, arguments in (('kb_query', {'kind': 'overview'}), ('kb_changed_since', {})):
        answer = tools[name](arguments)
        assert answer.error
        assert answer.text == kb_tools.NO_KB


def test_kb_changed_since_applies_the_working_trees_changes_and_names_the_packages_they_reach(tmp_path):
    store = _built(tmp_path)
    runner = IndexingRunner()
    w = _session(tmp_path / 'fixer', 'fixer', 'fixer-1', store, runner)
    ops_blob = kbrepo.blob_sha(FILES['calc/ops.py'].encode())
    runner.patch = (f':100644 100644 {ops_blob} {"d" * 40} M\0calc/ops.py\0'
                    f':000000 100644 {"0" * 40} {"e" * 40} A\0calc/new.py\0'
                    f':100644 000000 {kbrepo.blob_sha(FILES["tests/test_ops.py"].encode())} {"0" * 40} D\0'
                    'tests/test_ops.py\0').encode()
    answer = kb_tools.handlers(w.session.context, ToolResult)['kb_changed_since']({})
    assert not answer.error
    assert answer.text.startswith(opened('kb:changed_since', w.session.context.fence))
    for part in ('"modified": ["calc/ops.py"]', '"added": ["calc/new.py"]', '"deleted": ["tests/test_ops.py"]',
                 '"impact": {'):
        assert part in answer.text, part
    git = [call['argv'] for call in runner.calls if not call['repository_code']]
    assert any('add' in argv and '--all' in argv for argv in git)
    assert any('--raw' in argv and HARNESS_COMMIT in argv for argv in git)
