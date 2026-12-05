---
item: 7.306.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_single_earlier_zero_is_read_again_before_quiet_is_judged
digest: 4409a86e4b35264f0744657f7dc1a6a07f9f6f379bed09a27d722864e9b738be
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: f55325f6b
tree: dae0178fbcc7b4c3f49eac9b22cf5d94697199da
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M1b-2 of the migration into default: the dry run's families placed by every form the code writes (a sweep holds the forms to the writers), the deployment's quiet judged by every kind of work read from its own table and re-read before quiet is judged (each reading bounded by its cap, never quiet on an old zero), the schedules and state machines named as the stacks name them, the raw and import buckets' prefixes counted by their kinds, and the report a new file its operator alone can read.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_single_earlier_zero_is_read_again_before_quiet_is_judged
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

In `migrate_default.py` line 490, one condition changed: `if len(busy) < len(quiet.WORK) and quiet.is_quiet(depths, seen):` becomes `if not len(busy) < len(quiet.WORK) and quiet.is_quiet(depths, seen):`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -487,7 +487,7 @@
         busy = [kind for kind in quiet.WORK if seen.get(kind) != 0]
         seen.update(readers.work(max_pages, busy) if busy else {})
         depths = readers.queue_depths()
-        if len(busy) < len(quiet.WORK) and quiet.is_quiet(depths, seen):
+        if not len(busy) < len(quiet.WORK) and quiet.is_quiet(depths, seen):
             seen.update(readers.work(max_pages, quiet.WORK))  # the earlier zeros, read again before quiet is judged
             depths = readers.queue_depths()  # and the queues after them: work that ended meanwhile left its message
         return depths, dict(seen)
```

## Red

```
_______ test_a_single_earlier_zero_is_read_again_before_quiet_is_judged ________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py:252: in test_a_single_earlier_zero_is_read_again_before_quiet_is_judged
    assert _check(report, 'quiescence_work')['detail'].startswith(f'running: {kinds[0]}: 1')
E   AssertionError: assert False
E    +  where False = <built-in method startswith of str object at 0xfd99884fe880>('running: jobs: 1')
E    +    where <built-in method startswith of str object at 0xfd99884fe880> = 'nothing of the deployment runs (jobs 0, agent_runs 0, plans 0, product_extracts 0, product_docs 0, memory_imports 0, erasures 0, reprocess 0, runs 0, executions 0) (the last of 2 samples)'.startswith
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_single_earlier_zero_is_read_again_before_quiet_is_judged
============================== 1 failed in 0.45s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_single_earlier_zero_is_read_again_before_quiet_is_judged
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 0.41s ===============================
```

## Reasons

- **Tests the item.** A single earlier zero is read again before quiet is judged.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_default.py` line 490, one condition changed: `if len(busy) < len(quiet.WORK) and quiet.is_quiet(depths, seen):` becomes `if not len(busy) < len(quiet.WORK) and quiet.is_quiet(depths, seen):`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.306.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree dae0178f at f55325f6b (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
