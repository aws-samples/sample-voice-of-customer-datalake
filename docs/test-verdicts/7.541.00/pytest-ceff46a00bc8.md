---
item: 7.541.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py::test_the_rule_reads_the_project_and_the_links_source_as_the_deployment_holds_them
digest: ffb0b7635c754733b9e162d1579495e38f1f3a192162a697d7744db9a6241825
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: 90e5b3a68
tree: 054bc08940babfcf88ac8e2c3c2bfb9d2764de35
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, slice M3-3b part 3b-5: M3's delta for the review links (docshares)

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py::test_the_rule_reads_the_project_and_the_links_source_as_the_deployment_holds_them
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

any row of a link's partition is judged as the link's META, so a row the step never copies goes with its project's delete

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3658,7 +3658,7 @@
         link = {'pk': f'{SHARE_PK_PREFIX}{sk}', 'sk': SHARE_SK}
         if state == PROJECT_DELETED_STATUS and not store.source_exists(PROJECTS_TABLE, link):
             return DELETED
-    elif pk.startswith(SHARE_PK_PREFIX) and sk == SHARE_SK:
+    elif pk.startswith(SHARE_PK_PREFIX):  # voc-eval break
         state = _project_state(store, copy)
         if state == PROJECT_DELETED_STATUS:
             return DELETED
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py:216: in test_the_rule_reads_the_project_and_the_links_source_as_the_deployment_holds_them
E   AssertionError: assert 'deleted' == '#not_a_route'
E     
E     - #not_a_route
E     + deleted
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py::test_the_rule_reads_the_project_and_the_links_source_as_the_deployment_holds_them
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py .   [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py .   [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py .   [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The rule reads the project and the links source as the deployment holds them.
- **Real path.** The real M3 delta (scripts/workspaces/migrate_copy.py) against moto's tables, the deployment's project read as the deployment holds it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (any row of a link's partition is judged as the link's META, so a row the step never copies goes with its project's delete), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.541.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 42 (at 90e5b3a68) as 7.541.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
