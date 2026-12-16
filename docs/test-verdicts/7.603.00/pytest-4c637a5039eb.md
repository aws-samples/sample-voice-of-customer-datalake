---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_a_name_two_parts_both_answer_refuses_never_one_count_over_another
digest: 75070fd5bb2a9dfd4475262a21462f1620b339905aeaa0a3e9f0acf6829c01ed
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_a_name_two_parts_both_answer_refuses_never_one_count_over_another
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A name two parts share refuses only when both counts agree; differing counts let the later one overwrite the earlier. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_m3_checks.py
+++ b/voc-datalake/scripts/workspaces/migration_m3_checks.py
@@ -113,1 +113,1 @@
-            if entry in summary:
+            if entry in summary and summary[entry] == _count(value):  # voc-eval2 break
```

## Red

```
____ test_a_name_two_parts_both_answer_refuses_never_one_count_over_another ____
<scratch>/voc-datalake/lambda/shared/test/test_migration_m3_checks.py:101: in test_a_name_two_parts_both_answer_refuses_never_one_count_over_another
    assert answer == {'status': 'refused', 'reason': 'summary_collides', 'verify_step': 'objects'}
E   AssertionError: assert {'status': 'r...ied': 1, ...}} == {'status': 'r...p': 'objects'}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'refused'}
E     Left contains 1 more item:
E     {'summary': {'members_verified': 1,
E                  'objects_gone_verified': 1,
E                  'projects_verified': 1,...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_a_name_two_parts_both_answer_refuses_never_one_count_over_another
============================== 1 failed in 0.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_a_name_two_parts_both_answer_refuses_never_one_count_over_another
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a name two parts share refuses only when both counts agree; differing counts let the later one overwrite the earlier.).
- **real_path**: it drives the product's own code (migration_m3_checks.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert answer == {'status': 'refused', 'reason': 'summary_collides', 'verify_step': 'objects'}
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
