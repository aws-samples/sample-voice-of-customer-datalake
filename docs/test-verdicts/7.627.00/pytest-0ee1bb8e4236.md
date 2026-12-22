---
item: 7.627.00
test: voc-datalake/lambda/api/test/test_persona_gender_generation.py::TestTheGeneratedPersona::test_its_avatar_prompt_names_the_stated_gender_and_never_infers_one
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_persona_gender_generation.py::TestTheGeneratedPersona::test_its_avatar_prompt_names_the_stated_gender_and_never_infers_one
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (30e8fe5f7 with 7.627.00's first and second parts applied, unstaged: voc-mp-d's items 1 to 4 and the avatars, voc-mp-g's items 2, 7, 6, 3a and 3b and the canvas spec's fix, and voc-mp-e's voice items 4 and 5) at 30e8fe5f733fa6d349793a5936af605babfc3928 (tree fd23de09), the gate's own pinned command. The author's tree was not edited.

## Break

The avatar prompt always says the gender is not stated, even when the persona states one. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/avatar.py
+++ b/voc-datalake/lambda/shared/avatar.py
@@ -429,1 +429,1 @@
-        gender=gender,
+        gender='not stated',
```

## Red

```
_ TestTheGeneratedPersona.test_its_avatar_prompt_names_the_stated_gender_and_never_infers_one _
<scratch>/voc-datalake/lambda/api/test/test_persona_gender_generation.py:52: in test_its_avatar_prompt_names_the_stated_gender_and_never_infers_one
    assert (['Gender: a man' in prompts[0], 'Gender: not stated' in prompts[1]],
E   assert ([False, True], True, False) == ([True, True], True, False)
E     
E     At index 0 diff: [False, True] != [True, True]
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_persona_gender_generation.py::TestTheGeneratedPersona::test_its_avatar_prompt_names_the_stated_gender_and_never_infers_one
============================== 1 failed in 1.98s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_persona_gender_generation.py::TestTheGeneratedPersona::test_its_avatar_prompt_names_the_stated_gender_and_never_infers_one
============================== 1 passed in 1.98s ===============================
```

```
============================== 1 passed in 2.21s ===============================
```

```
============================== 1 passed in 1.83s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.627.00 (voice personas: the person's language, no tool-shaped captions, the persona's voice and a turn's citations after it)'s rules, the one the break above breaks (the avatar prompt always says the gender is not stated, even when the persona states one).
- **real_path**: it drives the product's own code (avatar.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
