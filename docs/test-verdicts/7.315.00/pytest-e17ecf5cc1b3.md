---
item: 7.315.00
test: voc-datalake/lambda/jobs/retention/test/test_export_erasure.py::test_an_erasure_takes_the_export_lock_of_a_migrating_workspace_never_of_one_being_deleted[migrating-True]
digest: ba998edbbda0a20a67e468928e2348f8886e2885ea61d3a9677440546903586c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Precondition 8 of the migration into default: the erasure reaches a migrating workspace as an active one (its exports step and the export lock it takes), never one being deleted, and the dry run judges the precondition from the checkout's own erasure, reading nothing from AWS; an erasure with no decision is a setup error, never a pass.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_export_erasure.py::test_an_erasure_takes_the_export_lock_of_a_migrating_workspace_never_of_one_being_deleted[migrating-True]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 7b9add4b5, the carry's HEAD.

## Break

In `ws_repo.py` line 1020, one condition changed: `return None if found is None else found.get('status')` becomes `return None if found is not None else found.get('status')`.

```diff
diff --git a/voc-datalake/lambda/shared/ws_repo.py b/voc-datalake/lambda/shared/ws_repo.py
--- a/voc-datalake/lambda/shared/ws_repo.py
+++ b/voc-datalake/lambda/shared/ws_repo.py
@@ -1017,7 +1017,7 @@
     ``STATUS_READ_ATTRIBUTES``, no cache); None when it has no ``META`` or no status. A failed read raises."""
     found = consistent_item(table, {'pk': control_partition(scope, 'meta'), 'sk': LOOKUP_SORT_KEY},
                             STATUS_READ_ATTRIBUTES)
-    return None if found is None else found.get('status')
+    return None if found is not None else found.get('status')
 
 
 class WorkspaceStatusCheck:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_an_erasure_takes_the_export_lock_of_a_migrating_workspace_never_of_one_being_deleted[migrating-True] _
voc-datalake/lambda/jobs/retention/test/test_export_erasure.py:91: in test_an_erasure_takes_the_export_lock_of_a_migrating_workspace_never_of_one_being_deleted
    assert (lock is not None) is locked
E   assert (None is not None) is True
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_export_erasure.py::test_an_erasure_takes_the_export_lock_of_a_migrating_workspace_never_of_one_being_deleted[migrating-True]
============================== 1 failed in 0.52s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_export_erasure.py .         [100%]

============================== 1 passed in 0.51s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_export_erasure.py .         [100%]

============================== 1 passed in 0.54s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_export_erasure.py .         [100%]

============================== 1 passed in 0.52s ===============================
```

## Reasons

- **Tests the item.** An erasure takes the export lock of a migrating workspace never of one being deleted.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`, `migration_families.py`), the migration lock (`shared/migration_lock.py`) and the retention erasure (`jobs/retention`: its handler, runs and migration hold) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `ws_repo.py` line 1020, one condition changed: `return None if found is None else found.get('status')` becomes `return None if found is not None else found.get('status')`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/229 on voc-lead's carry of voc-mp-d's M1b-4 and preconditions 8 and 7 as 7.315.00 (at 7b9add4b5, tree e67ee250), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
