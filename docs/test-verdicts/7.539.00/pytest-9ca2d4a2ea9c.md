---
item: 7.539.00
test: voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_without_the_mark_nothing_is_walked
digest: 09d3f800240f0e5b346f2aa8871b37e566623408d893afa369512615a38652b0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e95dcaafd
tree: 4034907de5b3e6d5f5af6726b802980e64e93a5b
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

under the freeze with no mark the saved-link walk takes default from the slug guard, so it walks and erases rows it must leave

```diff
diff --git a/voc-datalake/lambda/jobs/retention/saved_links.py b/voc-datalake/lambda/jobs/retention/saved_links.py
--- a/voc-datalake/lambda/jobs/retention/saved_links.py
+++ b/voc-datalake/lambda/jobs/retention/saved_links.py
@@ -40,6 +40,7 @@
 from shared.ingest_tables import table_view
 from shared.migration_freeze import deployment_frozen
 from shared.migration_mark import marked_workspace
+from shared.platform_workspaces import guard_default
 from shared.project_keys import review_link_registry_pk
 from shared.project_walk import ID_PAGE, checked_key, query_page
 from shared.retention import PROJECT_COUNTER
@@ -85,7 +86,7 @@
         if not self._wanted:
             return None
         if not cursor:
-            default = marked_workspace(self._workspaces) if deployment_frozen(self._workspaces) else None
+            default = (marked_workspace(self._workspaces) or guard_default(self._workspaces)) if deployment_frozen(self._workspaces) else None  # voc-eval break
             if default is None:
                 return None   # no freeze, or no mark: no saved row exists
             here: dict[str, Any] = {'ws': default}
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_saved_links.py F            [100%]
voc-datalake/lambda/jobs/retention/test/test_saved_links.py:120: in test_without_the_mark_nothing_is_walked
E   AssertionError: assert 'jane@example.com' in ['sam@example.com']
FAILED voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_without_the_mark_nothing_is_walked
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `saved_links.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_saved_links.py .            [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_saved_links.py .            [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_saved_links.py .            [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Without the mark nothing is walked.
- **Real path.** The real retention job (lambda/jobs/retention/saved_links.py and handler.py) against moto's tables, as the erasure by email runs it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (under the freeze with no mark the saved-link walk takes default from the slug guard, so it walks and erases rows it must leave), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.539.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
