---
item: 7.627.00
test: voc-datalake/lambda/shared/test/test_voice_persona_gender_citations.py::TestTheStatedGender::test_is_how_the_avatar_prompt_names_the_person
digest: 26a04b3a8c85e3decab447f0f71ddfd91b0384d59960a76dd3c9eaca498a519c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_voice_persona_gender_citations.py::TestTheStatedGender::test_is_how_the_avatar_prompt_names_the_person
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (30e8fe5f7 with 7.627.00's first and second parts applied, unstaged: voc-mp-d's items 1 to 4 and the avatars, voc-mp-g's items 2, 7, 6, 3a and 3b and the canvas spec's fix, and voc-mp-e's voice items 4 and 5) at 30e8fe5f733fa6d349793a5936af605babfc3928 (tree fd23de09), the gate's own pinned command. The author's tree was not edited.

## Break

A nonbinary persona's avatar prompt names it 'a person' instead of 'a non-binary person'. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/persona_gender.py
+++ b/voc-datalake/lambda/shared/persona_gender.py
@@ -11,1 +11,1 @@
-_AVATAR_WORDS: Final = {'female': 'a woman', 'male': 'a man', 'nonbinary': 'a non-binary person'}
+_AVATAR_WORDS: Final = {'female': 'a woman', 'male': 'a man', 'nonbinary': 'a person'}
```

## Red

```
______ TestTheStatedGender.test_is_how_the_avatar_prompt_names_the_person ______
<scratch>/voc-datalake/lambda/shared/test/test_voice_persona_gender_citations.py:25: in test_is_how_the_avatar_prompt_names_the_person
    assert [avatar_gender(v) for v in ('female', 'male', 'nonbinary', None)] == [
E   AssertionError: assert ['a woman', '... 'not stated'] == ['a woman', '... 'not stated']
E     
E     At index 2 diff: 'a person' != 'a non-binary person'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_voice_persona_gender_citations.py::TestTheStatedGender::test_is_how_the_avatar_prompt_names_the_person
============================== 1 failed in 1.47s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_voice_persona_gender_citations.py::TestTheStatedGender::test_is_how_the_avatar_prompt_names_the_person
============================== 1 passed in 1.40s ===============================
```

```
============================== 1 passed in 1.38s ===============================
```

```
============================== 1 passed in 1.48s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.627.00 (voice personas: the person's language, no tool-shaped captions, the persona's voice and a turn's citations after it)'s rules, the one the break above breaks (a nonbinary persona's avatar prompt names it 'a person' instead of 'a non-binary person').
- **real_path**: it drives the product's own code (persona_gender.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
