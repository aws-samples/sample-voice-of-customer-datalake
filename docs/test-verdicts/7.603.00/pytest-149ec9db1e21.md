---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_comparisons_own_list_of_opt_outs_never_reaches_the_report
digest: 4158d1f3672a8b79776d36182e07b9d3aa5ff33f89133eedede8afb4a7b09761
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_comparisons_own_list_of_opt_outs_never_reaches_the_report
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The comparison's unsubscribed_back list (the people's keys) is no longer filtered out of the report's compared section. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -282,2 +282,2 @@
-compared.items()
-            if name not in ('status', 'reason', 'error_code', comparing.UNSUBSCRIBED_BACK, *REPORT_KEYS)}
+compared.items()
+            if name not in ('status', 'reason', 'error_code', *REPORT_KEYS)} # voc-eval2 break
```

## Red

```
______ test_the_comparisons_own_list_of_opt_outs_never_reaches_the_report ______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:439: in test_the_comparisons_own_list_of_opt_outs_never_reaches_the_report
    assert 'per_1' not in str(report)
E   assert 'per_1' not in "{'status': ...rded': True}"
E     
E     'per_1' is contained here:
E     ?           ^^
E       : 'PERSON#per_1', 'sk': 'META', 'unsubscribed_at': 'a', 'updated_at': 'a'}], 'erased_in_default': {'unsubscribed_in_default': {'participants': 1}}}, 'routes': {'tokens': {'read': 2, 'unrouted': 1}}, 'unsubscribes_written_back': 0, 'unsubscribes_already': 0, 'operator': 'arn:aws:iam::111122223333:role/Operator', 'run_recorded': True}
E     ?           ^^^^^^^
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_comparisons_own_list_of_opt_outs_never_reaches_the_report
============================== 1 failed in 0.47s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_comparisons_own_list_of_opt_outs_never_reaches_the_report
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the comparison's unsubscribed_back list (the people's keys) is no longer filtered out of the report's compared section.).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert 'per_1' not in str(report)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
