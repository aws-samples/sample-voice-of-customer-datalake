---
item: 7.552.00
test: voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py::test_a_scan_stopped_by_its_page_cap_says_its_count_is_partial_and_each_page_starts_where_the_last_ended
digest: 9c6b3ed01f932e492b347b9b7725bc2f09cb90b08daa5bfae4d1afae45fb9ed1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

voc-projects can expire rows on ttl, behind the core stack's -c enableProjectsTtl=true (option (a), decided on 2026-12-10); the deploy with the flag needs the owner's go

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py::test_a_scan_stopped_by_its_page_cap_says_its_count_is_partial_and_each_page_starts_where_the_last_ended
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

Each page of the scan starts again at the table's top instead of where the last page ended.

```diff
diff --git a/voc-datalake/scripts/projects/scan_projects_ttl.py b/voc-datalake/scripts/projects/scan_projects_ttl.py
--- a/voc-datalake/scripts/projects/scan_projects_ttl.py
+++ b/voc-datalake/scripts/projects/scan_projects_ttl.py
@@ -103,7 +103,7 @@
         after = page.get('LastEvaluatedKey')
         if not after:
             return rows, False
-        request['ExclusiveStartKey'] = after
+        request.pop('ExclusiveStartKey', None)  # voc-eval break
     return rows, True
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py F       [100%]
voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py:96: in test_a_scan_stopped_by_its_page_cap_says_its_count_is_partial_and_each_page_starts_where_the_last_ended
E   AssertionError: assert [None, None, None] == [None, {'n': 1}, {'n': 2}]
E     
E     At index 1 diff: None != {'n': 1}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py::test_a_scan_stopped_by_its_page_cap_says_its_count_is_partial_and_each_page_starts_where_the_last_ended
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `scan_projects_ttl.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py .       [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py .       [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py .       [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

## Reasons

- **Tests the item.** A scan stopped by its page cap says its count is partial and each page starts where the last ended.
- **Real path.** The real scan (scripts/projects/scan_projects_ttl.py) and M3-4's route and M4's undo (scripts/workspaces/migration_routes.py, migration_unroute.py) against moto's tables, or the scan's command line as an operator runs it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (each page of the scan starts again at the table's top instead of where the last page ended), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.552.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
