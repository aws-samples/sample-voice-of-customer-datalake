---
item: 7.521.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_hold_lost_after_the_first_object_a_rerun_finds_already_stops_the_page_there
digest: 04b5498b80ea64ba60c1496c34f4e83e3c9e1270ed9f32ed08fb9a2d62e7a7a3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2/M3: a copy step's row page renews its hold before its first write and before its checkpoint, every page (a correctness fix found in review).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_hold_lost_after_the_first_object_a_rerun_finds_already_stops_the_page_there
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

The page's renewal before its first item write is replaced by only stamping the pace's clock, so the hold is not checked before the page's items (a plain page writes under another holder; a rerun compares objects first).

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2692,7 +2692,7 @@
     guard(by_family)
     # The page's reads (and any object copied now) may have run long: the hold is still this run's before any item
     # is written, whatever the page holds.
-    renew()
+    renewed[:] = [now()]  # voc-eval break
     writes = _paced_writes(store, now, renewed, renew)
     days = [str(row['date'])[:10] for row in by_family.get('feedback', [])]
     if days:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:583: in test_a_hold_lost_after_the_first_object_a_rerun_finds_already_stops_the_page_there
E   AssertionError: assert 2 == 1
E    +  where 2 = len([Move(source='avatars/per_1/0123456789abcdef01234567.jpeg', target='ws/ws_01M9DASG81K6P77567GR33A19J/avatars/per_1/012...raw/doc_1.md', target='ws/ws_01M9DASG81K6P77567GR33A19J/projects/proj_1/product_docs/raw/doc_1.md', family='projects')])
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_hold_lost_after_the_first_object_a_rerun_finds_already_stops_the_page_there
========================= 1 failed, 1 warning in 1.09s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A hold lost after the first object a rerun finds already stops the page there.
- **Real path.** The real copy steps' row page (scripts/workspaces/migrate_copy.py) against moto's tables, the lock taken over for real; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the page's renewal before its first item write is replaced by only stamping the pace's clock, so the hold is not checked before the page's items (a plain page writes under another holder; a rerun compares objects first)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.521.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
