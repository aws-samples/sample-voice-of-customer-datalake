---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_write_back_not_wired_stops_after_the_undo_and_before_the_unmark
digest: f57ffe0426d5605a88d9cefa1f028b55560ad030492299f4653497f07f370588
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_write_back_not_wired_stops_after_the_undo_and_before_the_unmark
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A rollback with no reread or write-back wired goes on to the unmark instead of stopping write_back_not_wired after the undo. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -343,7 +343,7 @@
     """Step 4 (the module docstring): the wait after the undo, the participants read again, each opt-out it names
     written back; its counts, or the stop (the counts written so far kept)."""
     if steps.reread is None or steps.write_back is None:
-        return {'status': m1.REFUSED, 'reason': WRITE_BACK_NOT_WIRED}
+        return {} # voc-eval2 break
     timeout = store.longest_timeout()
     if timeout is None:
         return {'status': m1.REFUSED, 'reason': TIMEOUT_UNKNOWN}
```

## Red

```
____ test_a_write_back_not_wired_stops_after_the_undo_and_before_the_unmark ____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:424: in test_a_write_back_not_wired_stops_after_the_undo_and_before_the_unmark
    assert (report.get('status'), report.get('reason')) == ('refused', 'write_back_not_wired'), report
E   AssertionError: {'status': 'ready', 'step': 'rollback', 'applied': True, 'checked_at': '2026-12-07T20:00:00+00:00', ...}
E   assert ('ready', None) == ('refused', '...ck_not_wired')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_write_back_not_wired_stops_after_the_undo_and_before_the_unmark
============================== 1 failed in 1.79s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_write_back_not_wired_stops_after_the_undo_and_before_the_unmark
============================== 1 passed in 1.79s ===============================
```

```
============================== 1 passed in 1.75s ===============================
```

```
============================== 1 passed in 1.76s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a rollback with no reread or write-back wired goes on to the unmark instead of stopping write_back_not_wired after the undo.).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (report.get('status'), report.get('reason')) == ('refused', reason), report  (in the test module's _stopped helper, which the test body calls)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
