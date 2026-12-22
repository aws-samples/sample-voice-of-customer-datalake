---
item: 7.627.00
test: voc-datalake/lambda/api/test/test_persona_gender_generation.py::TestThePlannedGender::test_the_plan_s_gender_is_read_and_anything_else_is_none
digest: 3f8c51bb3fe39460f02eb1696efc181f9347c2284f20bb863d6d923cb827faf8
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 30e8fe5f733fa6d349793a5936af605babfc3928
tree: fd23de09fae26c5de7f37d2dd441d35c627b713e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's items: a persona's avatar retries and says when it could not be made, and the document editor opens as the page alone; and 7.626.00's app store gaps closed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_persona_gender_generation.py::TestThePlannedGender::test_the_plan_s_gender_is_read_and_anything_else_is_none
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (30e8fe5f7 with 7.627.00's first and second parts applied, unstaged: voc-mp-d's items 1 to 4 and the avatars, voc-mp-g's items 2, 7, 6, 3a and 3b and the canvas spec's fix, and voc-mp-e's voice items 4 and 5) at 30e8fe5f733fa6d349793a5936af605babfc3928 (tree fd23de09), the gate's own pinned command. The author's tree was not edited.

## Break

The plan's entries keep whatever gender string the plan wrote (e.g. 'woman') instead of only female/male/nonbinary. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -2332,1 +2332,1 @@
-            gender=persona_gender(raw.get('gender')),
+            gender=raw.get('gender') or None,
```

## Red

```
_ TestThePlannedGender.test_the_plan_s_gender_is_read_and_anything_else_is_none _
<scratch>/voc-datalake/lambda/api/test/test_persona_gender_generation.py:16: in test_the_plan_s_gender_is_read_and_anything_else_is_none
    assert [entry.gender for entry in planned] == ['female', None, None]
E   AssertionError: assert ['female', 'woman', None] == ['female', None, None]
E     
E     At index 1 diff: 'woman' != None
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_persona_gender_generation.py::TestThePlannedGender::test_the_plan_s_gender_is_read_and_anything_else_is_none
============================== 1 failed in 2.16s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_persona_gender_generation.py::TestThePlannedGender::test_the_plan_s_gender_is_read_and_anything_else_is_none
============================== 1 passed in 1.85s ===============================
```

```
============================== 1 passed in 1.80s ===============================
```

```
============================== 1 passed in 1.84s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.627.00 (voice personas: the person's language, no tool-shaped captions, the persona's voice and a turn's citations after it)'s rules, the one the break above breaks (the plan's entries keep whatever gender string the plan wrote (e.g. 'woman') instead of only female/male/nonbinary).
- **real_path**: it drives the product's own code (projects.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
