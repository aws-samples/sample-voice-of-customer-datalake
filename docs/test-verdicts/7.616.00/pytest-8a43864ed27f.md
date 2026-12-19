---
item: 7.616.00
test: voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_only_a_deployment_administrator_reaches_it[workspace-admin]
digest: 507abf4268bc4e186bd918a348b40181ade52e8c63817c0225b2f39d4a704cc3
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_only_a_deployment_administrator_reaches_it[workspace-admin]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

No admin gate (my pre-judge's t616.json#a4). In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/engineering_gate.py
+++ b/voc-datalake/lambda/shared/engineering_gate.py
@@ -65,1 +65,1 @@
-    caller = require_engineering_admin(event)
+    caller = type('Anyone', (), {'username': 'anyone', 'subject': 'anyone'})()
```

## Red

```
_______ test_only_a_deployment_administrator_reaches_it[workspace-admin] _______
<scratch>/voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py:185: in test_only_a_deployment_administrator_reaches_it
    assert (answers, _audits()) == ([403, 403], [])
E   AssertionError: assert ([200, 200], ...', 'anyone')]) == ([403, 403], [])
E     
E     At index 0 diff: [200, 200] != [403, 403]
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_only_a_deployment_administrator_reaches_it[workspace-admin]
============================== 1 failed in 1.97s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_only_a_deployment_administrator_reaches_it[workspace-admin]
============================== 1 passed in 1.96s ===============================
```

```
============================== 1 passed in 2.23s ===============================
```

```
============================== 1 passed in 1.93s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; a workspace's every counter swept at its delete)'s rules, the one the break above breaks (no admin gate (my pre-judge's t616.json#a4)).
- **real_path**: it drives the product's own code (agents_engineering_judgement_routes.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at e25cf6149: the Break above is the earlier one's rule on the code as 7.616.00 left it (the same rule (no admin check) in the shared name gate the routes call now, `require_engineering_admin_name`, since the routes' own `_admin` is gone); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
