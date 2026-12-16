---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_label_read_past_the_runs_cap_or_unwired_is_said_unread_by_name_never_erased[unwired-runs]
digest: ba625108d13be0c8ed0659125b3e242ca6fdad12d6a0f89d82f354f707d0334c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_label_read_past_the_runs_cap_or_unwired_is_said_unread_by_name_never_erased[unwired-runs]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

An unwired whole-source runs read answers no run instead of refusing, so the labels read as read and no fault is said. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -486,1 +486,1 @@
-    source_erasure_runs: Callable[[], Sequence[Any]] = _unwired_label_read
+    source_erasure_runs: Callable[[], Sequence[Any]] = lambda: []  # voc-eval2 break
```

## Red

```
_ test_a_label_read_past_the_runs_cap_or_unwired_is_said_unread_by_name_never_erased[unwired-runs] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py:211: in test_a_label_read_past_the_runs_cap_or_unwired_is_said_unread_by_name_never_erased
    assert (report.get('objects_gone_labels'), report.get('objects_gone_labels_fault')) == ('unread', fault)
E   AssertionError: assert (None, None) == ('unread', 'not_wired')
E     
E     At index 0 diff: None != 'unread'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_label_read_past_the_runs_cap_or_unwired_is_said_unread_by_name_never_erased[unwired-runs]
============================== 1 failed in 1.09s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_label_read_past_the_runs_cap_or_unwired_is_said_unread_by_name_never_erased[unwired-runs]
============================== 1 passed in 1.07s ===============================
```

```
============================== 1 passed in 0.98s ===============================
```

```
============================== 1 passed in 0.97s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (an unwired whole-source runs read answers no run instead of refusing, so the labels read as read and no fault is said.).
- **real_path**: it drives the product's own code (migrate_copy.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (report.get('objects_gone_labels'), report.get('objects_gone_labels_fault')) == ('unread', fault)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
