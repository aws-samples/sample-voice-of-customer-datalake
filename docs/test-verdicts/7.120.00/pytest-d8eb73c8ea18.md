---
item: 7.120.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py::test_an_understand_runs_retrospective_drafts_each_mapped_packages_pack
digest: 0a5b10cfb3e81cabadf23858f135f74cf159821f39a538dfb97b93a4e177cfa8
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: ecce2e15e
tree: d5841736b8d048360b4652fba142aa8c706c1cc9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Understand flow promised draft knowledge pack versions for an administrator to approve, and its run's end never
made one. From this release, an ended Understand run's retrospective drafts one version per mapped package (from its
done mappers' own recorded notes, built from the run's commit, authored by the package's mapper), once per run.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py::test_an_understand_runs_retrospective_drafts_each_mapped_packages_pack
```

Run on a scratch tree at the staged change (HEAD ecce2e15e plus the staged files the test runs, checked byte-equal
to the staged copies), with `-c`, `--rootdir` and the node id pointing into that tree (`<scratch>`); the session's
interpreter is CPython 3.15.2.

## Break

The fix's call taken out of the run's retrospective (the state before this release: nothing drafts the packs), in
the scratch tree:

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/handler.py b/voc-datalake/lambda/engineering/runtime/handler.py
--- a/voc-datalake/lambda/engineering/runtime/handler.py
+++ b/voc-datalake/lambda/engineering/runtime/handler.py
@@ -1570,7 +1570,6 @@ def _retrospect(run_id: str, *, at_a_person: bool = False) -> dict[str, Any]:
     copy_triage_at_end(run_id)   # (7.50.00: a triage run's issue gets its trusted triage row; never raises)
     draft_tenets_at_end(run_id)   # (7.52.00: a Tenets run's record drafted as the next tenets version; never raises)
     # (7.114.00: an Understand run's mapped packages drafted as packs, within the invocation's time; never raises)
-    draft_pack_at_end(run_id, remaining_ms=_remaining_ms)
     _manifest_at_end(run_id)
     _reactions_at_end(run_id)   # (the schedule only: no host read here)
     summary = _learning().retrospective(WORKSPACE, run_id, at_a_person=at_a_person)
```

On an earlier staged tree of this change (27f0878c), the same break was red at the same line, and a second break
also failed at the same assertion (`_publish` in `runtime/understand_end.py` passing `built_from='0' * 40` instead
of the run's commit: `At index 0 diff: (1, 'draft', 'mapper-1', 'agent', 'refresh', '0000…', 0) != (…, 'd4d4…',
0)`), and it was red the same way on 9286f7bf. The runs below are on the final tree, d5841736.

## Red

```
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
collected 1 item

<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py F [100%]

=================================== FAILURES ===================================
____ test_an_understand_runs_retrospective_drafts_each_mapped_packages_pack ____
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py:150: in test_an_understand_runs_retrospective_drafts_each_mapped_packages_pack
E   AssertionError: assert [] == [(1, 'draft',...d4d4d4', ...)]
E     
E     Right contains one more item: (1, 'draft', 'mapper-1', 'agent', 'refresh', 'd4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4', ...)
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py::test_an_understand_runs_retrospective_drafts_each_mapped_packages_pack
============================== 1 failed in 0.55s ===============================
```

## Green

Restored (every file the test runs byte-equal to the staged copy again), then three runs:

```
=========================== short test summary info ============================
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py::test_an_understand_runs_retrospective_drafts_each_mapped_packages_pack
============================== 1 passed in 0.64s ===============================
```

```
=========================== short test summary info ============================
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py::test_an_understand_runs_retrospective_drafts_each_mapped_packages_pack
============================== 1 passed in 0.58s ===============================
```

```
=========================== short test summary info ============================
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py::test_an_understand_runs_retrospective_drafts_each_mapped_packages_pack
============================== 1 passed in 0.56s ===============================
```

## Reasons

- **tests_item**: the assertions read what an administrator would get: each package's versions from the knowledge
  store (`PackStore.versions`), exactly one draft per package, its number, status `draft`, its author (that package's
  mapper agent), `agent` as the author's kind, reason `refresh`, built from the run's commit and based on version 0;
  then the stored pack's `convention` document holds the mapper's claim, in the parsed pack and in the rendered
  Markdown. That is the release's promise: the run's end drafts one version per mapped package from its notes.
- **real_path**: the test calls the runtime's own `handler._retrospect`, which calls `draft_pack_at_end`, the real
  module, store, reduce and render code, over moto's DynamoDB table and S3 bucket (`pack_tables`). Faked only: the
  store lookup returns the moto clients (the deployment's environment), and the retrospective's other steps (the
  manifest, the reactions schedule, the learning loop) answer as a run with nothing to do. Those are edges of this
  step, not the code under test.
- **fails_on_break**: taking the call out of `_retrospect` (the state before this release) turns it red at its first
  assertion, `assert [] == [(1, 'draft', 'mapper-1', …)]`, not at a collection error. A wrong `built_from` inside
  `understand_end.py` also fails, so the test checks the drafted version's content, not only that something ran.
- **not_tautology**: the expected tuples are literals from the test's own fixture (the mapper's name, the fixed
  `'d4' * 20` sha, the claim text), never values read back from the code under test.
- **stable_3x**: three green runs, 1 passed each, with no sleep or wall-clock wait (the store's clock is not read by
  any assertion).
- **runs_in_gate**: a plain module-level `test_` function in a `test/` folder under the pytest testpaths, with no skip
  or xfail mark, and the brief resolves it.
