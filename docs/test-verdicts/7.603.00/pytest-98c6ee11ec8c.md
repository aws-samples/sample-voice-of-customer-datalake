---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_an_aws_error_in_the_comparison_is_the_runs_own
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_an_aws_error_in_the_comparison_is_the_runs_own
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

An AWS error in the comparison keeps status error but is reported with the refusal's reason, compare_refused, instead of compare_error. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -319,7 +319,7 @@
         # the comparison's part (compare_step) and counts kept, so the operator sees which part stopped and how
         errored = compared.get('status') == m1.ERROR
         why = compared.get('reason') or compared.get('error_code')
-        return {'status': m1.ERROR if errored else m1.REFUSED, 'reason': COMPARE_ERROR if errored else COMPARE_REFUSED,
+        return {'status': m1.ERROR if errored else m1.REFUSED, 'reason': COMPARE_REFUSED, # voc-eval2 break
                 **({'compare_reason': str(why)} if why is not None else {}), **told}
     kept.update(told)
     result = unrouting.unroute(steps.unroute_store, default, steps.key(default), apply=True,
```

## Red

```
_____________ test_an_aws_error_in_the_comparison_is_the_runs_own ______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:261: in test_an_aws_error_in_the_comparison_is_the_runs_own
    assert ({name: report.get(name) for name in ('status', 'reason', 'compare_reason', 'compare_step')}
E   AssertionError: assert {'status': 'e...p': 'members'} == {'status': 'e...p': 'members'}
E     
E     Omitting 3 identical items, use -vv to show
E     Differing items:
E     {'reason': 'compare_refused'} != {'reason': 'compare_error'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_an_aws_error_in_the_comparison_is_the_runs_own
============================== 1 failed in 2.29s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_an_aws_error_in_the_comparison_is_the_runs_own
============================== 1 passed in 2.39s ===============================
```

```
============================== 1 passed in 1.96s ===============================
```

```
============================== 1 passed in 1.90s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (an AWS error in the comparison keeps status error but is reported with the refusal's reason, compare_refused, instead of compare_error.).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert ({name: report.get(name) for name in ('status', 'reason', 'compare_reason', 'compare_step')} == {'status': 'error', 'reason': 'compare_error', 'compare_reason': 'ThrottlingException', 'compare_step': 'members'})
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
