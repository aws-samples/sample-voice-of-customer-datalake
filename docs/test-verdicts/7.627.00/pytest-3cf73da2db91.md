---
item: 7.627.00
test: voc-datalake/lambda/shared/test/test_voice_persona_gender_citations.py::TestTheDefaultVoice::test_a_nonbinary_or_unstated_persona_keeps_the_hash_pick_and_a_chosen_voice_wins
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_voice_persona_gender_citations.py::TestTheDefaultVoice::test_a_nonbinary_or_unstated_persona_keeps_the_hash_pick_and_a_chosen_voice_wins
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (30e8fe5f7 with 7.627.00's first and second parts applied, unstaged: voc-mp-d's items 1 to 4 and the avatars, voc-mp-g's items 2, 7, 6, 3a and 3b and the canvas spec's fix, and voc-mp-e's voice items 4 and 5) at 30e8fe5f733fa6d349793a5936af605babfc3928 (tree fd23de09), the gate's own pinned command. The author's tree was not edited.

## Break

A nonbinary persona always gets tiffany instead of the hash pick of its id. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/voice_sessions.py
+++ b/voc-datalake/lambda/shared/voice_sessions.py
@@ -248,2 +248,4 @@
-    if gender in GENDER_VOICES:
-        return GENDER_VOICES[gender]
+    if gender in GENDER_VOICES:
+        return GENDER_VOICES[gender]
+    if gender == 'nonbinary':
+        return 'tiffany'
```

## Red

```
_ TestTheDefaultVoice.test_a_nonbinary_or_unstated_persona_keeps_the_hash_pick_and_a_chosen_voice_wins _
<scratch>/voc-datalake/lambda/shared/test/test_voice_persona_gender_citations.py:38: in test_a_nonbinary_or_unstated_persona_keeps_the_hash_pick_and_a_chosen_voice_wins
    assert [[voice.persona_voice({'persona_id': i, 'gender': 'nonbinary'}), voice.persona_voice({'persona_id': i})]
E   AssertionError: assert [['tiffany', ...', 'tiffany']] == [['matthew', ...', 'tiffany']]
E     
E     At index 0 diff: ['tiffany', 'matthew'] != ['matthew', 'matthew']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_voice_persona_gender_citations.py::TestTheDefaultVoice::test_a_nonbinary_or_unstated_persona_keeps_the_hash_pick_and_a_chosen_voice_wins
============================== 1 failed in 1.46s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_voice_persona_gender_citations.py::TestTheDefaultVoice::test_a_nonbinary_or_unstated_persona_keeps_the_hash_pick_and_a_chosen_voice_wins
============================== 1 passed in 1.39s ===============================
```

```
============================== 1 passed in 1.39s ===============================
```

```
============================== 1 passed in 1.41s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.627.00 (voice personas: the person's language, no tool-shaped captions, the persona's voice and a turn's citations after it)'s rules, the one the break above breaks (a nonbinary persona always gets tiffany instead of the hash pick of its id).
- **real_path**: it drives the product's own code (voice_sessions.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
