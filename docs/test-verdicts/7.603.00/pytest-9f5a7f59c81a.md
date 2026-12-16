---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_a_walk_the_delta_did_not_finish_refuses
digest: 89a3d17a960e6e8cf3e14041bdfa903c42ab616e6c45cab7e3519c44da33291f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_a_walk_the_delta_did_not_finish_refuses
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A step with no delta checkpoint at all is taken as done, so a pass never walked is verified against no records instead of refusing delta_not_done. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -123,1 +123,1 @@
-    if not checkpoint or not checkpoint.get('done'):
+    if checkpoint and not checkpoint.get('done'):  # voc-eval2 break
```

## Red

```
_________________ test_a_walk_the_delta_did_not_finish_refuses _________________
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_rows.py:83: in test_a_walk_the_delta_did_not_finish_refuses
    assert answer == {'status': 'refused', 'reason': 'delta_not_done', 'table': 'voc-aggregates', 'step': STEP}
E   AssertionError: assert {'status': 'r... 'extra': 2}]} == {'status': 'r...': 'settings'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'reason': 'rows_differ'} != {'reason': 'delta_not_done'}
E     Left contains 1 more item:
E     {'differences': [{'extra': 2,
E                       'family': 'settings',...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_a_walk_the_delta_did_not_finish_refuses
============================== 1 failed in 0.94s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_a_walk_the_delta_did_not_finish_refuses
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 0.79s ===============================
```

```
============================== 1 passed in 0.79s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a step with no delta checkpoint at all is taken as done, so a pass never walked is verified against no records instead of refusing delta_not_done.).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert answer == {'status': 'refused', 'reason': 'delta_not_done', ...} fails: the answer is refused rows_differ with differences
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
