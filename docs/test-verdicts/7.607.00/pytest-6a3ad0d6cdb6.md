---
item: 7.607.00
test: voc-datalake/lambda/engineering/skills/test/test_store_card_effort.py::test_a_stored_version_without_an_effort_runs_at_its_models_level
digest: 0e69f000fac1861f540ff852c50dee89cd5cbefc48159887748ebc30096c8c2b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/skills/test/test_store_card_effort.py::test_a_stored_version_without_an_effort_runs_at_its_models_level
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

A stored version naming no effort is given medium instead of running at its model's own level. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/skills/model.py
+++ b/voc-datalake/lambda/engineering/skills/model.py
@@ -181,1 +181,1 @@
-        effort = record.get('effort')
+        effort = record.get('effort', EFFORT_LEVELS[1])  # voc-eval2 break
```

## Red

```
_______ test_a_stored_version_without_an_effort_runs_at_its_models_level _______
<scratch>/voc-datalake/lambda/engineering/skills/test/test_store_card_effort.py:23: in test_a_stored_version_without_an_effort_runs_at_its_models_level
    assert (skill.content.effort, 'effort' in skill.to_record()) == (None, False)
E   AssertionError: assert ('medium', True) == (None, False)
E     
E     At index 0 diff: 'medium' != None
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/skills/test/test_store_card_effort.py::test_a_stored_version_without_an_effort_runs_at_its_models_level
============================== 1 failed in 0.26s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/skills/test/test_store_card_effort.py::test_a_stored_version_without_an_effort_runs_at_its_models_level
============================== 1 passed in 0.24s ===============================
```

```
============================== 1 passed in 0.24s ===============================
```

```
============================== 1 passed in 0.25s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (a stored version naming no effort is given medium instead of running at its model's own level).
- **real_path**: it drives the product's own code (model.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The test's own assert == (None, False) fails: ('medium', True).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
