---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_comparisons_own_list_of_opt_outs_never_reaches_the_report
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_comparisons_own_list_of_opt_outs_never_reaches_the_report
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The comparison's unsubscribed_back list (the people's keys) is no longer filtered out of the report's compared section. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -313,7 +313,7 @@
     default = str(checked['workspace_id'])
     compared = steps.compare(held, holder, default)
     told = {name: value for name, value in compared.items()
-            if name not in ('status', 'reason', 'error_code', comparing.UNSUBSCRIBED_BACK, *REPORT_KEYS)}
+            if name not in ('status', 'reason', 'error_code', *REPORT_KEYS)} # voc-eval2 break
     if compared.get('status') != m1.READY:
         # an AWS error in the comparison is the run's own (exit 2), anything else its refusal: the cut-over's rule;
         # the comparison's part (compare_step) and counts kept, so the operator sees which part stopped and how
```

## Red

```
______ test_the_comparisons_own_list_of_opt_outs_never_reaches_the_report ______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:462: in test_the_comparisons_own_list_of_opt_outs_never_reaches_the_report
    assert 'per_1' not in str(report)
E   assert 'per_1' not in "{'status': ...rded': True}"
E     
E     'per_1' is contained here:
E     ?           ^^
E       : 'PERSON#per_1', 'sk': 'META', 'unsubscribed_at': 'a', 'updated_at': 'a'}], 'erased_in_default': {'unsubscribed_in_default': {'participants': 1}}}, 'routes': {'tokens': {'read': 2, 'unrouted': 1}}, 'unsubscribes_written_back': 0, 'unsubscribes_already': 0, 'operator': 'arn:aws:iam::111122223333:role/Operator', 'run_recorded': True}
E     ?           ^^^^^^^
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_comparisons_own_list_of_opt_outs_never_reaches_the_report
============================== 1 failed in 1.85s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_comparisons_own_list_of_opt_outs_never_reaches_the_report
============================== 1 passed in 1.80s ===============================
```

```
============================== 1 passed in 1.82s ===============================
```

```
============================== 1 passed in 1.88s ===============================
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
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
