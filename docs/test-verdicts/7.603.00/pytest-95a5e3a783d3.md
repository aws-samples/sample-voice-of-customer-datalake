---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_read_after_the_undo_that_differs_keeps_its_counts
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_read_after_the_undo_that_differs_keeps_its_counts
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A refused read after the undo stops without its counts (the differences it found). In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -353,8 +353,7 @@
     if again.get('status') != m1.READY:
         errored = again.get('status') == m1.ERROR
         why = again.get('reason') or again.get('error_code')
-        told = {name: value for name, value in again.items()
-                if name not in ('status', 'reason', 'error_code', comparing.UNSUBSCRIBED_BACK, *REPORT_KEYS)}
+        told: dict[str, Any] = {} # voc-eval2 break
         return {'status': m1.ERROR if errored else m1.REFUSED, 'reason': REREAD_ERROR if errored else REREAD_REFUSED,
                 **({'compare_reason': str(why)} if why is not None else {}), **told}
     counts = dict(steps.write_back(list(again.get(comparing.UNSUBSCRIBED_BACK) or []), default, holder,
```

## Red

```
___________ test_a_read_after_the_undo_that_differs_keeps_its_counts ___________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:501: in test_a_read_after_the_undo_that_differs_keeps_its_counts
    assert (report.get('reason'), report.get('compare_reason'), report.get('differences')) == (
E   AssertionError: {'status': 'refused', 'step': 'rollback', 'applied': True, 'checked_at': '2026-12-07T20:00:00+00:00', ...}
E   assert ('rollback_re...differ', None) == ('rollback_re... 'count': 1}])
E     
E     At index 2 diff: None != [{'table': 'voc-participants', 'family': 'participants', 'kind': 'changed', 'count': 1}]
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_read_after_the_undo_that_differs_keeps_its_counts
============================== 1 failed in 1.85s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_read_after_the_undo_that_differs_keeps_its_counts
============================== 1 passed in 1.87s ===============================
```

```
============================== 1 passed in 1.82s ===============================
```

```
============================== 1 passed in 1.81s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a refused read after the undo stops without its counts (the differences it found).).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (report.get('reason'), report.get('compare_reason'), report.get('differences')) == (
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
