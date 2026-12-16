---
item: 7.607.00
test: voc-datalake/lambda/api/test/test_agents_engineering_registry.py::test_a_roles_card_says_the_effort_its_skill_runs_at
digest: 86e6ea0d65e43b5732df92740ed817636b8b6070c97b14ee747576893fd2f4ea
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: f2bcc5d58
tree: a3204a8a3c9d94e093da64173607d95932edfc45
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering model plan (the owner's item of 2026-12-14; train 61, voc-lead's 13:51 and 14:11).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_engineering_registry.py::test_a_roles_card_says_the_effort_its_skill_runs_at
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

A role running its template no longer shows the template card's effort on its Registry card. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/registry/views.py
+++ b/voc-datalake/lambda/engineering/registry/views.py
@@ -120,1 +120,1 @@
-        effort = ((template.get('skill') or {}).get('effort') if running is None
+        effort = (None if running is None  # voc-eval2 break
```

## Red

```
_____________ test_a_roles_card_says_the_effort_its_skill_runs_at ______________
<scratch>/voc-datalake/lambda/api/test/test_agents_engineering_registry.py:103: in test_a_roles_card_says_the_effort_its_skill_runs_at
    assert (status, roles['hunter']['effort'], roles['fixer']['effort'], roles['coach']['effort']) == (
E   AssertionError: assert (200, None, None, None) == (200, 'high', None, None)
E     
E     At index 1 diff: None != 'high'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_registry.py::test_a_roles_card_says_the_effort_its_skill_runs_at
============================== 1 failed in 0.80s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_registry.py::test_a_roles_card_says_the_effort_its_skill_runs_at
============================== 1 passed in 0.76s ===============================
```

```
============================== 1 passed in 0.76s ===============================
```

```
============================== 1 passed in 0.76s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (a role running its template no longer shows the template card's effort on its Registry card).
- **real_path**: it drives the product's own code (views.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The test's own assert == (200, 'high', None, None) fails: the hunter's effort is None.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
