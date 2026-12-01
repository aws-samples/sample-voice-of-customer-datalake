---
item: 7.216.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_end.py::test_a_mappers_notes_recorded_under_another_packages_key_are_not_read_and_are_logged_by_its_task
digest: 809a296735a635d3e5785f67c31368dab552809a17864575c34845cc9037f795
verdict: ACCEPT
evaluator: voc-eval/121
author: voc-mp-b/author
sha: 67141373a
tree: e02d94eddff464e512deaa74b05228e84aa02d39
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
@@ -122,7 +122,7 @@
                 mapped.keys.append(key)
                 mapped.agents.add(agent)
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
========================= 1 passed, 1 warning in 0.33s =========================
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

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A done mapper task whose notes sit under another package's key is not drafted, and the run's end logs the task, its package and the count refused, and names the package left with no notes.
- **Real path.** The real run's end (`understand_end._draft`) over the suite's moto table and workspace bucket.
- **Not a tautology.** The expected packages, keys, claims and log fields are the test's own literals, not values the code computed.
- **Fails on the break.** With the break (the run's end counts no refused notes key (`refused += 0`), so it never logs a mapper's misplaced notes.), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a), the first record of this test: the Break, Red and Green above are this run's.
