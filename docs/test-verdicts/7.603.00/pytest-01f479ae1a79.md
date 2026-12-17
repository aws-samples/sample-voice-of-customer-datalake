---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_wait_after_the_undo_not_done_stops_before_the_read_and_the_unmark[timeout-unknown]
digest: 654a557176b489fa2059160032f498060310ad72bf56a1837198e7ee93c4075e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: ab314f6812627aaad5376a2c10408a43b9527db3
tree: 7f93c54a69506de54aa49d11650de9d2bd8c578e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_wait_after_the_undo_not_done_stops_before_the_read_and_the_unmark[timeout-unknown]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

An unknown longest timeout is taken as zero before the read after the undo, so the rollback rereads, writes back and unmarks before any stop. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -344,7 +344,7 @@
     written back; its counts, or the stop (the counts written so far kept)."""
     if steps.reread is None or steps.write_back is None:
         return {'status': m1.REFUSED, 'reason': WRITE_BACK_NOT_WIRED}
-    timeout = store.longest_timeout()
+    timeout = store.longest_timeout() or 0 # voc-eval2 break
     if timeout is None:
         return {'status': m1.REFUSED, 'reason': TIMEOUT_UNKNOWN}
     if not cutover.wait_frozen(store, holder, timeout + 2 * cutover.CACHE_SECONDS):
```

## Red

```
_ test_the_wait_after_the_undo_not_done_stops_before_the_read_and_the_unmark[timeout-unknown] _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:523: in test_the_wait_after_the_undo_not_done_stops_before_the_read_and_the_unmark
    assert world.log == [f'compare:{HOLDER}:{OURS}', 'unroute:apply']
E   AssertionError: assert ['compare:mig...-saved-links'] == ['compare:mig...nroute:apply']
E     
E     Left contains 4 more items, first extra item: 'reread:migration-m3-abc123:ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_wait_after_the_undo_not_done_stops_before_the_read_and_the_unmark[timeout-unknown]
============================== 1 failed in 1.88s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_wait_after_the_undo_not_done_stops_before_the_read_and_the_unmark[timeout-unknown]
============================== 1 passed in 1.81s ===============================
```

```
============================== 1 passed in 1.85s ===============================
```

```
============================== 1 passed in 1.87s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (an unknown longest timeout is taken as zero before the read after the undo, so the rollback rereads, writes back and unmarks before any stop.).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert world.log == [f'compare:{HOLDER}:{OURS}', 'unroute:apply']
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
