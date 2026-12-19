---
item: 7.616.00
test: voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_a_set_whose_effect_cannot_be_read_is_said_saved
digest: 8bd388771410a2adcad9c62a42a464e56328ce93f7ab3d61ca4a0771374a4e07
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_a_set_whose_effect_cannot_be_read_is_said_saved
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

A set unaudited (my pre-judge's t616.json#a1). In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/agents_engineering_judgement_routes.py
+++ b/voc-datalake/lambda/shared/agents_engineering_judgement_routes.py
@@ -95,1 +95,1 @@
-        _audit(table, kind, 'requested', by=by, at=at, row_id=row_id)
+        pass  # voc-eval2 break
```

## Red

```
_____________ test_a_set_whose_effect_cannot_be_read_is_said_saved _____________
<scratch>/voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py:203: in test_a_set_whose_effect_cannot_be_read_is_said_saved
    assert (status, body['on'], body.get('seats_unread'), _audits()) == (
E   AssertionError: assert (200, True, True, []) == (200, True, T...d', 'alice')])
E     
E     At index 3 diff: [] != [('judgement_fable.on', 'requested', 'alice')]
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_a_set_whose_effect_cannot_be_read_is_said_saved
============================== 1 failed in 2.13s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_a_set_whose_effect_cannot_be_read_is_said_saved
============================== 1 passed in 2.08s ===============================
```

```
============================== 1 passed in 2.08s ===============================
```

```
============================== 1 passed in 2.06s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; a workspace's every counter swept at its delete)'s rules, the one the break above breaks (a set unaudited (my pre-judge's t616.json#a1)).
- **real_path**: it drives the product's own code (agents_engineering_judgement_routes.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree bdd6e0f8 at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
