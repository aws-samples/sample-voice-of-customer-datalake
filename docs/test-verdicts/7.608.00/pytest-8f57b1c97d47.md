---
item: 7.608.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_newest_plan_too_big_to_read_is_refused_by_name_never_an_older_one_read
digest: d3e98bde919102fd8a7e68c939969525a788478f3dde4fd7a8fd6e548806d770
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering model plan's part B, the plan check (train 61; voc-lead's 17:49: option P, the plan as a record, at most two returns to the planner, then a person).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_newest_plan_too_big_to_read_is_refused_by_name_never_an_older_one_read
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of 7.608.00's landing fixes, 76ca25ebf (tree 5ad22071), the gate's own pinned command. The author's tree was not edited.

## Break

write_plan's size limit is doubled to 1 MiB, so a plan over 512 KiB is written. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/plan_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/plan_tools.py
@@ -260,1 +260,1 @@
-        if len(body) > MAX_PLAN_BYTES:   # (write_plan never writes one the read cannot read; the read refuses one
+        if len(body) > 2 * MAX_PLAN_BYTES:  # voc-eval2 break
```

## Red

```
_ test_a_newest_plan_too_big_to_read_is_refused_by_name_never_an_older_one_read _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py:266: in test_a_newest_plan_too_big_to_read_is_refused_by_name_never_an_older_one_read
    assert (refused.error, 'a plan is at most 512 KiB as written' in refused.text) == (True, True)
E   assert (False, False) == (True, True)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_newest_plan_too_big_to_read_is_refused_by_name_never_an_older_one_read
============================== 1 failed in 0.64s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_newest_plan_too_big_to_read_is_refused_by_name_never_an_older_one_read
============================== 1 passed in 0.62s ===============================
```

```
============================== 1 passed in 0.62s ===============================
```

```
============================== 1 passed in 0.61s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.608.00's plan-tools landing fix's rules, the one the break above breaks (write_plan's size limit is doubled to 1 MiB, so a plan over 512 KiB is written).
- **real_path**: it drives the product's own code (plan_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The 40-task snowman plan (~720 KB as escaped JSON) is not refused: fails at assert (refused.error, 'a plan is at most 512 KiB as written' in refused.text) == (True, True). The read half still passes.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
