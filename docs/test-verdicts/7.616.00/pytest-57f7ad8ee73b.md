---
item: 7.616.00
test: voc-datalake/lambda/api/test/test_agents_engineering_registry_kiro.py::test_each_roles_kiro_says_whether_a_key_is_stored_and_listed
digest: c5429ef354853a0a723e2eebc806884138b6d970c2c243e522ac79971574f5a4
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_engineering_registry_kiro.py::test_each_roles_kiro_says_whether_a_key_is_stored_and_listed
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

Key_set always true (my pre-judge's t616o6.json#o1). In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/agents_engineering_registry_routes.py
+++ b/voc-datalake/lambda/shared/agents_engineering_registry_routes.py
@@ -224,1 +224,1 @@
-    key_set = kiro_key.read_state(table).set
+    key_set = True  # voc-eval2 break
```

## Red

```
_________ test_each_roles_kiro_says_whether_a_key_is_stored_and_listed _________
<scratch>/voc-datalake/lambda/api/test/test_agents_engineering_registry_kiro.py:52: in test_each_roles_kiro_says_whether_a_key_is_stored_and_listed
    assert [(kiro.get('key_set'), kiro.get('listed_at'), kiro.get('on_kiro')) for kiro in (none, unlisted, listed)] == [
E   AssertionError: assert [(True, None,...0:00', False)] == [(False, None...0:00', False)]
E     
E     At index 0 diff: (True, None, False) != (False, None, False)
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_registry_kiro.py::test_each_roles_kiro_says_whether_a_key_is_stored_and_listed
============================== 1 failed in 2.35s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_registry_kiro.py::test_each_roles_kiro_says_whether_a_key_is_stored_and_listed
============================== 1 passed in 2.35s ===============================
```

```
============================== 1 passed in 2.26s ===============================
```

```
============================== 1 passed in 2.19s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; a workspace's every counter swept at its delete)'s rules, the one the break above breaks (key_set always true (my pre-judge's t616o6.json#o1)).
- **real_path**: it drives the product's own code (agents_engineering_registry_routes.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
