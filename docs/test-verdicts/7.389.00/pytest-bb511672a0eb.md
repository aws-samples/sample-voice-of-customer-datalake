---
item: 7.389.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_another_steps_report_names_no_objects_copied
digest: 88d4bd37f99e905bc6c4bcc9b6fe4a1feb028480556bc6d3289e1b39e5b5ce11
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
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
@@ -1990,7 +1990,7 @@
     inline: list[str] = []  # the feedback step's objects copied now (``_object_ready``): this run's, stops included
 
     def shown_inline() -> dict[str, int]:
-        return {'objects_copied': len(inline)} if step == FEEDBACK_STEP else {}
+        return {'objects_copied': len(inline)}
 
     for _page in range(max_pages):
         # What a stop reports: the counts the last checkpoint holds (the stopped page is redone whole on the next run),
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py:343: in test_another_steps_report_names_no_objects_copied
E   AssertionError: assert 'objects_copied' not in {'status': 'ready', 'step': 'runs', 'applied': True, 'checked_at': '2026-12-08T12:00:02.815966+00:00', ...}
E    +  where {'status': 'ready', 'step': 'runs', 'applied': True, 'checked_at': '2026-12-08T12:00:02.815966+00:00', ...} = run_copy_step(<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>, 'runs', Store(default_holder=<function store_for.<locals>.<lambda> at 0xf4177e26c0f0>, meta=<function store_for.<locals>.<lamb...e_for.<locals>.<lamb
E    +    where Store(default_holder=<function store_for.<locals>.<lambda> at 0xf4177e26c0f0>, meta=<function store_for.<locals>.<lamb...e_for.<locals>.<lambda> at 0xf4177e26ddd0>, recopy_row_object=<function store_for.<locals>.<lambda> at 0xf4177e26de80>) = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf4177e26c0f0>, meta=<function store_fo...bles={'voc-feedback'
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_another_steps_report_names_no_objects_copied
========================= 1 failed, 1 warning in 2.96s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 3.17s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 1.90s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 2.27s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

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
