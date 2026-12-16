---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_opening.py::test_the_reports_line_is_the_window_from_the_rereads_start_to_the_close_and_its_own_carries
digest: 14dc8210b8f64c3d6d115fda189d400e697711e37dc66882abff493c6e96353c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening.py::test_the_reports_line_is_the_window_from_the_rereads_start_to_the_close_and_its_own_carries
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The window's start is read after the re-read's walk ends instead of as it begins, so the reported seconds miss the walk (3.0, not 4.0). In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -215,2 +215,2 @@
-    reread_at = steps.now()   # the window starts as the re-read begins: a row it walked can change while it walks
-    read_again = steps.reread(held, holder, default)
+    read_again = steps.reread(held, holder, default) # voc-eval2 break
+    reread_at = steps.now() # voc-eval2 break
```

## Red

```
_ test_the_reports_line_is_the_window_from_the_rereads_start_to_the_close_and_its_own_carries _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py:197: in test_the_reports_line_is_the_window_from_the_rereads_start_to_the_close_and_its_own_carries
    assert (answer.get('reread_seconds'), answer.get('reread_carried')) == (4.0, 1)
E   assert (3.0, 1) == (4.0, 1)
E     
E     At index 0 diff: 3.0 != 4.0
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py::test_the_reports_line_is_the_window_from_the_rereads_start_to_the_close_and_its_own_carries
============================== 1 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py::test_the_reports_line_is_the_window_from_the_rereads_start_to_the_close_and_its_own_carries
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the window's start is read after the re-read's walk ends instead of as it begins, so the reported seconds miss the walk (3.0, not 4.0).).
- **real_path**: it drives the product's own code (migrate_opening.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (answer.get('reread_seconds'), answer.get('reread_carried')) == (4.0, 1)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
