---
item: 7.345.00
test: voc-datalake/lambda/jobs/retention/test/test_form_tests.py::TestErasure::test_the_reach_is_m2s_a_default_no_longer_migrating_is_not_reached_by_name
digest: 85189c58ebe65e374da54e877ec8bd4c911829c986324b9b72916018b299ea06
verdict: ACCEPT
evaluator: voc-eval/244
author: voc-mp-d/author
sha: de1b9b9d9
tree: ac79cf733585e7e2699cc942537962c962e6faa9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2f of the migration into default (docs/multi-workspace.md, the row families' "Feedback forms" and "Prototype pins"): the forms copy, by an operator script, under the migration lock per page…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_form_tests.py::TestErasure::test_the_reach_is_m2s_a_default_no_longer_migrating_is_not_reached_by_name
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

The default slug's workspace is taken as the migration's copy whatever its status.

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -210,7 +210,7 @@
     if not isinstance(ws, str) or not is_workspace_id(ws):
         return None
     meta = consistent_item(table, {'pk': ws_key(ws), 'sk': 'META'}, tuple(STATUS_READ_ATTRIBUTES))
-    return ws if (meta or {}).get('status') == MIGRATING else None
+    return ws if meta is not None else None
 
 
 def _write_creation(table: Any, ws: str, items: list[dict[str, Any]]) -> None:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_form_tests.py F             [100%]
voc-datalake/lambda/jobs/retention/test/test_form_tests.py:226: in test_the_reach_is_m2s_a_default_no_longer_migrating_is_not_reached_by_name
E   assert 2 == 1
FAILED voc-datalake/lambda/jobs/retention/test/test_form_tests.py::TestErasure::test_the_reach_is_m2s_a_default_no_longer_migrating_is_not_reached_by_name
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `platform_workspaces.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_form_tests.py .             [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_form_tests.py .             [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_form_tests.py .             [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The reach is m2s a default no longer migrating is not reached by name.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (the default slug's workspace is taken as the migration's copy whatever its status), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.345.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.345.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
