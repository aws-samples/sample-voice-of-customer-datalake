---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_the_first_last_check_part_not_ready_is_its_answer_named[rows]
digest: ef74d5868eedeb2408b5a166a02781336259225bf0704de7687b15578db4564f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_the_first_last_check_part_not_ready_is_its_answer_named[rows]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A last-check part's refusal is no longer the last check's answer: only an error stops it, so a refused part reads ready. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_m3_checks.py
+++ b/voc-datalake/scripts/workspaces/migration_m3_checks.py
@@ -135,2 +135,2 @@
-default, 'last_check_step')
-    if stopped is not None:
+default, 'last_check_step')
+    if stopped is not None and stopped.get('status') == ERROR:  # voc-eval2 break
```

## Red

```
______ test_the_first_last_check_part_not_ready_is_its_answer_named[rows] ______
<scratch>/voc-datalake/lambda/shared/test/test_migration_m3_checks.py:165: in test_the_first_last_check_part_not_ready_is_its_answer_named
    assert answer == {'status': 'refused', 'reason': f'{stopping}_differ', 'last_check_step': stopping}
E   AssertionError: assert {'status': 'r...'summary': {}} == {'status': 'r...step': 'rows'}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'refused'}
E     Left contains 1 more item:
E     {'summary': {}}
E     Right contains 2 more items:
E     {'last_check_step': 'rows', 'reason': 'rows_differ'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_the_first_last_check_part_not_ready_is_its_answer_named[rows]
============================== 1 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_the_first_last_check_part_not_ready_is_its_answer_named[rows]
============================== 1 passed in 0.50s ===============================
```

```
============================== 1 passed in 0.47s ===============================
```

```
============================== 1 passed in 0.47s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a last-check part's refusal is no longer the last check's answer: only an error stops it, so a refused part reads ready.).
- **real_path**: it drives the product's own code (migration_m3_checks.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert answer == {'status': 'refused', 'reason': f'{stopping}_differ', 'last_check_step': stopping}
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
