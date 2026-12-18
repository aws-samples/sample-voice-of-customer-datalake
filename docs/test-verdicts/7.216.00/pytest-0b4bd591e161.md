---
item: 7.216.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py::test_a_mappers_notes_recorded_under_another_packages_key_are_not_read_and_are_logged_by_its_task
digest: 1dd4a869f6d6f4c05015b97f01a3da3b52831923bcada2140913270718c9c459
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-b/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A mapper's notes go under its task's package: the board's claim names the map's shard, which the brief takes as a plain repository path only (as do the tool server's environment and a continuation's saved brief), and write_notes writes under it whatever package the model types, saying so when it overrides. In the session path a shard's notes labelled the root `.` are its package's own, while a note citing only code outside the package is still dropped. The run's end logs a mapper task whose notes are not under its package's key, every fanned-out package left with no notes of its own, and a package whose notes were all dropped, with why.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py::test_a_mappers_notes_recorded_under_another_packages_key_are_not_read_and_are_logged_by_its_task
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 67141373a, the carry's base.

## Break

The run's end counts no refused notes key (`refused += 0`), so it never logs a mapper's misplaced notes.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/understand_end.py b/voc-datalake/lambda/engineering/runtime/understand_end.py
--- a/voc-datalake/lambda/engineering/runtime/understand_end.py
+++ b/voc-datalake/lambda/engineering/runtime/understand_end.py
@@ -142,7 +142,7 @@
                 mapped.agents.add(agent)
                 mapped.tasks.add(task.task_id)
             elif key.endswith('.jsonl'):
-                refused += 1
+                refused += 0
         if refused:
             logger.warning('engineering pack: a mapper\'s notes are not under its package\'s own key; not read',
                            extra={'run_id': run_id, 'task_id': task.task_id, 'package': task.shard,
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py:182: in test_a_mappers_notes_recorded_under_another_packages_key_are_not_read_and_are_logged_by_its_task
E   AssertionError: assert [] == [('t-3', 'tests', 1)]
E     
E     Right contains one more item: ('t-3', 'tests', 1)
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py::test_a_mappers_notes_recorded_under_another_packages_key_are_not_read_and_are_logged_by_its_task
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `understand_end.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py . [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py . [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py . [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

## Reasons

- **Tests the item.** A done mapper task whose notes sit under another package's key is not drafted, and the run's end logs the task, its package and the count refused, and names the package left with no notes.
- **Real path.** The real run's end (`understand_end._draft`) over the suite's moto table and workspace bucket.
- **Not a tautology.** The expected packages, keys, claims and log fields are the test's own literals, not values the code computed.
- **Fails on the break.** With the break (the run's end counts no refused notes key (`refused += 0`), so it never logs a mapper's misplaced notes.), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a), the first record of this test: the Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.216.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
