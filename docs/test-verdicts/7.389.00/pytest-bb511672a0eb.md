---
item: 7.389.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_another_steps_report_names_no_objects_copied
digest: a51556137e10c9cc873fbc74c4752fa09057535285dd85e45ccd39513625382b
verdict: ACCEPT
evaluator: voc-eval/243
author: voc-mp-d/author
sha: 98abe1c11
tree: 4e627c849a6d1de034618ed492ec5762aad55473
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
@@ -1314,7 +1314,7 @@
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
E   AssertionError: assert 'objects_copied' not in {'status': 'ready', 'step': 'runs', 'applied': True, 'checked_at': '2026-12-06T12:00:00.747716+00:00', ...}
E    +  where {'status': 'ready', 'step': 'runs', 'applied': True, 'checked_at': '2026-12-06T12:00:00.747716+00:00', ...} = run_copy_step(<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>, 'runs', Store(default_holder=<function store_for.<locals>.<lambda> at 0xff11072877f0>, meta=<function store_for.<locals>.<lamb...store_for.<locals>.<
E    +    where Store(default_holder=<function store_for.<locals>.<lambda> at 0xff11072877f0>, meta=<function store_for.<locals>.<lamb...store_for.<locals>.<lambda> at 0xff110729cbf0>, copy_object=<function _deployment.<locals>.<lambda> at 0xff110bdd4250>) = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xff11072877f0>, meta=<function store_fo...bles={'voc-feedback'
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_another_steps_report_names_no_objects_copied
========================= 1 failed, 1 warning in 0.85s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py .          [100%]
========================= 1 passed, 1 warning in 0.78s =========================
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
