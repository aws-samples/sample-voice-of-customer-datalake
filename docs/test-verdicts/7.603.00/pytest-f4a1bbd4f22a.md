---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_counters.py::test_a_hold_lost_during_the_drift_read_stops_lock_lost_never_unread
digest: 35783b8c492ab264ef9ca2b094e520517266d69f75d36b9566f03b880a99fb1a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 4e6665101
tree: dea781a20f03d71a6bbe4a5bca865bad5ade2515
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_counters.py::test_a_hold_lost_during_the_drift_read_stops_lock_lost_never_unread
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A hold lost during the drift note's read is swallowed as an unread note instead of stopping the step lock_lost. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_counters.py
+++ b/voc-datalake/scripts/workspaces/migration_counters.py
@@ -170,2 +170,2 @@
-    except LockLost:
-        raise
+    except LockLost:
+        return {'drift_unread': True}   # voc-eval2 break
```

## Red

```
_____ test_a_hold_lost_during_the_drift_read_stops_lock_lost_never_unread ______
<scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py:306: in test_a_hold_lost_during_the_drift_read_stops_lock_lost_never_unread
    assert _rebuild(counters, tables) == {'status': 'refused', 'reason': 'lock_lost'}
E   AssertionError: assert {'status': 'r...unread': True} == {'status': 'r...: 'lock_lost'}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'refused'}
E     Left contains 2 more items:
E     {'drift_unread': True,
E      'summary': {'dates': 3,
E                  'items': 6,...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py::test_a_hold_lost_during_the_drift_read_stops_lock_lost_never_unread
============================== 1 failed in 1.79s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py::test_a_hold_lost_during_the_drift_read_stops_lock_lost_never_unread
============================== 1 passed in 1.19s ===============================
```

```
============================== 1 passed in 0.72s ===============================
```

```
============================== 1 passed in 0.72s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a hold lost during the drift note's read is swallowed as an unread note instead of stopping the step lock_lost.).
- **real_path**: it drives the product's own code (migration_counters.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _rebuild(...) == {'status': 'refused', 'reason': 'lock_lost'} fails with a ready answer carrying drift_unread True.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree dea781a2 at 4e6665101 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
