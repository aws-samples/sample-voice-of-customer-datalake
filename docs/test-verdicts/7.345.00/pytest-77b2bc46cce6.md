---
item: 7.345.00
test: voc-datalake/lambda/jobs/retention/test/test_form_tests.py::TestErasure::test_a_whole_source_erasure_reaches_the_migrations_copy_too
digest: c20d3d02e7724c2866e65d82d97b4b2cdfaf45b335f12ed7f00916e4ab8cd325
verdict: ACCEPT
evaluator: voc-eval/233
author: voc-mp-d/author
sha: 4346cfeed
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_form_tests.py::TestErasure::test_a_whole_source_erasure_reaches_the_migrations_copy_too
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

In `form_tests.py` line 207, one condition changed: `return {'ws': [copy], 'listing': None, 'listing_done': True, 'at': {}, DEPLOYMENT_DONE: Tr` becomes `return {'ws': [copy], 'listing': None, 'listing_done': False, 'at': {}, DEPLOYMENT_DONE: T`.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/form_tests.py b/voc-datalake/lambda/jobs/retention/form_tests.py
--- a/voc-datalake/lambda/jobs/retention/form_tests.py
+++ b/voc-datalake/lambda/jobs/retention/form_tests.py
@@ -204,7 +204,7 @@
         copy = migrating_default(self._workspaces)
         if copy is None:
             return None
-        return {'ws': [copy], 'listing': None, 'listing_done': True, 'at': {}, DEPLOYMENT_DONE: True}
+        return {'ws': [copy], 'listing': None, 'listing_done': False, 'at': {}, DEPLOYMENT_DONE: True}
 
     def _page(self, scope: WorkspaceScope | None, start: object) -> dict[str, Any] | None:
         """Tombstone, then delete, the matches of one page of ``scope``'s test responses; the next page's key."""
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_form_tests.py F             [100%]
voc-datalake/lambda/jobs/retention/test/test_form_tests.py:214: in test_a_whole_source_erasure_reaches_the_migrations_copy_too
E   AssertionError: assert ('failed', 4) == ('completed', 4)
E     
E     At index 0 diff: 'failed' != 'completed'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_form_tests.py::TestErasure::test_a_whole_source_erasure_reaches_the_migrations_copy_too
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `form_tests.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_form_tests.py .             [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_form_tests.py .             [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_form_tests.py .             [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A whole source erasure reaches the migrations copy too.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `form_tests.py` line 207, one condition changed: `return {'ws': [copy], 'listing': None, 'listing_done': True, 'at': {}, DEPLOYMENT_DONE: Tr` becomes `return {'ws': [copy], 'listing': None, 'listing_done': False, 'at': {}, DEPLOYMENT_DONE: T`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.345.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
