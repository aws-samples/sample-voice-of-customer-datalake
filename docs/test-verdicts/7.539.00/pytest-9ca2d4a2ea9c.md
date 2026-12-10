---
item: 7.539.00
test: voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_without_the_mark_nothing_is_walked
digest: 0f1c417b2f3f5683e3160ff24931d9ba98e9668c4081a7e74111caa751a735da
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 3fe4e1720
tree: ce6e795515e61a649f60569b83625ee5d3213a41
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, before M3's first real run (decided 2026-12-10, 7.533.00's Named, not fixed): while M3's freeze row stands and its mark names default, the deployment's erasure by email reaches default's saved review link rows (step 5's review-links route saves each deployment link it routes, whole, for M4's rollback). So no erasure passes them by, whatever the hold does, and a rollback never writes an erased address back from them.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_without_the_mark_nothing_is_walked
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

under the freeze with no mark the saved-link walk takes default from the slug guard, so it walks and erases rows it must leave (Refitted at train 44, 3fe4e1720: 7.546.00's eraser reads the mark through the strict `mark_names`, so the break's lines name it; the same rule.)

```diff
diff --git a/voc-datalake/lambda/jobs/retention/saved_links.py b/voc-datalake/lambda/jobs/retention/saved_links.py
--- a/voc-datalake/lambda/jobs/retention/saved_links.py
+++ b/voc-datalake/lambda/jobs/retention/saved_links.py
@@ -41,6 +41,7 @@
 from shared.ingest_tables import table_view
 from shared.migration_freeze import deployment_frozen
 from shared.migration_mark import mark_names
+from shared.platform_workspaces import guard_default
 from shared.project_keys import review_link_registry_pk
 from shared.project_walk import ID_PAGE, checked_key, query_page
 from shared.retention import PROJECT_COUNTER
@@ -92,4 +92,4 @@
-            default = mark_names(self._workspaces) if deployment_frozen(self._workspaces) else None
+            default = (mark_names(self._workspaces) or guard_default(self._workspaces)) if deployment_frozen(self._workspaces) else None  # voc-eval break
             if default is None:
                 return None   # no freeze, or no mark: no saved row exists
             here: dict[str, Any] = {'ws': default}
```

## Red

```
___________________ test_without_the_mark_nothing_is_walked ____________________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py:122: in test_without_the_mark_nothing_is_walked
    assert JANE in _link(aws, key)['audience']['emails']
E   AssertionError: assert 'jane@example.com' in ['sam@example.com']
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_without_the_mark_nothing_is_walked
============================== 1 failed in 0.45s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_without_the_mark_nothing_is_walked
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

## Reasons

- **Tests the item.** Without the mark nothing is walked.
- **Real path.** The real retention job (lambda/jobs/retention/saved_links.py and handler.py) against moto's tables, as the erasure by email runs it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (under the freeze with no mark the saved-link walk takes default from the slug guard, so it walks and erases rows it must leave), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.539.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree ce6e7955 at 3fe4e1720 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 44 (at 3fe4e1720) as 7.539.00, taken for voc-eval/248 (voc-lead's 17:35 split: 7.539.00's moved test_saved_links.py entries): a later carry edited this test's file or its chain, which moved its digest.
