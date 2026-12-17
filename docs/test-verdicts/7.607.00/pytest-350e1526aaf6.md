---
item: 7.607.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_card_effort.py::test_a_record_naming_a_bad_effort_is_refused
digest: f05877b6c26b72c0eb7ef576b9bf63b73f9ddd6f6632ac7ada43ce7fbad02d50
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_card_effort.py::test_a_record_naming_a_bad_effort_is_refused
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

from_record silently drops a non-text effort (3) instead of refusing the record. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/skills.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/skills.py
@@ -146,1 +146,1 @@
-        effort = record.get('effort')
+        effort = record.get('effort') if isinstance(record.get('effort'), str) else None  # voc-eval2 break
```

## Red

```
_________________ test_a_record_naming_a_bad_effort_is_refused _________________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_card_effort.py:43: in test_a_record_naming_a_bad_effort_is_refused
    with pytest.raises(SkillError):
         ^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE SkillError
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_card_effort.py::test_a_record_naming_a_bad_effort_is_refused
============================== 1 failed in 0.67s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_card_effort.py::test_a_record_naming_a_bad_effort_is_refused
============================== 1 passed in 0.65s ===============================
```

```
============================== 1 passed in 0.64s ===============================
```

```
============================== 1 passed in 0.63s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (from_record silently drops a non-text effort (3) instead of refusing the record).
- **real_path**: it drives the product's own code (skills.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: pytest.raises(SkillError) in the test function: DID NOT RAISE.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
