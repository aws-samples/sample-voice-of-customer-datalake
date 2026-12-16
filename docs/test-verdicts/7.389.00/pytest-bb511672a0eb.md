---
item: 7.389.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_another_steps_report_names_no_objects_copied
digest: 87a5fb62199971513ec1e9369b28611c5b6b4bcea8b67fd32145ca9315597e8d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2h2 of the migration into default: the feedback items' copy (docs/multi-workspace.md, the row families' "Feedback items and their indexes").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_another_steps_report_names_no_objects_copied
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

Every copy step's report names the objects copied now, not only the feedback step's.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3001,7 +3001,7 @@
     inline: list[str] = []  # the feedback step's objects copied now (``_object_ready``): this run's, stops included
 
     def shown_inline() -> dict[str, int]:
-        return {'objects_copied': len(inline)} if step == FEEDBACK_STEP else {}
+        return {'objects_copied': len(inline)}
 
     for _page in range(max_pages):
         # What a stop reports: the counts the last checkpoint holds (the stopped page is redone whole on the next run),
```

## Red

```
______________ test_another_steps_report_names_no_objects_copied _______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py:343: in test_another_steps_report_names_no_objects_copied
    assert 'objects_copied' not in run_copy_step(script, 'runs', found.store, HOLDER)
E   AssertionError: assert 'objects_copied' not in {'status': 'ready', 'step': 'runs', 'applied': True, 'checked_at': '2026-12-16T12:00:00.876281+00:00', ...}
E    +  where {'status': 'ready', 'step': 'runs', 'applied': True, 'checked_at': '2026-12-16T12:00:00.876281+00:00', ...} = run_copy_step(<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>, 'runs', Store(default_holder=<function store_for.<locals>.<lambda> at 0xeb3943648720>, meta=<function store_for.<locals>.<lamb...tore_for.<locals>.<lambda> at 0xeb394364b950>, object_records=<function store_for.<locals>.<lambda> at 0xeb394364ba00>), 'migration-m2-abc123')
E    +    where Store(default_holder=<function store_for.<locals>.<lambda> at 0xeb3943648720>, meta=<function store_for.<locals>.<lamb...tore_for.<locals>.<lambda> at 0xeb394364b950>, object_records=<function store_for.<locals>.<lambda> at 0xeb394364ba00>) = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xeb3943648720>, meta=<function store_fo...bles={'voc-feedback': dynamodb.Table(name='voc-feedback')}, s3=<botocore.client.S3 object at 0xeb3945979550>, heads=[]).store
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_another_steps_report_names_no_objects_copied
============================== 1 failed in 1.20s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_another_steps_report_names_no_objects_copied
============================== 1 passed in 1.17s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 1.09s ===============================
```

## Reasons

- **Tests the item.** Another steps report names no objects copied.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py feedback`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (every copy step's report names the objects copied now, not only the feedback step's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.389.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.389.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.389.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.389.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.389.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
