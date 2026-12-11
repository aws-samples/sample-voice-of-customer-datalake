---
item: 7.505.00
test: voc-datalake/lambda/shared/test/test_migrate_close_writer.py::test_every_entry_of_the_transaction_has_its_named_refusal
digest: f247efe73eb4f196f4e26ccacef102168e580b28117e3330879636c788b6766e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 688a5a0a4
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

3h-M3, the cut-over, slice M3-5: the opening's close, step 7's last part (an operator's script; nothing changes for anyone: run reaches it only through an opening, which needs M3-4's routes, M3-3b's…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_close_writer.py::test_every_entry_of_the_transaction_has_its_named_refusal
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 35's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 033a5de5f.

## Break

MARK_NOT_DEFAULT spelt differently

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_close.py b/voc-datalake/scripts/workspaces/migrate_close.py
--- a/voc-datalake/scripts/workspaces/migrate_close.py
+++ b/voc-datalake/scripts/workspaces/migrate_close.py
@@ -45,7 +45,7 @@
 from shared.workspace_ids import ACTIVE, MIGRATING, is_workspace_id, ws_key
 
 #: The refusals, one spelling each (scripts/workspaces/migrate_cutover.py reports them by these names).
-MARK_NOT_DEFAULT: Final = 'mark_not_default'
+MARK_NOT_DEFAULT: Final = 'mark_names_another'  # voc-eval break
 LOCK_LOST: Final = 'lock_lost'
 DEFAULT_NOT_ACTIVE: Final = 'default_not_active'
 LISTING_NOT_MIGRATING: Final = 'listing_not_migrating'
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_close_writer.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_close_writer.py:79: in test_every_entry_of_the_transaction_has_its_named_refusal
E   AssertionError: assert ('mark_names_...eeze_foreign') == ('mark_not_de...eeze_foreign')
E     
E     At index 0 diff: 'mark_names_another' != 'mark_not_default'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_close_writer.py::test_every_entry_of_the_transaction_has_its_named_refusal
========================= 1 failed, 1 warning in 0.91s =========================
```

## Green

After `migrate_close.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_close_writer.py .           [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_close_writer.py .           [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_close_writer.py .           [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Every entry of the transaction has its named refusal.
- **Real path.** The real close and cut-over (scripts/workspaces/migrate_close.py, migrate_cutover.py, migrate_mark.py) against moto's tables or a recording store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (mARK_NOT_DEFAULT spelt differently), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 35 as 7.505.00 (at 033a5de5f, tree ea9696ee), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.505.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.505.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
