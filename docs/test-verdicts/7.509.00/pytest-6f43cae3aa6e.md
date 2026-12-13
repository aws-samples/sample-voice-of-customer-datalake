---
item: 7.509.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestBothErasOfTombstones::test_an_id_erased_before_the_cut_over_leaves_the_copied_run_and_claim
digest: 87083a88fcdd802a169e5563ad043ade1c10b87fa1fb27edb8f818d45222b6bf
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering agents per workspace, 3g3-c Option A, part 4: the engineering scope's workspace (default's) is deleted, exported and erased with its engineering data.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestBothErasOfTombstones::test_an_id_erased_before_the_cut_over_leaves_the_copied_run_and_claim
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 36's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ec9a1890a.

## Break

_erased drops the deployment's {id} lookup: an id erased before the cut-over stays in the copied run and claim.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_lineage.py b/voc-datalake/lambda/jobs/retention/engineering_lineage.py
--- a/voc-datalake/lambda/jobs/retention/engineering_lineage.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_lineage.py
@@ -476,7 +476,7 @@
         if not sources:
             return set()
         own = scope_workspace()
-        found = [*self._tombstones(sources, ids, None), *(self._tombstones(sources, ids, own) if own else [])]
+        found = [*(self._tombstones(sources, ids, own) if own else [])]  # voc-eval break
         writers = {str(row['run_id']) for _id, row in found
                    if row.get('mode') == MODE_ERASE and isinstance(row.get('run_id'), str)}
         unsettled = self._unsettled(writers)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py:218: in test_an_id_erased_before_the_cut_over_leaves_the_copied_run_and_claim
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py:204: in _assert_walk_leaves_copies
E   AssertionError: assert ['fb_old', 'fb_kept'] == ['fb_kept']
E     
E     At index 0 diff: 'fb_old' != 'fb_kept'
E     Left contains one more item: 'fb_kept'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestBothErasOfTombstones::test_an_id_erased_before_the_cut_over_leaves_the_copied_run_and_claim
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `engineering_lineage.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py . [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py . [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py . [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An id erased before the cut over leaves the copied run and claim.
- **Real path.** The real workspace delete's sweeps, export and the retention worker's engineering phases (lambda/jobs/workspace_delete, workspace_export, retention; lambda/api's delete routes) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (_erased drops the deployment's {id} lookup: an id erased before the cut-over stays in the copied run and claim), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 36 as 7.509.00 (at ec9a1890a, tree cb4199ab), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.509.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.509.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.509.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.509.00: train 48 (7.558.00, 7.561.00 or voc-lead's landing fix) edited this test's file or a module it imports, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now: a scratch tree equal to 6e6183324 with voc-lead's landing fixes copied in (the `tree` above is voc-mp-work's staged tree; the unstaged voice-overflow fix touches CDK files only). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 54ab55a5 at 8df117e84 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 8df117e84 as 7.509.00, taken for voc-eval/248 (voc-lead's 02:01 and the 02:05 split, which gave voc-eval2 train 57's moved entries outside lambda/shared/test/): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5), for its own evaluator, voc-eval2: train 58 (7.582.00 to 7.591.00) moved the lines the earlier Break changed. The Break here is the same bug on the current lines; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
