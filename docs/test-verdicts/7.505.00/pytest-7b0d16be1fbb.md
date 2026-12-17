---
item: 7.505.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_close.py::test_a_ready_close_lifts_the_freeze_in_its_transaction_and_the_run_reports_writes_open
digest: 89fa0a084981b8c81bc0501cafa84ba226a0ce93b68049e1d9b631305e5291d3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, slice M3-5: the opening's close, step 7's last part (an operator's script; nothing changes for anyone: run reaches it only through an opening, which needs M3-4's routes, M3-3b's…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_close.py::test_a_ready_close_lifts_the_freeze_in_its_transaction_and_the_run_reports_writes_open
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 35's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 033a5de5f.

## Break

Close_held's ready answer says freeze_lifted False.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -870,7 +870,7 @@
                 **_freeze_read_back(store)}
     if refusal is not None:
         return {'status': m1.REFUSED, 'reason': refusal, 'stopped_at': STEP_CLOSE, 'freeze_lifted': False}
-    return {'status': m1.READY, 'outcome': WRITES_OPEN, 'freeze_lifted': True}
+    return {'status': m1.READY, 'outcome': WRITES_OPEN, 'freeze_lifted': False}  # voc-eval break
 
 
 def listing_key_held(store: Store, default: str) -> dict[str, Any]:
```

## Red

```
_ test_a_ready_close_lifts_the_freeze_in_its_transaction_and_the_run_reports_writes_open _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_close.py:68: in test_a_ready_close_lifts_the_freeze_in_its_transaction_and_the_run_reports_writes_open
    assert (report['status'], report.get('freeze_lifted'), report['opening']) == (
E   AssertionError: assert ('ready', Fal...fted': False}) == ('ready', Tru...ifted': True})
E     
E     At index 1 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_close.py::test_a_ready_close_lifts_the_freeze_in_its_transaction_and_the_run_reports_writes_open
============================== 1 failed in 1.71s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_close.py::test_a_ready_close_lifts_the_freeze_in_its_transaction_and_the_run_reports_writes_open
============================== 1 passed in 1.67s ===============================
```

```
============================== 1 passed in 1.68s ===============================
```

```
============================== 1 passed in 1.74s ===============================
```

## Reasons

- **Tests the item.** A ready close lifts the freeze in its transaction and the run reports writes open.
- **Real path.** The real close and cut-over (scripts/workspaces/migrate_close.py, migrate_cutover.py, migrate_mark.py) against moto's tables or a recording store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (close_held's ready answer says freeze_lifted False), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 35 as 7.505.00 (at 033a5de5f, tree ea9696ee), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.505.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.505.00: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports (test_migrate_cutover_close.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.
